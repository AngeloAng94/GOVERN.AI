"""Rate limits: every route has one, forged addresses do not help, companies do not affect each other."""
import subprocess
import sys

import httpx
import pytest

from tests.server import BACKEND
from tests.tenants import BASE, Company, open_database

NO_LIMIT = {"health", "api_health", "root", "meta"}  # public, constant cost, used by the platform health check


def test_every_route_is_limited():
    """The ingestion endpoint limits by API key inside its dependency (tested in test_ingestion.py)."""
    code = (
        "from server import app; from rate_limiter import limiter; from fastapi.routing import APIRoute, iter_route_contexts\n"
        "for c in iter_route_contexts(app.routes):\n"
        "    r = c.original_route\n"
        "    if isinstance(r, APIRoute) and f'{r.endpoint.__module__}.{r.endpoint.__name__}' not in limiter._route_limits: print(r.endpoint.__name__)\n")
    env = {"MONGO_URL": "mongodb://localhost:1", "SECRET_KEY": "x" * 40, "ENVIRONMENT": "test", "PATH": "/usr/bin:/bin"}
    out = subprocess.run([sys.executable, "-c", code], cwd=str(BACKEND), env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert set(out.stdout.split()) == NO_LIMIT | {"ingest_events"}


@pytest.mark.skipif(open_database() is None, reason="needs direct access to the test database")
@pytest.mark.parametrize("method,path,body,limit", [
    ("POST", "/settings/ai-mode", {"sovereign_mode": False}, 20),
    ("PUT", "/agents/x", {"name": "x", "description": "x"}, 60),
    ("PUT", "/compliance/x", {}, 60),
    ("POST", "/auth/register", {"username": "demo-viewer", "email": "x@example.com", "password": "a-long-enough-password"}, 10),
    ("GET", "/audit/export/csv", None, 10),
    ("POST", "/chat", {"message": "What is DORA?"}, 10),
])
def test_limit_holds_with_forged_addresses_and_is_per_user(method, path, body, limit):
    a = Company(open_database(), "limit-a").login()
    b = Company(a.db, "limit-b").login()

    def hit(c, i):
        return httpx.request(method, BASE + path, headers={**c.headers["admin"], "X-Forwarded-For": f"198.51.100.{i}"}, json=body).status_code
    codes = [hit(a, i) for i in range(limit + 1)]
    assert 429 not in codes[:limit] and codes[limit] == 429
    assert hit(b, 1) != 429
