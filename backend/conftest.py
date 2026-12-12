"""
Pytest bootstrap for the GOVERN.AI API tests.

Default (nothing configured): starts a throw-away backend with uvicorn on a free
local port, against a fresh database ``governai_test_<random>`` on
``TEST_MONGO_URL`` (default ``mongodb://localhost:27017``), with demo users and
demo data seeded and random secrets. The database is dropped at the end.
Only requirement: a reachable MongoDB.

External server: set ``API_BASE_URL`` (e.g. http://localhost:8001) and
``TEST_PASSWORD`` (the DEMO_PASSWORD of that server, seeded with
SEED_DEMO_USERS=true and SEED_DEMO_DATA=true). Never point this at production:
the tests create, modify and delete data.

It also prints an explicit warning when LLM tests were skipped, so a green run
never hides that the real AI provider paths were not exercised.
"""
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx

_LLM_MARKERS = ("llm", "sovereign")
_server = {"proc": None, "mongo_url": None, "db_name": None}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pytest_configure(config):
    if os.environ.get("API_BASE_URL"):
        if not os.environ.get("TEST_PASSWORD"):
            raise RuntimeError("API_BASE_URL is set: also set TEST_PASSWORD (the server's DEMO_PASSWORD)")
        return

    mongo_url = os.environ.get("TEST_MONGO_URL", "mongodb://localhost:27017")
    db_name = f"governai_test_{secrets.token_hex(4)}"
    password = "test-" + secrets.token_urlsafe(12)
    port = _free_port()
    env = {
        **os.environ,
        "ENVIRONMENT": "test",
        "MONGO_URL": mongo_url,
        "DB_NAME": db_name,
        "SECRET_KEY": secrets.token_urlsafe(48),
        "SEED_DEMO_USERS": "true",
        "SEED_DEMO_DATA": "true",
        "DEMO_PASSWORD": password,
        "ADMIN_PASSWORD": "",
        "CORS_ORIGINS": "http://localhost:3000",
        "LOGIN_RATE_LIMIT": "1000/minute",
        "REDIS_URL": "",
    }
    log = open(Path(__file__).parent / "tests" / ".test_server.log", "w")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", str(port)],
        cwd=str(Path(__file__).parent), env=env, stdout=log, stderr=subprocess.STDOUT,
    )
    _server.update(proc=proc, mongo_url=mongo_url, db_name=db_name)
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + 60
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"Test backend exited early (code {proc.returncode}); see tests/.test_server.log")
        try:
            if httpx.get(f"{base}/api/health", timeout=2).status_code == 200:
                break
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    else:
        proc.terminate()
        raise RuntimeError("Test backend did not become healthy in 60s (is MongoDB running?)")
    os.environ["API_BASE_URL"] = base
    os.environ["TEST_PASSWORD"] = password


def pytest_unconfigure(config):
    proc = _server.get("proc")
    if not proc:
        return
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    try:
        import pymongo
        client = pymongo.MongoClient(_server["mongo_url"], serverSelectionTimeoutMS=3000)
        client.drop_database(_server["db_name"])
        client.close()
    except Exception:
        pass


def _skip_reason(report) -> str:
    lr = getattr(report, "longrepr", None)
    if isinstance(lr, tuple) and len(lr) == 3:
        return str(lr[2]).replace("Skipped: ", "").strip()
    return str(lr) if lr else "no reason provided"


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    skipped = terminalreporter.stats.get("skipped", [])
    llm_skipped = [r for r in skipped if any(m in getattr(r, "keywords", {}) for m in _LLM_MARKERS)]
    if not llm_skipped:
        return
    tw = terminalreporter
    tw.write_sep("=", "LLM COVERAGE WARNING", red=True, bold=True)
    tw.write_line("These LLM tests were SKIPPED: real calls to the AI providers were not verified:", red=True)
    for r in llm_skipped:
        tw.write_line(f"  SKIPPED: {r.nodeid} - {_skip_reason(r)}", yellow=True)
    tw.write_line("Set OPENAI_API_KEY / PUBLICAI_API_KEY to exercise the LLM paths.", red=True)
