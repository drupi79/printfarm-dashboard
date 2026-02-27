# printfarm-dashboard

Real-time web dashboard for a Klipper 3D printer farm. Aggregates all
printers via Moonraker WebSocket, displays a card grid, sends Telegram
alerts on print events.

## Requirements

- Docker + Docker Compose
- Each printer running Klipper + Moonraker (port 7125)
- Telegram bot token + chat ID (optional)

## Setup

```bash
git clone https://github.com/drupi79/printfarm-dashboard
cd printfarm-dashboard
cp printers.example.yaml printers.yaml
# Edit printers.yaml with your printer IPs and Telegram credentials
docker-compose up -d
```

Open `http://<host-ip>` in a browser.

## Remote Access (Tailscale)

Install Tailscale on the Pi, then access via `http://<tailscale-ip>`.

## Adding a Printer

Add a new entry to `printers.yaml` and run `docker-compose restart backend`.

## Development

```bash
# Backend
cd backend && pip install -r requirements.txt
python -m pytest tests/ -v
uvicorn backend.main:build_app_from_config --reload --factory

# Frontend
cd frontend && npm install && npm run dev
```
