# backend/tests/test_telegram_bot.py
import pytest
from unittest.mock import AsyncMock, patch
from datetime import time
from backend.telegram_bot import AlertBot, is_quiet_hours
from backend.state import PrinterState, PrinterStatus

def test_quiet_hours_within_range():
    assert is_quiet_hours("23:00", "07:00", current=time(23, 30)) is True
    assert is_quiet_hours("23:00", "07:00", current=time(3, 0)) is True

def test_quiet_hours_outside_range():
    assert is_quiet_hours("23:00", "07:00", current=time(12, 0)) is False
    assert is_quiet_hours("23:00", "07:00", current=time(22, 59)) is False

@pytest.mark.asyncio
async def test_alert_sent_on_print_complete():
    bot = AlertBot(bot_token="fake", chat_id="123")
    bot._send = AsyncMock()

    prev = PrinterState(id="p1", name="Neptune 3 Max", status=PrinterStatus.PRINTING, filename="benchy.gcode")
    curr = PrinterState(id="p1", name="Neptune 3 Max", status=PrinterStatus.IDLE, filename="benchy.gcode")
    await bot.on_state_change(prev, curr)

    bot._send.assert_called_once()
    msg = bot._send.call_args[0][0]
    assert "Neptune 3 Max" in msg
    assert "benchy.gcode" in msg

@pytest.mark.asyncio
async def test_alert_sent_on_printer_offline():
    bot = AlertBot(bot_token="fake", chat_id="123")
    bot._send = AsyncMock()

    prev = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.IDLE)
    curr = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.OFFLINE)
    await bot.on_state_change(prev, curr)

    bot._send.assert_called_once()
    assert "Ender 7" in bot._send.call_args[0][0]

@pytest.mark.asyncio
async def test_no_alert_when_no_transition():
    bot = AlertBot(bot_token="fake", chat_id="123")
    bot._send = AsyncMock()

    state = PrinterState(id="p1", name="P1", status=PrinterStatus.PRINTING)
    await bot.on_state_change(state, state)
    bot._send.assert_not_called()

@pytest.mark.asyncio
async def test_alert_sent_on_print_error():
    bot = AlertBot(bot_token="fake", chat_id="123")
    bot._send = AsyncMock()

    prev = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.PRINTING, filename="vase.gcode")
    curr = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.ERROR, filename="vase.gcode")
    await bot.on_state_change(prev, curr)

    bot._send.assert_called_once()
    assert "Ender 7" in bot._send.call_args[0][0]

@pytest.mark.asyncio
async def test_alert_sent_on_printer_reconnected():
    bot = AlertBot(bot_token="fake", chat_id="123")
    bot._send = AsyncMock()

    prev = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.OFFLINE)
    curr = PrinterState(id="p1", name="Ender 7", status=PrinterStatus.IDLE)
    await bot.on_state_change(prev, curr)

    bot._send.assert_called_once()
    assert "Ender 7" in bot._send.call_args[0][0]

@pytest.mark.asyncio
async def test_quiet_hours_suppresses_print_complete():
    bot = AlertBot(bot_token="fake", chat_id="123", quiet_start="23:00", quiet_end="07:00")
    bot._send = AsyncMock()

    with patch("backend.telegram_bot.is_quiet_hours", return_value=True):
        prev = PrinterState(id="p1", name="P1", status=PrinterStatus.PRINTING, filename="x.gcode")
        curr = PrinterState(id="p1", name="P1", status=PrinterStatus.IDLE, filename="x.gcode")
        await bot.on_state_change(prev, curr)

    bot._send.assert_not_called()

@pytest.mark.asyncio
async def test_quiet_hours_does_not_suppress_error():
    bot = AlertBot(bot_token="fake", chat_id="123", quiet_start="23:00", quiet_end="07:00")
    bot._send = AsyncMock()

    with patch("backend.telegram_bot.is_quiet_hours", return_value=True):
        prev = PrinterState(id="p1", name="P1", status=PrinterStatus.PRINTING, filename="x.gcode")
        curr = PrinterState(id="p1", name="P1", status=PrinterStatus.ERROR, filename="x.gcode")
        await bot.on_state_change(prev, curr)

    bot._send.assert_called_once()
