from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from typing import Literal
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StrictBool, TypeAdapter, field_validator
from sqlalchemy import Engine, select
from sqlalchemy.orm import Mapped, Session, mapped_column
from sqlalchemy.orm.exc import StaleDataError

from .approvals import ApprovalRequest, Operation, authorize, deny_delete, request_delete
from .database import Base


class TaskFields(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    title: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=10000)
    project: str = Field(default="", max_length=80)
    status: Literal[
        "Backlog", "Ready", "In progress", "Blocked", "Needs review", "Done", "Cancelled"
    ] = "Backlog"
    priority: Literal["Urgent", "High", "Medium", "Low", "None"] = "None"
    due: date | None = None
    links: list[HttpUrl] = Field(default_factory=list[HttpUrl], max_length=10)

    @field_validator("links")
    @classmethod
    def check_links(cls, links: list[HttpUrl]) -> list[HttpUrl]:
        if any(link.username or link.password for link in links):
            raise ValueError("Links must not include credentials")
        return links


class Revision(BaseModel):
    version: int = Field(ge=1)


class Change(BaseModel):
    at: datetime
    message: str


class Task(TaskFields, Revision):
    id: str
    history: list[Change]


class Decision(Revision):
    request_id: str
    approve: StrictBool


history_codec = TypeAdapter(list[Change])


class Record(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = mapped_column(primary_key=True)
    version: Mapped[int] = mapped_column()
    payload: Mapped[str]
    history: Mapped[str]
    __mapper_args__ = {"version_id_col": version}

    def read(self) -> Task:
        return Task(
            id=self.id,
            version=self.version,
            history=history_codec.validate_json(self.history),
            **TaskFields.model_validate_json(self.payload).model_dump(),
        )


def current(session: Session, task_id: str, version: int) -> Record:
    record = session.get(Record, task_id)
    if record is None:
        raise HTTPException(404, "This task no longer exists.")
    if record.version != version:
        raise HTTPException(409, "This task changed. Reopen it to see the latest version.")
    return record


def create_private_task(session: Session, fields: TaskFields) -> Task:
    authorize(session, Operation.PRIVATE_EDIT)
    change = Change(at=datetime.now(UTC), message="Task created")
    record = Record(
        id=str(uuid4()),
        payload=fields.model_dump_json(),
        history=history_codec.dump_json([change]).decode(),
    )
    session.add(record)
    session.flush()
    return record.read()


def task_routes(engine: Engine, guard_deletion: Callable[[Session, str], None]) -> APIRouter:
    router = APIRouter(prefix="/api/tasks")

    def transaction() -> Iterator[Session]:
        try:
            with Session(engine) as session, session.begin():
                yield session
        except StaleDataError as error:
            raise HTTPException(409, "Task changed. Refresh and try again.") from error

    db = Depends(transaction, scope="function")

    @router.get("")
    def list_tasks(session: Session = db) -> list[Task]:
        authorize(session, Operation.READ)
        return [row.read() for row in session.scalars(select(Record))]

    @router.post("", status_code=201)
    def create_task(fields: TaskFields, session: Session = db) -> Task:
        return create_private_task(session, fields)

    @router.put("/{task_id}")
    def edit_task(task_id: str, version: int, fields: TaskFields, session: Session = db) -> Task:
        authorize(session, Operation.PRIVATE_EDIT)
        record = current(session, task_id, version)
        before = record.read()
        changed = [
            key for key, value in fields.model_dump().items() if getattr(before, key) != value
        ]
        if not changed:
            return before
        message = "Updated " + ", ".join(changed)
        if changed == ["status"]:
            message = f"{before.status} → {fields.status}"
        before.history.append(Change(at=datetime.now(UTC), message=message))
        record.payload = fields.model_dump_json()
        record.history = history_codec.dump_json(before.history).decode()
        session.flush()
        return record.read()

    @router.post("/{task_id}/deletion")
    def propose_delete(task_id: str, body: Revision, session: Session = db) -> ApprovalRequest:
        current(session, task_id, body.version)
        return request_delete(session, task_id, body.version)

    @router.post("/{task_id}/decision", status_code=204)
    def decide(task_id: str, body: Decision, session: Session = db) -> None:
        if not body.approve:
            deny_delete(session, task_id, body.request_id)
            return
        authorize(
            session,
            Operation.DELETE_TASK,
            task_id=task_id,
            version=body.version,
            request_id=body.request_id,
        )
        guard_deletion(session, task_id)
        session.delete(current(session, task_id, body.version))
        session.flush()

    return router
