# backend/tests/test_api.py
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import patch, MagicMock
from backend.state import StateStore, PrinterStatus

@pytest.mark.asyncio
async def test_health_endpoint():
    from backend.main import create_app
    store = StateStore()
    app = create_app(store, printer_configs=[], alert_bot=None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

@pytest.mark.asyncio
async def test_printers_endpoint_returns_state():
    from backend.main import create_app
    store = StateStore()
    store.add_printer("p1", "Test Printer")
    app = create_app(store, printer_configs=[], alert_bot=None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/printers")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["id"] == "p1"
    assert data[0]["status"] == "offline"

@pytest.mark.asyncio
async def test_send_command_unknown_printer():
    from backend.main import create_app
    store = StateStore()
    app = create_app(store, printer_configs=[], alert_bot=None)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/printers/unknown/command", json={"script": "G28"})
    assert resp.status_code == 404

@pytest.mark.asyncio
async def test_websocket_sends_snapshot_on_connect():
    from backend.main import create_app
    store = StateStore()
    store.add_printer("p1", "Printer 1")
    app = create_app(store, printer_configs=[], alert_bot=None)

    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        with client.websocket_connect("/ws") as ws:
            msg = ws.receive_json()
    assert msg["type"] == "snapshot"
    assert len(msg["printers"]) == 1
    assert msg["printers"][0]["id"] == "p1"
