import json
from pathlib import Path

from workhub.reviewer import NOTICES

FIXTURES = Path(__file__).parent / "fixtures" / "codex"
REDACTED = "<redacted>"
REJECTED = "401 Unauthorized: Invalid session " + REDACTED

type Json = dict[str, Json] | list[Json] | str | int | float | bool | None


def sanitize(value: Json, key: str = "", answer: bool = False) -> Json:
    if isinstance(value, dict):
        kind = value.get("type")
        return {name: sanitize(item, name, kind == "agent_message") for name, item in value.items()}
    if isinstance(value, list):
        return [sanitize(item, key) for item in value]
    if not isinstance(value, str) or key == "type" or (key == "text" and answer):
        return value
    if key == "message":
        lowered = value.lower()
        if "401 unauthorized" in lowered or "invalid session" in lowered:
            return REJECTED
        for notice in NOTICES:
            if value.startswith(notice):
                return notice + REDACTED
    return REDACTED


def outcome(events: list[Json]) -> str:
    if any(REJECTED in json.dumps(event) for event in events):
        return "rejected"
    records = [event for event in events if isinstance(event, dict)]
    completed = any(event.get("type") == "turn.completed" for event in records)
    answered = any(
        isinstance(item := event.get("item"), dict) and item.get("type") == "agent_message"
        for event in records
    )
    return "draft" if completed and answered else "failed"
