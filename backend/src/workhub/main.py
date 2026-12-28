import asyncio
import os
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .approvals import maintain_requests
from .database import BACKEND, connect, migrate
from .diagnostics import diagnostic_routes
from .integrations import GitHub, Source
from .review_api import review_routes
from .review_jobs import ReviewJobs, guard_deletion
from .reviewer import Codex, Reviewer
from .tasks import task_routes


def create_app(
    path: Path, port: int = 8747, *, fixtures: tuple[Source, Reviewer] | None = None
) -> FastAPI:
    engine = connect(path)
    source, reviewer = fixtures or (GitHub(), Codex())
    jobs = ReviewJobs(engine, source, reviewer)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        migrate(engine)
        jobs.recover()
        reviews = asyncio.create_task(jobs.worker())
        stop = asyncio.Event()
        worker = asyncio.create_task(maintain_requests(engine, stop))
        try:
            yield
        finally:
            stop.set()
            await jobs.shutdown(reviews)
            await worker
            engine.dispose()

    app = FastAPI(title="Workhub", lifespan=lifespan, docs_url=None, redoc_url=None)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    @app.middleware("http")
    async def local_only(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        host = request.headers.get("host")
        origin = request.headers.get("origin")
        if (
            host not in hosts
            or origin not in (None, f"http://{host}")
            or (
                request.url.path.startswith("/api/")
                and request.headers.get("sec-fetch-site") in ("cross-site", "same-site")
            )
            or (request.method not in ("GET", "HEAD") and not origin)
        ):
            return JSONResponse({"detail": "Local origin required"}, status_code=403)
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    app.include_router(task_routes(engine, guard_deletion))
    app.include_router(review_routes(jobs, demo=fixtures is not None))
    app.include_router(diagnostic_routes(reviewer, jobs.checks, simulated=fixtures is not None))
    static = BACKEND.parent / "frontend" / "dist"
    if static.exists():
        app.mount("/", StaticFiles(directory=static, html=True))
    return app


def local_app() -> FastAPI:
    default = BACKEND.parent / ".workhub" / "workspace.sqlite3"
    return create_app(Path(os.getenv("WORKHUB_DB", default)), int(os.getenv("PORT", "8747")))
