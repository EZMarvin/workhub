import asyncio
from enum import StrEnum, auto
from time import time
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import Engine, delete
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Mapped, Session, mapped_column

from .database import Base


class Operation(StrEnum):
    READ = auto()
    PRIVATE_EDIT = auto()
    DELETE_TASK = auto()
    SHARED_WRITE = auto()


class DeleteRequest(Base):
    __tablename__ = "delete_requests"
    task_id: Mapped[str] = mapped_column(primary_key=True)
    version: Mapped[int]
    request_id: Mapped[str] = mapped_column(unique=True)
    expires: Mapped[int]


class ApprovalRequest(BaseModel):
    request_id: str
    task_id: str
    version: int
    expires: int


def purge_expired(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(delete(DeleteRequest).where(DeleteRequest.expires <= time()))


async def maintain_requests(engine: Engine, stop: asyncio.Event, interval: float = 300) -> None:
    while not stop.is_set():
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except TimeoutError:
            await asyncio.to_thread(purge_expired, engine)


def request_delete(session: Session, task_id: str, version: int) -> ApprovalRequest:
    request = ApprovalRequest(
        task_id=task_id, version=version, request_id=str(uuid4()), expires=int(time()) + 300
    )
    values = request.model_dump()
    session.execute(
        insert(DeleteRequest)
        .values(**values)
        .on_conflict_do_update(index_elements=[DeleteRequest.task_id], set_=values)
    )
    return request


def deny_delete(session: Session, task_id: str, request_id: str) -> None:
    session.execute(
        delete(DeleteRequest).where(
            DeleteRequest.task_id == task_id, DeleteRequest.request_id == request_id
        )
    )


def authorize(
    session: Session,
    operation: Operation,
    *,
    task_id: str = "",
    version: int = 0,
    request_id: str = "",
) -> None:
    if operation in (Operation.READ, Operation.PRIVATE_EDIT):
        return
    if operation == Operation.DELETE_TASK:
        consumed = session.scalar(
            delete(DeleteRequest)
            .where(
                DeleteRequest.task_id == task_id,
                DeleteRequest.request_id == request_id,
                DeleteRequest.version == version,
                DeleteRequest.expires > time(),
            )
            .returning(DeleteRequest.task_id)
        )
        if consumed:
            return
    raise HTTPException(403, "Approval missing or expired. Request a new confirmation.")
