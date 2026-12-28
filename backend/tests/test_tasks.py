import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from workhub.approvals import DeleteRequest, Operation, authorize, maintain_requests
from workhub.database import connect
from workhub.main import create_app

ORIGIN = "http://127.0.0.1:8747"
TASKS = "/api/tasks"


def client(folder: Path) -> TestClient:
    return TestClient(create_app(folder / "test.db"), base_url=ORIGIN, headers={"origin": ORIGIN})


def test_local_boundary(tmp_path: Path) -> None:
    with client(tmp_path) as api:
        assert api.get(TASKS, headers={"origin": "https://example.org"}).status_code == 403
        assert api.get(TASKS, headers={"host": "other.test"}).status_code == 403
        assert api.post(TASKS, headers={"sec-fetch-site": "cross-site"}).status_code == 403
        del api.headers["origin"]
        assert api.post(TASKS, json={"title": "Test"}).status_code == 403
        assert api.get(TASKS).json() == []


def test_persistence_and_revision_conflicts(tmp_path: Path) -> None:
    with client(tmp_path) as api:
        fields = {"title": "支付迁移", "project": "Launch", "links": ["https://example.org/pr"]}
        created = api.post(TASKS, json=fields)
        assert created.status_code == 201
        url = f"{TASKS}/{created.json()['id']}?version=1"
        changed = api.put(url, json={**fields, "status": "Ready", "due": "2027-04-10"})
        assert changed.json()["version"] == 2
        assert len(changed.json()["history"]) == 2
        assert api.put(url, json=fields).status_code == 409
    with client(tmp_path) as restarted:
        assert restarted.get(TASKS).json() == [changed.json()]


@pytest.mark.parametrize(
    "bad",
    [
        {"title": "  "},
        {"status": "Invisible"},
        {"due": "2027-02-31"},
        {"links": ["javascript:alert(0)"]},
        {"links": ["https://user@example.org"]},
    ],
)
def test_invalid_input(tmp_path: Path, bad: dict[str, object]) -> None:
    with client(tmp_path) as api:
        assert api.post(TASKS, json={"title": "Test", **bad}).status_code == 422


def test_approval_is_specific_revocable_and_single_use(tmp_path: Path) -> None:
    with client(tmp_path) as api:
        url = f"{TASKS}/{api.post(TASKS, json={'title': 'First'}).json()['id']}"
        other = f"{TASKS}/{api.post(TASKS, json={'title': 'Second'}).json()['id']}"
        approval = api.post(f"{url}/deletion", json={"version": 1}).json()
        body = {"request_id": approval["request_id"], "version": 1, "approve": True}
        assert api.post(f"{other}/decision", json=body).status_code == 403
        assert api.post(f"{url}/decision", json={**body, "approve": False}).status_code == 204
        assert api.post(f"{url}/decision", json=body).status_code == 403
        body["request_id"] = api.post(f"{url}/deletion", json={"version": 1}).json()["request_id"]
        api.put(f"{url}?version=1", json={"title": "Updated"})
        assert api.post(f"{url}/decision", json=body).status_code == 409
        assert len(api.get(TASKS).json()) == 2
        body["version"] = 2
        body["request_id"] = api.post(f"{url}/deletion", json={"version": 2}).json()["request_id"]
        assert api.post(f"{url}/decision", json=body).status_code == 204
        assert api.post(f"{url}/decision", json=body).status_code == 403
        assert api.get(TASKS).json()[0]["title"] == "Second"


def test_expired_request(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with client(tmp_path) as api:
        url = f"{TASKS}/{api.post(TASKS, json={'title': 'Keep'}).json()['id']}"
        request = api.post(f"{url}/deletion", json={"version": 1}).json()
        monkeypatch.setattr("workhub.approvals.time", lambda: 9999999999)
        assert api.post(f"{url}/decision", json={**request, "approve": True}).status_code == 403
        assert len(api.get(TASKS).json()) == 1


def test_shared_writes_are_not_available() -> None:
    with Session() as session:
        authorize(session, Operation.PRIVATE_EDIT)
        with pytest.raises(HTTPException) as rejected:
            authorize(session, Operation.SHARED_WRITE)
        assert rejected.value.status_code == 403


def test_expired_approvals_are_cleaned_without_a_browser(tmp_path: Path) -> None:
    with client(tmp_path) as api:
        task_id = api.post(TASKS, json={"title": "Keep"}).json()["id"]
        api.post(f"{TASKS}/{task_id}/deletion", json={"version": 1})
    engine = connect(tmp_path / "test.db")
    with Session(engine) as session, session.begin():
        request = session.get(DeleteRequest, task_id)
        assert request is not None
        request.expires = 0

    async def check_cleanup() -> None:
        stop = asyncio.Event()
        worker = asyncio.create_task(maintain_requests(engine, stop, interval=0.01))
        try:
            async with asyncio.timeout(3):
                while True:
                    with Session(engine) as session:
                        if session.get(DeleteRequest, task_id) is None:
                            break
                    await asyncio.sleep(0.01)
        finally:
            stop.set()
            await worker

    asyncio.run(check_cleanup())
    engine.dispose()
    with client(tmp_path) as reopened:
        assert reopened.get(TASKS).json()[0]["id"] == task_id
