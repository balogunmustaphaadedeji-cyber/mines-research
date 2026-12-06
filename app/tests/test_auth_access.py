"""Guest session + admin code authentication tests."""
import os
import sys
from pathlib import Path

# MUST set env before importing app modules
TEST_DIR = Path("/tmp/mines_pytest_data")
TEST_DIR.mkdir(parents=True, exist_ok=True)
os.environ["DATA_DIR"] = str(TEST_DIR)
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DIR}/test.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-pytest-only"
os.environ["ADMIN_CODE"] = "test-admin-code-12345"
os.environ["PAYMENTS_ENABLED"] = "false"
os.environ["DEBUG"] = "false"

# Clear any cached settings
if "app.core.config" in sys.modules:
    from app.core.config import get_settings
    get_settings.cache_clear()

import pytest
from httpx import AsyncClient, ASGITransport

# Import app after env is set — may need reload of database module
import importlib
import app.core.config
importlib.reload(app.core.config)
import app.core.database as dbmod
importlib.reload(dbmod)

from app.models import (  # noqa: F401
    User, Payment, Prediction, RoundReview, Round,
    AppSetting, PaymentMethod, AlgorithmVersion, AdminAuditLog,
)
from app.main import app


@pytest.fixture(scope="module", autouse=True)
def setup_db():
    import asyncio
    asyncio.get_event_loop().run_until_complete(dbmod.init_db())
    yield


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"
        assert data["admin_configured"] is True
        assert "price_per_round_naira" in data


@pytest.mark.asyncio
async def test_guest_session_creation():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/auth/guest")
        assert r.status_code == 200
        data = r.json()
        assert "access_token" in data
        assert data["user"]["is_guest"] is True
        assert data["user"]["free_predictions_remaining"] >= 1

        headers = {"Authorization": f"Bearer {data['access_token']}"}
        r2 = await client.get("/api/auth/me", headers=headers)
        assert r2.status_code == 200
        assert r2.json()["id"] == data["user"]["id"]


@pytest.mark.asyncio
async def test_admin_code_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/auth/admin", json={"code": "wrong"})
        assert r.status_code == 401

        r = await client.post("/api/auth/admin", json={"code": "test-admin-code-12345"})
        assert r.status_code == 200
        data = r.json()
        assert data["role"] == "admin"
        assert "access_token" in data

        headers = {"Authorization": f"Bearer {data['access_token']}"}
        r2 = await client.get("/api/admin/settings", headers=headers)
        assert r2.status_code == 200
        assert "settings" in r2.json()


@pytest.mark.asyncio
async def test_admin_requires_token():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/admin/settings")
        assert r.status_code in (401, 403)


@pytest.mark.asyncio
async def test_free_prediction():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/auth/guest")
        token = r.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        r2 = await client.post("/api/predict/run", headers=headers, json={
            "previous_mines": [1, 5, 12],
            "client_seed": "test-seed-abc",
        })
        assert r2.status_code == 200, r2.text
        data = r2.json()
        assert data["is_free"] is True
        assert len(data["predicted_positions"]) == 4
