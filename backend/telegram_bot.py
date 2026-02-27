# backend/telegram_bot.py
import logging
from datetime import datetime, time
from telegram import Bot
from backend.state import PrinterState, PrinterStatus

logger = logging.getLogger(__name__)


def is_quiet_hours(start: str, end: str, current: time | None = None) -> bool:
    if current is None:
        current = datetime.now().time()
    start_t = time(*map(int, start.split(":")))
    end_t = time(*map(int, end.split(":")))
    if start_t > end_t:  # spans midnight
        return current >= start_t or current < end_t
    return start_t <= current < end_t


class AlertBot:
    def __init__(self, bot_token: str, chat_id: str, quiet_start: str | None = None, quiet_end: str | None = None):
        self.chat_id = chat_id
        self.quiet_start = quiet_start
        self.quiet_end = quiet_end
        self._bot = Bot(token=bot_token) if bot_token != "fake" else None

    async def _send(self, message: str) -> None:
        if self._bot:
            try:
                await self._bot.send_message(chat_id=self.chat_id, text=message)
            except Exception as e:
                logger.error("Telegram send failed: %s", e)
        else:
            logger.info("[TELEGRAM] %s", message)

    def _in_quiet_hours(self) -> bool:
        if not self.quiet_start or not self.quiet_end:
            return False
        return is_quiet_hours(self.quiet_start, self.quiet_end)

    async def on_state_change(self, prev: PrinterState, curr: PrinterState) -> None:
        msg = None
        suppress = False

        # Print complete: was printing/paused, now idle
        if prev.status in (PrinterStatus.PRINTING, PrinterStatus.PAUSED) and curr.status == PrinterStatus.IDLE:
            mins = int(prev.print_duration / 60)
            filename = curr.filename or prev.filename
            msg = f"✅ {curr.name} — `{filename}` done ({mins}m)"
            suppress = True  # suppress in quiet hours

        # Print failed
        elif prev.status == PrinterStatus.PRINTING and curr.status == PrinterStatus.ERROR:
            msg = f"❌ {curr.name} — print error: `{prev.filename}`"

        # Went offline
        elif prev.status != PrinterStatus.OFFLINE and curr.status == PrinterStatus.OFFLINE:
            msg = f"⛔ {curr.name} — lost connection"

        # Came back online
        elif prev.status == PrinterStatus.OFFLINE and curr.status != PrinterStatus.OFFLINE:
            msg = f"🟢 {curr.name} — reconnected"
            suppress = True

        if msg and not (suppress and self._in_quiet_hours()):
            await self._send(msg)
