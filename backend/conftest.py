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

_LLM_MARKERS = ("llm", "sovereign")
_server = None


def pytest_configure(config):
    global _server
    if os.environ.get("API_BASE_URL"):
        if not os.environ.get("TEST_PASSWORD"):
            raise RuntimeError("API_BASE_URL is set: also set TEST_PASSWORD (the server's DEMO_PASSWORD)")
        return

    from tests.server import Backend
    password = "test-" + secrets.token_urlsafe(12)
    _server = Backend(
        os.environ.get("TEST_MONGO_URL", "mongodb://localhost:27017"),
        SEED_DEMO_USERS="true", SEED_DEMO_DATA="true", DEMO_PASSWORD=password,
        ADMIN_USERNAME="platform-admin", ADMIN_PASSWORD=password,
        INGESTION_ENABLED="true", AUDIT_CHAIN_KEY=secrets.token_urlsafe(48), INGEST_RATE_LIMIT="60/minute",
    ).start()
    os.environ["API_BASE_URL"] = _server.base
    os.environ["TEST_PASSWORD"] = password
    # Lets the tenant tests write two companies straight into the database.
    os.environ["TEST_DB_URL"] = _server.mongo_url
    os.environ["TEST_DB_NAME"] = _server.db_name
    os.environ["TEST_SERVER_LOG"] = str(_server.log_path)


def pytest_unconfigure(config):
    if _server:
        _server.stop()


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
