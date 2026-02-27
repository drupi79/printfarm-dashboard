# backend/tests/test_moonraker.py
import asyncio
import json
import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from backend.moonraker import MoonrakerClient
from backend.state import StateStore, PrinterStatus

@pytest.mark.asyncio
async def test_client_marks_offline_on_connect_failure():
    store = StateStore()
    store.add_printer("p1", "Test")
    client = MoonrakerClient("p1", "ws://localhost:9999", store, on_change=AsyncMock())
    # Port 9999 should refuse connection
    await client.connect_once()
    assert store.get("p1").status == PrinterStatus.OFFLINE

@pytest.mark.asyncio
async def test_client_parses_status_update():
    store = StateStore()
    store.add_printer("p1", "Test")
    on_change = AsyncMock()
    client = MoonrakerClient("p1", "ws://irrelevant", store, on_change=on_change)

    notify = {
        "jsonrpc": "2.0",
        "method": "notify_status_update",
        "params": [
            {"print_stats": {"state": "printing", "filename": "test.gcode", "print_duration": 60.0}},
            {}
        ]
    }
    await client._handle_message(json.dumps(notify))
    assert store.get("p1").status == PrinterStatus.PRINTING
    on_change.assert_called_once_with("p1")
