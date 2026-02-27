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
    on_change = AsyncMock()
    client = MoonrakerClient("p1", "ws://localhost:9999", store, on_change=on_change)
    with patch("backend.moonraker.websockets.connect", side_effect=ConnectionRefusedError("refused")):
        await client.connect_once()
    assert store.get("p1").status == PrinterStatus.OFFLINE
    on_change.assert_called_once_with("p1")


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


@pytest.mark.asyncio
async def test_notify_klippy_disconnected_marks_offline():
    store = StateStore()
    store.add_printer("p1", "Test")
    on_change = AsyncMock()
    client = MoonrakerClient("p1", "ws://irrelevant", store, on_change=on_change)

    msg = {
        "jsonrpc": "2.0",
        "method": "notify_klippy_disconnected",
    }
    await client._handle_message(json.dumps(msg))
    assert store.get("p1").status == PrinterStatus.OFFLINE
    on_change.assert_called_once_with("p1")


@pytest.mark.asyncio
async def test_handle_message_malformed_json():
    store = StateStore()
    store.add_printer("p1", "Test")
    on_change = AsyncMock()
    client = MoonrakerClient("p1", "ws://irrelevant", store, on_change=on_change)

    # Should not raise; malformed JSON is silently ignored
    await client._handle_message("this is not json {{{")
    on_change.assert_not_called()


@pytest.mark.asyncio
async def test_subscribe_response_syncs_initial_state():
    store = StateStore()
    store.add_printer("p1", "Test")
    on_change = AsyncMock()
    client = MoonrakerClient("p1", "ws://irrelevant", store, on_change=on_change)

    response = {
        "jsonrpc": "2.0",
        "id": 1,
        "result": {
            "status": {
                "print_stats": {
                    "state": "standby",
                    "filename": "",
                    "print_duration": 0.0,
                }
            }
        }
    }
    await client._handle_message(json.dumps(response))
    on_change.assert_called_once_with("p1")
