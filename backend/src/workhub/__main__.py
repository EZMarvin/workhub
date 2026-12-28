import argparse
import json
import os
from pathlib import Path

import uvicorn

from .main import local_app

parser = argparse.ArgumentParser()
parser.add_argument("--schema", type=Path)
parser.add_argument("--reload", action="store_true")
args = parser.parse_args()
if args.schema:
    args.schema.write_text(json.dumps(local_app().openapi()))
else:
    uvicorn.run(
        "workhub.main:local_app",
        factory=True,
        host="127.0.0.1",
        port=int(os.getenv("PORT", "8747")),
        reload=args.reload,
        reload_dirs=["src"] if args.reload else None,
        proxy_headers=False,
    )
