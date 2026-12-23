"""Throw-away backend processes for the tests (see conftest.py)."""
import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pymongo

BACKEND = Path(__file__).resolve().parent.parent


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Backend:
    def __init__(self, mongo_url, db_name=None, log_name=".test_server.log", **env):
        self.mongo_url = mongo_url
        self.db_name = db_name or f"governai_test_{secrets.token_hex(4)}"
        self.base = f"http://127.0.0.1:{free_port()}"
        self.log_path = BACKEND / "tests" / log_name
        self.env = {
            **os.environ, "ENVIRONMENT": "test", "MONGO_URL": mongo_url, "DB_NAME": self.db_name,
            "SECRET_KEY": secrets.token_urlsafe(48), "SEED_DEMO_USERS": "false", "SEED_DEMO_DATA": "false",
            "ADMIN_USERNAME": "admin", "ADMIN_PASSWORD": "", "CORS_ORIGINS": "http://localhost:3000",
            "LOGIN_RATE_LIMIT": "1000/minute", "REDIS_URL": "", "INGESTION_ENABLED": "false",
            "AUDIT_CHAIN_KEY": "", **env,
        }

    def start(self):
        # Same proxy flags as the production image: X-Forwarded-For is honoured.
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "server:app", "--host", "127.0.0.1", "--port", self.base.rsplit(":", 1)[1],
             "--proxy-headers", "--forwarded-allow-ips=*"],
            cwd=str(BACKEND), env=self.env, stdout=open(self.log_path, "w"), stderr=subprocess.STDOUT)
        deadline = time.time() + 60
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"Test backend exited early (code {self.proc.returncode}); see {self.log_path}")
            try:
                if httpx.get(f"{self.base}/api/health", timeout=2).status_code == 200:
                    return self
            except httpx.HTTPError:
                pass
            time.sleep(0.2)
        self.proc.terminate()
        raise RuntimeError("Test backend did not become healthy in 60s (is MongoDB running?)")

    @property
    def db(self):
        return pymongo.MongoClient(self.mongo_url)[self.db_name]

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        self.db.client.drop_database(self.db_name)

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.stop()
