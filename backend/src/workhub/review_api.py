from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, StrictBool

from .integrations import Connections, Inbox, Login, PullRequest, ReviewError
from .review_jobs import Review, ReviewJobs


class Start(BaseModel):
    sequence: int
    head: str
    confirmed: StrictBool
    answer: str = Field(default="", max_length=1500)


class Workspace(BaseModel):
    demo: bool
    reviews: list[Review]


def review_routes(jobs: ReviewJobs, demo: bool) -> APIRouter:
    router = APIRouter(prefix="/api/reviews")
    connections = Connections()
    offered: dict[str, PullRequest] = {}

    @router.get("")
    async def workspace() -> Workspace:
        return Workspace(demo=demo, reviews=jobs.store.all())

    @router.post("/account")
    async def account() -> Login:
        try:
            login = await jobs.source.account()
            connections.register("github", login, jobs.source)
            return Login(login=login)
        except ReviewError as error:
            raise HTTPException(503, str(error)) from None

    @router.post("/inbox")
    async def inbox(body: Login) -> Inbox:
        try:
            result = await connections.read("github", body.login)
        except ReviewError as error:
            raise HTTPException(503, str(error)) from None
        offered.clear()
        offered.update({target.identity: target for target in result.requests})
        return result

    @router.post("/import")
    async def attach(body: PullRequest) -> Review:
        if offered.get(body.identity) != body:
            raise HTTPException(409, "Refresh the inbox and select a listed revision.")
        return jobs.store.attach(body)

    @router.post("/{task_id}/start")
    async def start(task_id: str, body: Start) -> Review:
        if not body.confirmed:
            raise HTTPException(403, "Confirm this private review first.")
        return await jobs.start(task_id, body.sequence, body.head, body.answer)

    @router.post("/{task_id}/cancel/{run_id}")
    async def cancel(task_id: str, run_id: str) -> Review:
        return jobs.cancel(task_id, run_id)

    @router.get("/{task_id}/events", response_class=StreamingResponse)
    async def stream(
        task_id: str, cursor: int = 0, last_event_id: int | None = Header(None)
    ) -> StreamingResponse:
        jobs.store.get(task_id)
        return StreamingResponse(
            jobs.events(task_id, last_event_id if last_event_id is not None else cursor),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no"},
        )

    return router
