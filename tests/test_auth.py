import logging
import pytest

logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_health_endpoint(app_client):
    logger.debug("test_health_endpoint")
    resp = await app_client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "version" in data
    logger.debug("Health response: %s", data)


@pytest.mark.asyncio
async def test_admin_requires_key(app_client):
    logger.debug("test_admin_requires_key")
    resp = await app_client.post(
        "/admin/users/create",
        json={"user_id": "testuser", "display_name": "Test User"},
        # No X-Admin-Key header
    )
    assert resp.status_code in (403, 422)
    logger.debug("Response status=%d body=%s", resp.status_code, resp.text)


@pytest.mark.asyncio
async def test_admin_wrong_key(app_client):
    logger.debug("test_admin_wrong_key")
    resp = await app_client.post(
        "/admin/users/create",
        json={"user_id": "testuser", "display_name": "Test User"},
        headers={"X-Admin-Key": "wrong-key"},
    )
    assert resp.status_code == 403
    logger.debug("Response: %s", resp.json())


@pytest.mark.asyncio
async def test_login_db_unavailable(app_client):
    """When MariaDB is unavailable, login returns 503."""
    logger.debug("test_login_db_unavailable")
    from main import app
    from db import get_mariadb

    app.dependency_overrides[get_mariadb] = lambda: None

    resp = await app_client.post(
        "/auth/login",
        json={"user_id": "anyone", "access_code": "XXXX-XXXX"},
    )
    assert resp.status_code == 503
    logger.debug("503 response confirmed: %s", resp.json())

    # Restore
    from conftest import _FakePool
    app.dependency_overrides[get_mariadb] = _FakePool


@pytest.mark.asyncio
async def test_protected_route_requires_token(app_client):
    logger.debug("test_protected_route_requires_token")
    resp = await app_client.post(
        "/dungeon/generate",
        json={"seed": 12345, "floor": 1},
        # No Authorization header
    )
    assert resp.status_code == 403
    logger.debug("Unauth response: %s", resp.status_code)


@pytest.mark.asyncio
async def test_protected_route_invalid_token(app_client):
    logger.debug("test_protected_route_invalid_token")
    resp = await app_client.post(
        "/dungeon/generate",
        json={"seed": 12345, "floor": 1},
        headers={"Authorization": "Bearer invalid-token-here"},
    )
    # 503 when MariaDB fake returns no row, or 401 — either is correct rejection
    assert resp.status_code in (401, 503)
    logger.debug("Rejected with status=%d", resp.status_code)


@pytest.mark.asyncio
async def test_access_code_generation():
    """Unit test: access codes have correct format."""
    logger.debug("test_access_code_generation")
    import sys, os
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
    from auth import generate_access_code, hash_code, verify_code

    for _ in range(20):
        code = generate_access_code()
        logger.debug("Generated code: %s", code)
        assert len(code) == 9          # XXXX-XXXX
        assert code[4] == "-"
        assert code[:4].isalnum()
        assert code[5:].isalnum()

        hashed = hash_code(code)
        assert verify_code(code, hashed)
        assert not verify_code("AAAA-AAAA", hashed)
