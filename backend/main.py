# backend/main.py
import asyncio
import httpx
import logging
from contextlib import asynccontextmanager
from copy import deepcopy
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware

from backend.config import load_config, PrinterConfig
from backend.moonraker import MoonrakerClient
from backend.state import StateStore, PrinterState
from backend.telegram_bot import AlertBot

logger = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, message: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.active.remove(ws)


def create_app(
    store: StateStore,
    printer_configs: list[PrinterConfig],
    alert_bot: Optional[AlertBot],
) -> FastAPI:
    manager = ConnectionManager()
    prev_states: dict[str, PrinterState] = {}
    clients: list[MoonrakerClient] = []

    async def on_printer_change(printer_id: str):
        curr = store.get(printer_id)
        if curr is None:
            return
        prev = prev_states.get(printer_id)
        if prev and alert_bot:
            await alert_bot.on_state_change(prev, curr)
        prev_states[printer_id] = deepcopy(curr)
        await manager.broadcast({"type": "update", "printer": curr.to_dict()})

    # Build clients here with the real callback
    for pc in printer_configs:
        client = MoonrakerClient(pc.id, pc.moonraker_url, store, on_change=on_printer_change)
        clients.append(client)

    app = FastAPI(title="Printfarm Dashboard")
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

    @app.get("/api/health")
    async def health():
        return {"status": "ok"}

    @app.get("/api/printers")
    async def get_printers():
        return [p.to_dict() for p in store.get_all()]

    @app.post("/api/printers/{printer_id}/command")
    async def send_command(printer_id: str, body: dict = Body(...)):
        client_map = {c.printer_id: c for c in clients}
        if printer_id not in client_map:
            raise HTTPException(status_code=404, detail="Printer not found")
        moonraker_url = client_map[printer_id].url.replace("ws://", "http://").replace("/websocket", "")
        script = body.get("script", "")
        async with httpx.AsyncClient() as http:
            resp = await http.post(f"{moonraker_url}/printer/gcode/script", json={"script": script})
        return {"ok": resp.status_code == 200}

    @app.websocket("/ws")
    async def websocket_endpoint(ws: WebSocket):
        await manager.connect(ws)
        try:
            await ws.send_json({"type": "snapshot", "printers": [p.to_dict() for p in store.get_all()]})
            while True:
                await ws.receive_text()  # keep-alive / ping handling
        except WebSocketDisconnect:
            pass
        finally:
            manager.disconnect(ws)

    return app


def build_app_from_config(config_path: Path = Path("printers.yaml")) -> FastAPI:
    config = load_config(config_path)
    store = StateStore()
    alert_bot = None

    if config.telegram:
        qh = config.telegram.quiet_hours
        alert_bot = AlertBot(
            bot_token=config.telegram.bot_token,
            chat_id=config.telegram.chat_id,
            quiet_start=qh.start if qh else None,
            quiet_end=qh.end if qh else None,
        )

    for printer in config.printers:
        store.add_printer(printer.id, printer.name)

    app = create_app(store, config.printers, alert_bot)
    return app


if __name__ == "__main__":
    import uvicorn
    app = build_app_from_config()
    uvicorn.run(app, host="0.0.0.0", port=8000)
