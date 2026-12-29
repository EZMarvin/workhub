import argparse
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from codex_events import FIXTURES, outcome, sanitize

from workhub.reviewer import SAMPLE, Draft, command, environment, prompt, selected, version


async def record() -> Path:
    binary = selected()
    release = await version(binary)
    with TemporaryDirectory(prefix="workhub-record-") as directory:
        schema = Path(directory) / "draft.json"
        schema.write_text(json.dumps(Draft.model_json_schema()), encoding="utf-8")
        process = await asyncio.create_subprocess_exec(
            *command(binary, schema),
            cwd=directory,
            env=environment(),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
        )
        output, _ = await asyncio.wait_for(process.communicate(prompt(SAMPLE, "")), 300)
    events = [sanitize(json.loads(line)) for line in output.splitlines() if line.strip()]
    path = FIXTURES / f"{release}-{outcome(events)}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    return path


parser = argparse.ArgumentParser(
    description="Record one sanitized event stream from the selected Codex CLI. "
    "Sends the synthetic sample patch to the model once."
)
parser.add_argument("--send-synthetic-sample", action="store_true", required=True)
parser.parse_args()
print(asyncio.run(record()))
