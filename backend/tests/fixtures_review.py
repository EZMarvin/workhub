import asyncio
from collections.abc import Callable

from workhub.integrations import (
    Changes,
    Comment,
    Discussion,
    Inbox,
    Patch,
    PullRequest,
    ReviewError,
)
from workhub.reviewer import SAMPLE, Cli, Draft, Finding, SessionRejected

PR = PullRequest(
    account="demo-reviewer",
    repository="example/workspace",
    number=42,
    title="Handle empty batches in the daily summary",
    author="alex-demo",
    head="a3c9f1b2" * 5,
    base="c9d41211" * 5,
    files=1,
)
CHANGE = Patch(
    filename="summary.py",
    patch="@@ -10,1 +10,2 @@\n def average(batch):\n+    return sum(batch) / len(batch)",
)
DISCUSSION = Discussion(
    description="Averages each daily batch for the summary email.",
    comments=[Comment(author="sam-demo", body="Can a batch be empty on holidays?")],
)


class DemoGitHub:
    async def account(self) -> str:
        return PR.account

    async def inbox(self) -> Inbox:
        return Inbox(account=PR.account, requests=[PR])

    async def changes(self, target: PullRequest) -> Changes:
        if target != PR:
            raise ReviewError("Unexpected demo target.")
        return Changes(patches=[CHANGE], discussion=DISCUSSION)


class DemoReviewer:
    def __init__(self, delay: float = 0.01, clarify: bool = False):
        self.delay = delay
        self.clarify = clarify
        self.calls = 0
        self.tests = 0
        self.version = "demo"
        self.rejected = False

    async def describe(self) -> Cli:
        return Cli(path="simulated", version=self.version)

    async def candidates(self) -> list[Cli]:
        return []

    async def review(
        self, changes: Changes, context: str, progress: Callable[[str], None]
    ) -> Draft:
        sample = changes == SAMPLE
        if sample:
            self.tests += 1
        else:
            self.calls += 1
        if self.rejected:
            raise SessionRejected("Codex rejected the session. Run codex login before retrying.")
        progress("Simulating a private review")
        await asyncio.sleep(0 if sample else self.delay)
        if self.clarify and not context:
            return Draft(
                summary="Empty batch behavior is unclear.",
                question="What should an empty batch return?",
                findings=[],
            )
        return Draft(
            summary="An empty batch still causes a division by zero.",
            question=None,
            findings=[
                Finding(
                    path=changes.patches[0].filename,
                    line=11,
                    detail="Handle an empty batch before dividing, and add a regression test.",
                )
            ],
        )
