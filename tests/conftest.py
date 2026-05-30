import logging
import sys
import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Add server dir to path so imports resolve
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))

logger = logging.getLogger(__name__)


# ── Override env before importing app ─────────────────────────────────────────
os.environ.setdefault("DEBUG", "true")
os.environ.setdefault("LOG_LEVEL", "DEBUG")
os.environ.setdefault("ADMIN_KEY", "test-admin-key")
os.environ.setdefault("DB_HOST", "127.0.0.1")
os.environ.setdefault("DB_PASS", "testpass")
os.environ.setdefault("CACHE_DB_PATH", ":memory:")
os.environ.setdefault("OLLAMA_HOST", "http://localhost:11434")


# ── In-memory MariaDB substitute via a mock pool ──────────────────────────────

class _FakeCursor:
    def __init__(self, rows=None):
        self._rows = rows or []
        self.rowcount = len(self._rows)

    async def execute(self, sql, params=()):
        logger.debug("[FakeCursor] execute sql=%r params=%r", sql[:60], params)

    async def fetchone(self):
        return self._rows[0] if self._rows else None

    async def fetchall(self):
        return self._rows

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass


class _FakeConn:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        pass

    def cursor(self):
        return _FakeCursor()


class _FakePool:
    """Minimal pool stub that makes routes not raise on DB calls."""
    def acquire(self):
        return _FakeConn()


@pytest.fixture()
def fake_pool():
    return _FakePool()


# ── App fixture ───────────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def app_client():
    from main import app
    from db import get_mariadb, get_cache
    import aiosqlite

    # Override MariaDB with fake pool
    app.dependency_overrides[get_mariadb] = lambda: _FakePool()

    # Override cache with in-memory SQLite
    async def _in_memory_cache():
        async with aiosqlite.connect(":memory:") as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS content_cache (
                    cache_key TEXT PRIMARY KEY,
                    locale TEXT NOT NULL,
                    content TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            await db.commit()
            yield db

    app.dependency_overrides[get_cache] = _in_memory_cache

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        logger.debug("Test client ready")
        yield client

    app.dependency_overrides.clear()
