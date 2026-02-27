# backend/moonraker.py
import asyncio
import json
import logging
from typing import Callable, Awaitable
import websockets
import websockets.exceptions
from backend.state import StateStore

logger = logging.getLogger(__name__)

SUBSCRIBE_OBJECTS = {
    "print_stats": None,
    "heaters": None,
    "virtual_sdcard": None,
    "display_status": None,
    "fan": None,
}

class MoonrakerClient:
    def __init__(
        self,
        printer_id: str,
        url: str,
        store: StateStore,
        on_change: Callable[[str], Awaitable[None]],
    ):
        self.printer_id = printer_id
        # Convert http:// to ws:// if needed
        url = url.replace("http://", "ws://").replace("https://", "wss://")
        # Avoid doubling /websocket if already present
        if not url.endswith("/websocket"):
            url = url + "/websocket"
        self.url = url
        self.store = store
        self.on_change = on_change
        self._running = False
        self._ws = None
        self._close_task: asyncio.Task | None = None

    async def run(self) -> None:
        """Run forever with exponential backoff reconnection."""
        self._running = True
        delay = 2
        while self._running:
            success = await self.connect_once()
            if self._running:
                if success:
                    # Successful connection — reset backoff
                    delay = 2
                else:
                    logger.info(f"{self.printer_id}: reconnecting in {delay}s")
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 60)

    async def connect_once(self) -> bool:
        """Attempt one connection. Returns True if the connection was established
        (even if it later dropped), False if the initial connection failed."""
        try:
            async with websockets.connect(self.url, open_timeout=5) as ws:
                self._ws = ws
                logger.info(f"{self.printer_id}: connected")
                await self._subscribe(ws)
                async for message in ws:
                    await self._handle_message(message)
                return True
        except (websockets.exceptions.WebSocketException, OSError, asyncio.TimeoutError) as e:
            logger.warning(f"{self.printer_id}: connection error: {e}")
            self.store.mark_offline(self.printer_id)
            await self.on_change(self.printer_id)
            return False
        except Exception:
            logger.exception(f"{self.printer_id}: unexpected error in connect_once")
            self.store.mark_offline(self.printer_id)
            await self.on_change(self.printer_id)
            return False
        finally:
            self._ws = None

    async def _subscribe(self, ws) -> None:
        payload = {
            "jsonrpc": "2.0",
            "method": "printer.subscribe_objects",
            "params": {"objects": SUBSCRIBE_OBJECTS},
            "id": 1,
        }
        await ws.send(json.dumps(payload))

    async def _handle_message(self, raw: str) -> None:
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            return

        method = msg.get("method", "")

        if method == "notify_status_update":
            params = msg.get("params", [{}])
            data = params[0] if params else {}
            self.store.merge(self.printer_id, data)
            await self.on_change(self.printer_id)

        elif method == "notify_klippy_disconnected":
            self.store.mark_offline(self.printer_id)
            await self.on_change(self.printer_id)

        elif msg.get("id") == 1:
            # Response to subscribe — contains initial full state
            result = msg.get("result", {})
            status = result.get("status", {})
            if status:
                self.store.merge(self.printer_id, status)
                await self.on_change(self.printer_id)

    def stop(self) -> None:
        self._running = False
        if self._ws is not None:
            self._close_task = asyncio.create_task(self._ws.close())
