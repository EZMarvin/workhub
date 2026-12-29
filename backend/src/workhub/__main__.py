import argparse
import json
import os
import sys
from pathlib import Path

import uvicorn

from .main import local_app

parser = argparse.ArgumentParser()
parser.add_argument("--schema", type=Path)
parser.add_argument("--reload", action="store_true")
args = parser.parse_args()
if args.schema:
    args.schema.write_text(json.dumps(local_app().openapi()), encoding="utf-8")
else:
    # uvicorn's reloader runs a selector event loop on Windows, which cannot start gh or codex.
    reload = args.reload and sys.platform != "win32"
    if args.reload and not reload:
        print("Source reload is unavailable on Windows. Restart after backend edits.")
    uvicorn.run(
        "workhub.main:local_app",
        factory=True,
        host="127.0.0.1",
        port=int(os.getenv("PORT", "8747")),
        reload=reload,
        reload_dirs=["src"] if reload else None,
        proxy_headers=False,
    )
