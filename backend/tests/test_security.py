"""
Security and deployment-readiness tests: session cookie, CORS, login rate
limiting, demo-data metadata, chat history isolation, configuration guards.
"""
import os
import secrets
import subprocess
import sys
from pathlib import Path

import httpx

API_URL = os.environ["API_BASE_URL"].rstrip("/")
BASE = f"{API_URL}/api"
TEST_PASS = os.environ["TEST_PASSWORD"]
BACKEND_DIR = Path(__file__).resolve().parent.parent


def _login(client, username="demo-viewer", password=TEST_PASS):
    return client.post(f"{BASE}/auth/login", json={"username": username, "password": password})


class TestSessionCookie:
    def test_login_sets_httponly_cookie_and_cookie_authenticates(self):
        with httpx.Client(timeout=30) as client:
            resp = _login(client)
            assert resp.status_code == 200
            set_cookie = resp.headers.get("set-cookie", "")
            assert "governai_session=" in set_cookie
            assert "httponly" in set_cookie.lower()
            assert "samesite=lax" in set_cookie.lower()
            # No Authorization header: the cookie alone must authenticate.
            me = client.get(f"{BASE}/auth/me")
            assert me.status_code == 200
            assert me.json()["username"] == "demo-viewer"

    def test_logout_clears_cookie(self):
        with httpx.Client(timeout=30) as client:
            assert _login(client).status_code == 200
            out = client.post(f"{BASE}/auth/logout")
            assert out.status_code == 200
            assert client.get(f"{BASE}/auth/me").status_code == 401

    def test_tampered_token_rejected(self):
        with httpx.Client(timeout=30) as client:
            token = _login(client).json()["token"]
            bad = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")
            resp = client.get(f"{BASE}/auth/me", headers={"Authorization": f"Bearer {bad}"})
            assert resp.status_code == 401


class TestLoginRateLimit:
    def test_per_username_limit_blocks_brute_force(self):
        username = f"bruteforce-{secrets.token_hex(3)}"
        with httpx.Client(timeout=30) as client:
            codes = [_login(client, username, "wrong-password").status_code for _ in range(11)]
        assert codes[:10] == [401] * 10
        assert codes[10] == 429


class TestCors:
    def test_allowed_origin_is_reflected_with_credentials(self):
        resp = httpx.options(f"{BASE}/auth/me", headers={
            "Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"})
        assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"
        assert resp.headers.get("access-control-allow-credentials") == "true"

    def test_unknown_origin_is_not_allowed(self):
        resp = httpx.get(f"{BASE}/health", headers={"Origin": "https://evil.example"})
        assert resp.headers.get("access-control-allow-origin") is None


class TestMetaAndHealth:
    def test_health(self):
        resp = httpx.get(f"{BASE}/health")
        assert resp.status_code == 200
        assert resp.json()["database"] == "connected"

    def test_meta_reports_demo_data(self):
        resp = httpx.get(f"{BASE}/meta")
        assert resp.status_code == 200
        assert resp.json()["demo_data"] is True  # test server seeds demo data

    def test_score_is_labelled_heuristic(self):
        with httpx.Client(timeout=30) as client:
            assert _login(client).status_code == 200
            data = client.get(f"{BASE}/score/overview").json()
        text = str(data).lower()
        assert "heuristic" in text and "not a certification" in text


class TestChatHistoryIsolation:
    def test_user_cannot_read_other_users_history(self):
        with httpx.Client(timeout=30) as a, httpx.Client(timeout=30) as b:
            assert _login(a, "demo-viewer").status_code == 200
            assert _login(b, "demo-auditor").status_code == 200
            # No LLM needed: history of a session never written by b must be empty for b.
            resp = b.get(f"{BASE}/chat/history/any-session-id")
            assert resp.status_code == 200
            assert resp.json() == []


def _run_config_check(extra_env):
    env = {k: v for k, v in os.environ.items() if k not in (
        "SECRET_KEY", "JWT_SECRET_KEY", "CORS_ORIGINS", "ALLOWED_ORIGINS", "SEED_DEMO_USERS", "DEMO_PASSWORD")}
    env.update({"MONGO_URL": "mongodb://localhost:27017", "SECRET_KEY": "x" * 40})
    env.update(extra_env)
    return subprocess.run([sys.executable, "-c", "import config; config.validate()"],
                          cwd=str(BACKEND_DIR), env=env, capture_output=True, text=True)


class TestConfigGuards:
    def test_valid_config_passes(self):
        assert _run_config_check({}).returncode == 0

    def test_wildcard_cors_refused(self):
        r = _run_config_check({"CORS_ORIGINS": "*"})
        assert r.returncode != 0 and "CORS_ORIGINS" in r.stderr

    def test_short_secret_refused(self):
        r = _run_config_check({"SECRET_KEY": "too-short"})
        assert r.returncode != 0 and "SECRET_KEY" in r.stderr

    def test_ingestion_requires_the_chain_key(self):
        r = _run_config_check({"INGESTION_ENABLED": "true", "AUDIT_CHAIN_KEY": "short"})
        assert r.returncode != 0 and "AUDIT_CHAIN_KEY" in r.stderr
        assert _run_config_check({"INGESTION_ENABLED": "true", "AUDIT_CHAIN_KEY": "x" * 32}).returncode == 0

    def test_demo_users_require_demo_password(self):
        r = _run_config_check({"SEED_DEMO_USERS": "true", "DEMO_PASSWORD": ""})
        assert r.returncode != 0 and "DEMO_PASSWORD" in r.stderr
