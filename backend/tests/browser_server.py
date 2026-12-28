import os
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn
from fixtures_review import DemoGitHub, DemoReviewer

from workhub.main import create_app

with TemporaryDirectory(prefix="workhub-test-") as folder:
    port = int(os.getenv("DEMO_PORT", "18747"))
    app = create_app(
        Path(folder) / "browser.db", port=port, fixtures=(DemoGitHub(), DemoReviewer(2))
    )
    uvicorn.run(app, host="127.0.0.1", port=port, proxy_headers=False)
