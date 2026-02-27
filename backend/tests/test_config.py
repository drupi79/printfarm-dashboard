import pytest
from pathlib import Path
from backend.config import load_config, Config, PrinterConfig

SAMPLE_YAML = """
printers:
  - id: test_printer
    name: "Test Printer"
    moonraker_url: "http://localhost:7125"
    camera_url: "http://localhost:8080/?action=stream"
telegram:
  bot_token: "abc123"
  chat_id: "456"
  quiet_hours:
    start: "23:00"
    end: "07:00"
"""

def test_load_config_parses_printers(tmp_path):
    cfg_file = tmp_path / "printers.yaml"
    cfg_file.write_text(SAMPLE_YAML)
    config = load_config(cfg_file)
    assert len(config.printers) == 1
    assert config.printers[0].id == "test_printer"
    assert config.printers[0].moonraker_url == "http://localhost:7125"

def test_load_config_parses_telegram(tmp_path):
    cfg_file = tmp_path / "printers.yaml"
    cfg_file.write_text(SAMPLE_YAML)
    config = load_config(cfg_file)
    assert config.telegram.bot_token == "abc123"
    assert config.telegram.quiet_hours.start == "23:00"

def test_load_config_missing_file_raises():
    with pytest.raises(FileNotFoundError):
        load_config(Path("/nonexistent/printers.yaml"))

def test_printer_config_camera_url_optional(tmp_path):
    yaml = """
printers:
  - id: p1
    name: "P1"
    moonraker_url: "http://localhost:7125"
telegram:
  bot_token: "x"
  chat_id: "y"
"""
    cfg_file = tmp_path / "printers.yaml"
    cfg_file.write_text(yaml)
    config = load_config(cfg_file)
    assert config.printers[0].camera_url is None
