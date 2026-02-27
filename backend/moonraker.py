# backend/moonraker.py
import asyncio
import json
import logging
from typing import Callable, Awaitable
import websockets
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
        self.url = url.replace("http://", "ws://").replace("https://", "wss://") + "/websocket"
        self.store = store
        self.on_change = on_change
        self._running = False

    async def run(self) -> None:
        """Run forever with exponential backoff reconnection."""
        self._running = True
        delay = 2
        while self._running:
            await self.connect_once()
            if self._running:
                logger.info(f"{self.printer_id}: reconnecting in {delay}s")
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)

    async def connect_once(self) -> None:
        try:
            async with websockets.connect(self.url, open_timeout=5) as ws:
                logger.info(f"{self.printer_id}: connected")
                await self._subscribe(ws)
                async for message in ws:
                    await self._handle_message(message)
        except Exception as e:
            logger.warning(f"{self.printer_id}: connection error: {e}")
            self.store.mark_offline(self.printer_id)
            await self.on_change(self.printer_id)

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
