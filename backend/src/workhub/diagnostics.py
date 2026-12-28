import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StrictBool
from sqlalchemy import Engine
from sqlalchemy.orm import Mapped, Session, mapped_column

from .database import Base
from .integrations import ReviewError
from .reviewer import Cli, Reviewer, preflight


class AgentCheck(Base):
    __tablename__ = "agent_checks"
    identity: Mapped[str] = mapped_column(primary_key=True)
    passed: Mapped[bool]
    message: Mapped[str]
    checked_at: Mapped[str]


class Check(BaseModel):
    passed: bool
    message: str
    checked_at: datetime


class Checks:
    def __init__(self, engine: Engine):
        self.engine = engine

    def get(self, cli: Cli) -> Check | None:
        with Session(self.engine) as session:
            row = session.get(AgentCheck, cli.identity)
            return row and Check.model_validate(row, from_attributes=True)

    def record(self, cli: Cli, passed: bool, message: str) -> Check:
        check = Check(passed=passed, message=message, checked_at=datetime.now(UTC))
        with Session(self.engine) as session, session.begin():
            session.merge(
                AgentCheck(
                    identity=cli.identity,
                    passed=passed,
                    message=message,
                    checked_at=check.checked_at.isoformat(),
                )
            )
        return check

    def require(self, cli: Cli) -> None:
        check = self.get(cli)
        if not check or not check.passed:
            raise HTTPException(409, "Test this Codex CLI before starting a private review.")


class CodexStatus(BaseModel):
    simulated: bool
    selected: Cli | None
    problem: str | None
    check: Check | None
    candidates: list[Cli]


class Confirm(BaseModel):
    confirmed: StrictBool


def diagnostic_routes(reviewer: Reviewer, checks: Checks, simulated: bool) -> APIRouter:
    router = APIRouter(prefix="/api/agents/codex")
    testing = asyncio.Lock()

    async def status() -> CodexStatus:
        selected, problem = None, None
        try:
            selected = await reviewer.describe()
        except ReviewError as error:
            problem = str(error)
        return CodexStatus(
            simulated=simulated,
            selected=selected,
            problem=problem,
            check=selected and checks.get(selected),
            candidates=await reviewer.candidates(),
        )

    @router.get("")
    async def current() -> CodexStatus:
        return await status()

    @router.post("/test")
    async def test(body: Confirm) -> CodexStatus:
        if not body.confirmed:
            raise HTTPException(403, "Confirm the Codex test first.")
        if testing.locked():
            raise HTTPException(409, "A Codex test is already running.")
        async with testing:
            try:
                cli = await reviewer.describe()
            except ReviewError as error:
                raise HTTPException(503, str(error)) from None
            try:
                async with asyncio.timeout(180):
                    await preflight(reviewer)
                checks.record(cli, True, "Codex returned a valid synthetic draft.")
            except TimeoutError:
                checks.record(cli, False, "Codex test timed out after 3 minutes.")
            except ReviewError as error:
                checks.record(cli, False, str(error))
            except Exception:
                checks.record(cli, False, "Codex test failed. Check the CLI and retry.")
        return await status()

    return router
