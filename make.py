"""Workhub task runner for macOS, Linux and Windows.

Usage: python make.py <target>. `make <target>` calls this file, so both behave the same.
Standard library only: it has to run before any dependency is installed.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
TOOLS = ROOT / ".tools"
WINDOWS = os.name == "nt"
BIN = "Scripts" if WINDOWS else "bin"
PYTHON = BACKEND / ".venv" / BIN / ("python.exe" if WINDOWS else "python")
NODE_BIN = TOOLS / "node_modules" / ".bin"
PNPM_VERSION = "11.25.0"
UV_VERSION = "0.14.0"

ENV = os.environ.copy()
ENV["UV_CACHE_DIR"] = str(ROOT / ".cache" / "uv")
ENV["PYTHONPATH"] = str(BACKEND / "src")
ENV.setdefault("PORT", "8747")
ENV.setdefault("WORKHUB_DB", str(ROOT / ".workhub" / "workspace.sqlite3"))
ENV["PATH"] = os.pathsep.join([str(TOOLS / BIN), str(NODE_BIN), ENV.get("PATH", "")])


def find(program, folder=None):
    """Resolve a program to a full path so Windows .cmd and .exe shims start without a shell."""
    return shutil.which(str(program), path=str(folder) if folder else ENV["PATH"])


def run(program, *args, cwd=ROOT, **extra):
    path = find(program)
    if not path:
        sys.exit(f"{program} was not found. Run 'python make.py setup' first.")
    code = subprocess.run([path, *args], cwd=cwd, env={**ENV, **extra}).returncode
    if code:
        sys.exit(code)


def python(*args, cwd=ROOT, **extra):
    run(PYTHON, *args, cwd=cwd, **extra)


def web(*args):
    run("pnpm", "--dir", "frontend", *args)


def setup():
    if not find("uv"):
        subprocess.run([sys.executable, "-m", "venv", str(TOOLS)], check=True)
        run(TOOLS / BIN / "python", "-m", "pip", "install", f"uv=={UV_VERSION}")
    pnpm = find("pnpm", NODE_BIN)
    found = pnpm and subprocess.run([pnpm, "--version"], capture_output=True, text=True, env=ENV)
    if not found or found.stdout.strip() != PNPM_VERSION:
        run("npm", "install", "--prefix", str(TOOLS), f"pnpm@{PNPM_VERSION}", "--no-audit", "--no-fund")
    run("uv", "sync", "--directory", "backend", "--locked", "--python", "3.13")
    web("install", "--frozen-lockfile", "--store-dir", str(ROOT / ".pnpm-store"))


def tools():
    if not (PYTHON.is_file() and find("pnpm", NODE_BIN) and (ROOT / "frontend" / "node_modules").is_dir()):
        sys.exit("Local tools are missing. Run 'python make.py setup' (or 'make setup') first.")


def schema():
    tools()
    python("-m", "workhub", "--schema", "frontend/openapi.json")


def generate():
    schema()
    web("run", "generate")


def check_contract():
    schema()
    web("run", "generate", "--check")


def lint():
    tools()
    run(BACKEND / ".venv" / BIN / "ruff", "check", "backend")
    run(BACKEND / ".venv" / BIN / "ruff", "format", "--check", "backend")
    web("run", "lint")


def typecheck():
    tools()
    run(find("pyright", ROOT / "frontend" / "node_modules" / ".bin") or "pyright", cwd=BACKEND)
    web("run", "typecheck")


def test():
    tools()
    python("-m", "pytest", "-q", cwd=BACKEND)
    web("run", "test")


def build():
    tools()
    web("run", "build")


def start():
    python("-m", "workhub")


def dev():
    build()
    python("-m", "workhub", "--reload", cwd=BACKEND)


def demo():
    build()
    python("backend/tests/browser_server.py", DEMO_PORT="8748")


def e2e():
    build()
    web("run", "e2e")


def check():
    for step in (check_contract, lint, typecheck, test, e2e):
        step()


TARGETS = {
    "setup": setup,
    "generate": generate,
    "check-contract": check_contract,
    "lint": lint,
    "typecheck": typecheck,
    "test": test,
    "build": build,
    "start": start,
    "dev": dev,
    "demo": demo,
    "e2e": e2e,
    "check": check,
}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TARGETS:
        sys.exit("Usage: python make.py <target>\nTargets: " + ", ".join(TARGETS))
    try:
        TARGETS[sys.argv[1]]()
    except KeyboardInterrupt:
        sys.exit(130)
