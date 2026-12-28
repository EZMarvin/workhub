from pathlib import Path
from time import monotonic, sleep

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from fixtures_review import PR, DemoGitHub, DemoReviewer
from sqlalchemy.orm import Session

from workhub.database import BACKEND, connect
from workhub.integrations import Changes, PullRequest, ReviewError
from workhub.main import create_app
from workhub.review_jobs import Review, ReviewStore
from workhub.reviewer import Reviewer
from workhub.tasks import TaskFields, create_private_task

ROOT = "/api/reviews"
CODEX = "/api/agents/codex"
ORIGIN = "http://127.0.0.1:8747"


def client(path: Path, agent: Reviewer, source: DemoGitHub | None = None) -> TestClient:
    app = create_app(path / "test.sqlite", fixtures=(source or DemoGitHub(), agent))
    return TestClient(app, base_url=ORIGIN, headers={"origin": ORIGIN})


def pass_codex_test(api: TestClient) -> None:
    status = api.post(f"{CODEX}/test", json={"confirmed": True}).json()
    assert status["check"]["passed"] is True


def attach(api: TestClient, tested: bool = True) -> Review:
    if tested:
        pass_codex_test(api)
    account = api.post(f"{ROOT}/account").json()
    assert account["login"] == PR.account
    inbox = api.post(f"{ROOT}/inbox", json=account).json()
    assert inbox["requests"] == [PR.model_dump()]
    return Review.model_validate(api.post(f"{ROOT}/import", json=PR.model_dump()).json())


def start(api: TestClient, review: Review, answer: str = "") -> Review:
    result = api.post(
        f"{ROOT}/{review.task_id}/start",
        json={
            "sequence": review.sequence,
            "head": PR.head,
            "confirmed": True,
            "answer": answer,
        },
    )
    assert result.status_code == 200
    return Review.model_validate(result.json())


def wait_for(api: TestClient, state: str) -> Review:
    end = monotonic() + 4
    while monotonic() < end:
        current = Review.model_validate(api.get(ROOT).json()["reviews"][0])
        if current.state == state:
            return current
        sleep(0.01)
    pytest.fail(f"Did not reach {state}")


def test_import_review_and_reconnect(tmp_path: Path) -> None:
    agent = DemoReviewer()
    with client(tmp_path, agent) as api:
        assert api.post(f"{ROOT}/import", json=PR.model_dump()).status_code == 409
        review = attach(api)
        assert attach(api).task_id == review.task_id
        tasks = api.get("/api/tasks").json()
        assert len(tasks) == 1 and tasks[0]["links"] == [PR.url]
        url = f"{ROOT}/{review.task_id}"
        request = {"head": PR.head, "sequence": review.sequence, "confirmed": False}
        assert api.post(f"{url}/start", json=request).status_code == 403
        running = start(api, review)
        assert api.post(f"{url}/start", json={**request, "confirmed": True}).status_code == 409
        completed = wait_for(api, "Succeeded")
        assert completed.run_id == running.run_id
        assert completed.draft and completed.draft.findings[0].line == 11
        assert any(
            event.message == "Preparing private review · 1 file · description and 1 comment"
            for event in completed.events
        )
        assert api.get("/api/tasks").json()[0]["status"] == "Ready"
        stream = api.get(f"{url}/events", headers={"Last-Event-ID": "99999"})
        assert "event: snapshot" in stream.text and "summary.py" in stream.text
        assert "event: progress" in api.get(f"{url}/events?cursor=2").text
    with client(tmp_path, agent) as api:
        assert wait_for(api, "Succeeded") == completed
        assert agent.calls == 1
        task_url = f"/api/tasks/{review.task_id}"
        request = api.post(f"{task_url}/deletion", json={"version": 1}).json()
        assert (
            api.post(f"{task_url}/decision", json={**request, "approve": True}).status_code == 204
        )
        assert api.get(ROOT).json()["reviews"] == []


def test_cancel_then_restart_does_not_repeat_work(tmp_path: Path) -> None:
    agent = DemoReviewer(60)
    with client(tmp_path, agent) as api:
        first = start(api, attach(api))
        url = f"{ROOT}/{first.task_id}"
        wait_for(api, "Running")
        task_url = f"/api/tasks/{first.task_id}"
        request = api.post(f"{task_url}/deletion", json={"version": 1}).json()
        assert (
            api.post(f"{task_url}/decision", json={**request, "approve": True}).status_code == 409
        )
        assert api.post(f"{url}/cancel/unknown").status_code == 409
        assert api.post(f"{url}/cancel/{first.run_id}").status_code == 200
        cancelled = wait_for(api, "Cancelled")
        second = start(api, cancelled)
        assert second.run_id != first.run_id
        wait_for(api, "Running")
    with client(tmp_path, agent) as api:
        assert wait_for(api, "Interrupted").run_id == second.run_id
        assert agent.calls == 2


def test_clarification_requires_explicit_follow_up(tmp_path: Path) -> None:
    agent = DemoReviewer(clarify=True)
    with client(tmp_path, agent) as api:
        start(api, attach(api))
        waiting = wait_for(api, "Needs input")
        assert waiting.draft and waiting.draft.question
        assert agent.calls == 1
        start(api, waiting, "Return zero.")
        assert wait_for(api, "Succeeded").draft
        assert agent.calls == 2


def test_reviews_require_a_passing_codex_test(tmp_path: Path) -> None:
    agent = DemoReviewer()
    with client(tmp_path, agent) as api:
        review = attach(api, tested=False)
        status = api.get(CODEX).json()
        assert status["selected"] == {"path": "simulated", "version": "demo"}
        assert status["check"] is None and status["simulated"] is True
        url = f"{ROOT}/{review.task_id}/start"
        request = {"sequence": review.sequence, "head": PR.head, "confirmed": True}
        gate = "Test this Codex CLI before starting a private review."
        assert api.post(url, json=request).json()["detail"] == gate
        assert api.post(f"{CODEX}/test", json={"confirmed": False}).status_code == 403
        assert agent.tests == 0
        pass_codex_test(api)
        assert (agent.tests, agent.calls) == (1, 0)
        agent.version = "upgraded"
        assert api.post(url, json=request).json()["detail"] == gate
        agent.version = "demo"
    with client(tmp_path, agent) as api:
        start(api, review)
        wait_for(api, "Succeeded")
        assert (agent.tests, agent.calls) == (1, 1)


def test_rejected_session_requires_a_new_test(tmp_path: Path) -> None:
    agent = DemoReviewer()
    agent.rejected = True
    with client(tmp_path, agent) as api:
        check = api.post(f"{CODEX}/test", json={"confirmed": True}).json()["check"]
        assert check["passed"] is False and "codex login" in check["message"]
        review = attach(api, tested=False)
        agent.rejected = False
        pass_codex_test(api)
        agent.rejected = True
        start(api, review)
        failed = wait_for(api, "Failed")
        assert "codex login" in failed.events[-1].message
        assert api.get(CODEX).json()["check"]["passed"] is False
        retry = {"sequence": failed.sequence, "head": PR.head, "confirmed": True}
        response = api.post(f"{ROOT}/{review.task_id}/start", json=retry)
        assert response.json()["detail"] == "Test this Codex CLI before starting a private review."
        assert agent.calls == 1


class Stale(DemoGitHub):
    async def changes(self, target: PullRequest) -> Changes:
        raise ReviewError("Revision changed")


def test_stale_revision_never_reaches_agent(tmp_path: Path) -> None:
    agent = DemoReviewer()
    with client(tmp_path, agent, Stale()) as api:
        start(api, attach(api))
        assert wait_for(api, "Failed").events[-1].message == "Revision changed"
        assert agent.calls == 0


def test_m0_database_upgrade_keeps_task_and_history(tmp_path: Path) -> None:
    engine = connect(tmp_path / "test.sqlite")
    config = Config()
    config.set_main_option("script_location", str(BACKEND / "migrations"))
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "0001")
    with Session(engine) as session, session.begin():
        before = create_private_task(session, TaskFields(title="M0 personal task"))
    engine.dispose()
    with client(tmp_path, DemoReviewer()) as api:
        assert api.get("/api/tasks").json() == [before.model_dump(mode="json")]
        attach(api)
        assert len(api.get("/api/tasks").json()) == 2


def test_evicted_cursor_returns_current_snapshot(tmp_path: Path) -> None:
    with client(tmp_path, DemoReviewer()) as api:
        review = attach(api)
        for index in range(40):
            review.advance("Failed", f"Attempt {index}")
        engine = connect(tmp_path / "test.sqlite")
        ReviewStore(engine).save(review)
        engine.dispose()
        stream = api.get(f"{ROOT}/{review.task_id}/events", headers={"Last-Event-ID": "1"})
        assert "event: snapshot" in stream.text and "Attempt 39" in stream.text
        assert "Attempt 0" not in stream.text
