import asyncio
from collections.abc import AsyncIterator
from contextlib import suppress
from datetime import UTC, datetime
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import Engine, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from .approvals import Operation, authorize
from .database import Base
from .diagnostics import Checks
from .integrations import PullRequest, ReviewError, Source
from .reviewer import Cli, Draft, Reviewer, SessionRejected
from .tasks import TaskFields, create_private_task

State = Literal[
    "Ready",
    "Queued",
    "Running",
    "Cancelling",
    "Needs input",
    "Succeeded",
    "Cancelled",
    "Failed",
    "Interrupted",
]
ACTIVE = {"Queued", "Running", "Cancelling"}


class Progress(BaseModel):
    message: str
    at: datetime
    sequence: int


class Review(BaseModel):
    task_id: str
    target: PullRequest
    state: State
    sequence: int
    run_id: str | None = None
    events: list[Progress] = Field(default_factory=list[Progress])
    draft: Draft | None = None

    def advance(self, state: State, message: str) -> None:
        self.state = state
        self.sequence += 1
        self.events.append(Progress(message=message, at=datetime.now(UTC), sequence=self.sequence))
        self.events = self.events[-32:]


class StoredReview(Base):
    __tablename__ = "reviews"
    task_id: Mapped[str] = mapped_column(primary_key=True)
    identity: Mapped[str] = mapped_column(unique=True)
    snapshot: Mapped[str]

    def read(self) -> Review:
        return Review.model_validate_json(self.snapshot)


def guard_deletion(session: Session, task_id: str) -> None:
    row = session.get(StoredReview, task_id)
    if row and row.read().state in ACTIVE:
        raise HTTPException(409, "Cancel the active review before deleting this task.")


class ReviewStore:
    def __init__(self, engine: Engine):
        self.engine = engine

    def all(self) -> list[Review]:
        with Session(self.engine) as session:
            authorize(session, Operation.READ)
            return [row.read() for row in session.scalars(select(StoredReview))]

    def get(self, task_id: str) -> Review:
        with Session(self.engine) as session:
            row = session.get(StoredReview, task_id)
            if not row:
                raise HTTPException(404, "Review task not found.")
            return row.read()

    def save(self, review: Review) -> None:
        with Session(self.engine) as session, session.begin():
            row = session.get(StoredReview, review.task_id)
            if not row:
                raise HTTPException(404, "Review task not found.")
            row.snapshot = review.model_dump_json()

    def attach(self, target: PullRequest) -> Review:
        with Session(self.engine) as session, session.begin():
            existing = session.scalar(
                select(StoredReview).where(StoredReview.identity == target.identity)
            )
            if existing:
                return existing.read()
            task = create_private_task(
                session,
                TaskFields(
                    title=f"Review #{target.number} · {target.title}"[:180],
                    project=target.repository[:80],
                    status="Ready",
                    description=f"{target.repository} · @{target.author}\nBase: {target.base}\nHead: {target.head}",
                    links=[HttpUrl(target.url)],
                ),
            )
            review = Review(task_id=task.id, target=target, state="Ready", sequence=0)
            review.advance("Ready", "Review task created")
            session.add(
                StoredReview(
                    task_id=task.id, identity=target.identity, snapshot=review.model_dump_json()
                )
            )
            return review


class ReviewJobs:
    def __init__(self, engine: Engine, source: Source, reviewer: Reviewer):
        self.store = ReviewStore(engine)
        self.checks = Checks(engine)
        self.source = source
        self.reviewer = reviewer
        self.queue: asyncio.Queue[tuple[str, str, str, Cli]] = asyncio.Queue()
        self.current: asyncio.Task[None] | None = None
        self.current_id: str | None = None

    def recover(self) -> None:
        for review in self.store.all():
            if review.state in ACTIVE:
                review.advance(
                    "Interrupted", "Service restarted. Check the previous attempt before retrying."
                )
                self.store.save(review)

    async def start(self, task_id: str, sequence: int, head: str, answer: str) -> Review:
        try:
            cli = await self.reviewer.describe()
        except ReviewError as error:
            raise HTTPException(503, str(error)) from None
        self.checks.require(cli)
        return self.enqueue(task_id, sequence, head, answer, cli)

    def enqueue(self, task_id: str, sequence: int, head: str, answer: str, cli: Cli) -> Review:
        review = self.store.get(task_id)
        if review.state in ACTIVE or sequence != review.sequence or head != review.target.head:
            raise HTTPException(409, "Review changed. Refresh before starting another run.")
        if review.state == "Succeeded":
            raise HTTPException(409, "A draft already exists for this revision.")
        context = ""
        if review.state == "Needs input" and review.draft:
            if not answer.strip():
                raise HTTPException(422, "Please answer the clarification first.")
            context = f"{review.draft.question}\n{answer}"
        review.run_id = str(uuid4())
        review.draft = None
        review.advance("Queued", "Private review queued")
        self.store.save(review)
        self.queue.put_nowait((task_id, review.run_id, context, cli))
        return review

    def cancel(self, task_id: str, run_id: str) -> Review:
        review = self.store.get(task_id)
        if review.run_id != run_id or review.state not in ("Running", "Queued", "Needs input"):
            raise HTTPException(409, "This run is no longer cancellable.")
        if self.current and self.current_id == run_id:
            review.advance("Cancelling", "Stopping private review")
            self.current.cancel()
        else:
            review.advance("Cancelled", "Review cancelled")
        self.store.save(review)
        return review

    async def worker(self) -> None:
        while True:
            task_id, run_id, context, cli = await self.queue.get()
            try:
                review = self.store.get(task_id)
                if review.run_id != run_id or review.state != "Queued":
                    continue
                self.current_id = run_id
                self.current = asyncio.create_task(self.execute(review, context, cli))
                await self.current
            except asyncio.CancelledError:
                worker = asyncio.current_task()
                if worker and worker.cancelling():
                    raise
                self.advance(self.store.get(task_id), "Cancelled", "Review cancelled")
            except HTTPException as error:
                if error.status_code != 404:
                    raise
            finally:
                self.queue.task_done()
                self.current = None
                self.current_id = None

    def advance(self, review: Review, state: State, message: str) -> None:
        review.advance(state, message)
        self.store.save(review)

    async def execute(self, review: Review, context: str, cli: Cli) -> None:
        def progress(message: str) -> None:
            self.advance(review, "Running", message)

        try:
            async with asyncio.timeout(600):
                if await self.reviewer.describe() != cli:
                    raise ReviewError("Codex CLI changed. Test it again before reviewing.")
                progress("Checking GitHub account and revision")
                changes = await self.source.changes(review.target)
                files = len(changes.patches)
                progress(
                    f"Preparing private review · {files} file{'s' if files != 1 else ''}"
                    f" · {changes.discussion.summary()}"
                )
                draft = await self.reviewer.review(changes, context, progress)
                draft.validate_evidence(changes.patches)
                review.draft = draft
                if draft.question:
                    self.advance(review, "Needs input", "Codex requested clarification")
                else:
                    self.advance(review, "Succeeded", "Private draft ready")
        except TimeoutError:
            self.advance(review, "Failed", "Review timed out after 10 minutes.")
        except SessionRejected as error:
            self.checks.record(cli, False, str(error))
            self.advance(review, "Failed", str(error))
        except ReviewError as error:
            self.advance(review, "Failed", str(error))
        except Exception:
            self.advance(review, "Failed", "Review failed. Check the local integrations and retry.")

    async def shutdown(self, worker: asyncio.Task[None]) -> None:
        worker.cancel()
        with suppress(asyncio.CancelledError):
            await worker

    async def events(self, task_id: str, cursor: int) -> AsyncIterator[str]:
        while True:
            try:
                review = self.store.get(task_id)
            except HTTPException:
                yield "event: removed\ndata: {}\n\n"
                return
            if cursor != review.sequence or review.state not in ACTIVE:
                kind = (
                    "snapshot"
                    if cursor < review.events[0].sequence - 1 or cursor > review.sequence
                    else "progress"
                )
                yield f"id: {review.sequence}\nevent: {kind}\ndata: {review.model_dump_json()}\n\n"
                cursor = review.sequence
            else:
                yield ": keep-alive\n\n"
            if review.state not in ACTIVE:
                return
            await asyncio.sleep(0.6)
