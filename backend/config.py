from pathlib import Path
from pydantic import BaseModel
import yaml

class PrinterConfig(BaseModel):
    id: str
    name: str
    moonraker_url: str
    camera_url: str | None = None

class QuietHours(BaseModel):
    start: str
    end: str

class TelegramConfig(BaseModel):
    bot_token: str
    chat_id: str
    quiet_hours: QuietHours | None = None

class Config(BaseModel):
    printers: list[PrinterConfig]
    telegram: TelegramConfig | None = None

def load_config(path: Path) -> Config:
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}")
    with open(path) as f:
        data = yaml.safe_load(f)
    return Config(**data)
