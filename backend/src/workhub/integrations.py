import asyncio
import os
import re
import sys
from collections.abc import Awaitable, Callable
from contextlib import suppress
from typing import Literal, Protocol

from mcp.types import CallToolResult
from pydantic import BaseModel, Field, TypeAdapter, ValidationError


class ReviewError(Exception):
    """Only fixed, user-facing messages belong here, never provider output."""


class PullRequest(BaseModel):
    account: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    repository: str = Field(pattern=r"^[a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+$")
    number: int = Field(gt=0)
    title: str
    author: str
    head: str = Field(pattern="^[a-f0-9]{40}$")
    base: str = Field(pattern="^[a-f0-9]{40}$")
    files: int = Field(ge=0)

    @property
    def url(self) -> str:
        return f"https://github.com/{self.repository}/pull/{self.number}"

    @property
    def identity(self) -> str:
        return f"{self.account}:{self.repository}:{self.number}:{self.base}:{self.head}"


class Patch(BaseModel):
    filename: str
    patch: str = Field(min_length=1)


class GitHubFile(Patch):
    additions: int
    deletions: int

    def checked_patch(self) -> Patch:
        lines = self.patch.split("\n")
        if (
            sum(line.startswith("+") for line in lines) != self.additions
            or sum(line.startswith("-") for line in lines) != self.deletions
        ):
            raise ReviewError("GitHub returned a partial patch. Review it in GitHub.")
        return Patch(filename=self.filename, patch=self.patch)


DESCRIPTION_LIMIT = 8000
COMMENT_LIMIT = 2000
COMMENTS_LIMIT = 12000


class Comment(BaseModel):
    author: str
    body: str


class Discussion(BaseModel):
    description: str = ""
    comments: list[Comment] = Field(default_factory=list[Comment])
    truncated: bool = False

    def summary(self) -> str:
        parts = ["description"] if self.description.strip() else []
        if self.comments:
            parts.append(f"{len(self.comments)} comment{'s' if len(self.comments) != 1 else ''}")
        text = " and ".join(parts) or "no PR discussion"
        return f"{text} (truncated)" if self.truncated else text


class Changes(BaseModel):
    patches: list[Patch]
    discussion: Discussion = Field(default_factory=Discussion)


class Inbox(BaseModel):
    account: str
    requests: list[PullRequest]


class Source(Protocol):
    async def account(self) -> str: ...
    async def inbox(self) -> Inbox: ...
    async def changes(self, target: PullRequest) -> Changes: ...


class Listing(Protocol):
    async def inbox(self) -> Inbox: ...


class MCPListing:
    def __init__(
        self, call: Callable[[str, dict[str, str]], Awaitable[CallToolResult]], account: str
    ):
        self.call = call
        self.account = account

    async def inbox(self) -> Inbox:
        result = await self.call("list_review_requests", {"account": self.account})
        if result.isError or result.structuredContent is None:
            raise ReviewError("The selected MCP connection cannot list review requests.")
        return Inbox.model_validate(result.structuredContent)


class Connections:
    def __init__(self) -> None:
        self.adapters: dict[tuple[str, str], Listing] = {}

    def register(self, provider: str, account: str, source: Listing) -> None:
        self.adapters[provider, account] = source

    async def read(self, provider: str, account: str) -> Inbox:
        adapter = self.adapters.get((provider, account))
        if not adapter:
            raise ReviewError("No matching read capability for that account.")
        result = await adapter.inbox()
        if result.account != account or any(pr.account != account for pr in result.requests):
            raise ReviewError("Account changed. Reconnect to the selected account.")
        return result


async def stop_tree(pid: int) -> None:
    # npm installs CLIs on Windows as .cmd shims: cmd.exe -> node -> the real program.
    # Ending only cmd.exe would leave the model call running and its pipes open.
    with suppress(OSError):
        killer = await asyncio.create_subprocess_exec(
            "taskkill",
            "/PID",
            str(pid),
            "/T",
            "/F",
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.DEVNULL,
        )
        await killer.wait()


async def stop_process(process: asyncio.subprocess.Process) -> None:
    if process.returncode is not None:
        return
    if sys.platform == "win32":
        await stop_tree(process.pid)
    with suppress(ProcessLookupError):
        process.terminate()
    try:
        await asyncio.wait_for(process.communicate(), timeout=2)
    except TimeoutError:
        with suppress(ProcessLookupError):
            process.kill()
        await process.communicate()


async def gh(*args: str, limit: int = 1024 * 1024) -> bytes:
    try:
        process = await asyncio.create_subprocess_exec(
            "gh",
            "api",
            "--hostname",
            "github.com",
            *args,
            env={**os.environ, "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1"},
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
    except OSError:
        raise ReviewError("GitHub CLI is unavailable. Install gh and sign in locally.") from None
    try:
        async with asyncio.timeout(30):
            assert process.stdout
            output = bytearray()
            while chunk := await process.stdout.read(65536):
                output.extend(chunk)
                if len(output) > limit:
                    raise ReviewError("This response exceeds the private review size limit.")
            if await process.wait():
                raise ReviewError(
                    "GitHub request failed. Check gh sign-in, network and repository access."
                )
            return bytes(output)
    except TimeoutError:
        raise ReviewError("GitHub timed out. Try refreshing the requests.") from None
    finally:
        await stop_process(process)


class Login(BaseModel):
    login: str


class CommentNode(BaseModel):
    author: Login | None
    body: str
    isMinimized: bool


class CommentPage(BaseModel):
    totalCount: int
    nodes: list[CommentNode]


class Node(BaseModel):
    number: int
    title: str
    author: Login | None
    headRefOid: str
    baseRefOid: str
    changedFiles: int
    state: Literal["OPEN"]
    repository: dict[str, str]
    body: str = ""
    comments: CommentPage | None = None

    def discussion(self) -> Discussion:
        page = self.comments or CommentPage(totalCount=0, nodes=[])
        truncated = len(self.body) > DESCRIPTION_LIMIT or page.totalCount > len(page.nodes)
        budget = COMMENTS_LIMIT
        recent: list[Comment] = []
        for node in reversed(page.nodes):
            if node.isMinimized or not node.body.strip():
                continue
            body = node.body[:COMMENT_LIMIT]
            if len(body) > budget:
                truncated = True
                break
            truncated = truncated or len(node.body) > COMMENT_LIMIT
            budget -= len(body)
            recent.append(Comment(author=node.author.login if node.author else "ghost", body=body))
        return Discussion(
            description=self.body[:DESCRIPTION_LIMIT], comments=recent[::-1], truncated=truncated
        )

    def target(self, account: str) -> PullRequest:
        return PullRequest(
            account=account,
            repository=self.repository["nameWithOwner"],
            number=self.number,
            title=self.title,
            author=self.author.login if self.author else "ghost",
            head=self.headRefOid,
            base=self.baseRefOid,
            files=self.changedFiles,
        )


class QueryData(BaseModel):
    viewer: Login
    search: dict[str, list[Node]] | None = None
    repository: dict[str, Node] | None = None


class QueryResult(BaseModel):
    data: QueryData


FIELDS = (
    "number title author{login} repository{nameWithOwner} headRefOid baseRefOid changedFiles state"
)
SEARCH = """query { viewer { login } search(type:ISSUE, first:30,
    query:"is:open is:pr review-requested:@me sort:updated-desc") {
    nodes { ... on PullRequest { FIELDS } } } }""".replace("FIELDS", FIELDS)
LOOKUP = """query($owner:String!, $repo:String!, $number:Int!){ viewer{login}
    repository(owner:$owner,name:$repo){pullRequest(number:$number){ FIELDS
    body comments(last:30){ totalCount nodes{ author{login} body isMinimized } } }} }""".replace(
    "FIELDS", FIELDS
)


class GitHub:
    async def account(self) -> str:
        try:
            return Login.model_validate_json(await gh("user")).login
        except ValidationError:
            raise ReviewError("Cannot identify the current GitHub account.") from None

    async def inbox(self) -> Inbox:
        raw = await gh("graphql", "-f", f"query={SEARCH}")
        try:
            data = QueryResult.model_validate_json(raw).data
            if data.search is None:
                raise KeyError
            account = data.viewer.login
            return Inbox(
                account=account, requests=[node.target(account) for node in data.search["nodes"]]
            )
        except (ValidationError, KeyError):
            raise ReviewError("GitHub did not return a complete review inbox.") from None

    async def verify(self, target: PullRequest) -> Discussion:
        owner, repo = target.repository.split("/")
        raw = await gh(
            "graphql",
            "-f",
            f"query={LOOKUP}",
            "-f",
            f"owner={owner}",
            "-f",
            f"repo={repo}",
            "-F",
            f"number={target.number}",
        )
        try:
            data = QueryResult.model_validate_json(raw).data
            node = data.repository["pullRequest"] if data.repository else None
            if not node or node.target(data.viewer.login).identity != target.identity:
                raise ValueError
            return node.discussion()
        except (ValueError, KeyError):
            raise ReviewError(
                "Pull request or account changed. Refresh and select the current revision."
            ) from None

    async def changes(self, target: PullRequest) -> Changes:
        if not 0 < target.files <= 100:
            raise ReviewError("Private reviews support 1–100 text files. Review this PR in GitHub.")
        await self.verify(target)
        raw = await gh(f"repos/{target.repository}/pulls/{target.number}/files?per_page=100")
        discussion = await self.verify(target)
        try:
            files = TypeAdapter(list[GitHubFile]).validate_json(raw)
            changes = [file.checked_patch() for file in files]
        except ValidationError:
            raise ReviewError(
                "GitHub omitted a patch or returned a binary file. Review it in GitHub."
            ) from None
        if (
            len(changes) != target.files
            or sum(len(item.patch.encode()) for item in changes) > 96000
        ):
            raise ReviewError("Incomplete or oversized change set. Review it in GitHub.")
        return Changes(patches=changes, discussion=discussion)


def changed_lines(patches: list[Patch]) -> set[tuple[str, int]]:
    result: set[tuple[str, int]] = set()
    for patch in patches:
        number = 0
        for line in patch.patch.splitlines():
            if match := re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line):
                number = int(match[1])
            elif number and line.startswith((" ", "+")):
                result.add((patch.filename, number))
                number += 1
    return result
