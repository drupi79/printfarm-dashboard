import logging
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

class PrinterStatus(str, Enum):
    PRINTING = "printing"
    PAUSED = "paused"
    IDLE = "idle"
    ERROR = "error"
    OFFLINE = "offline"

MOONRAKER_TO_STATUS = {
    "printing": PrinterStatus.PRINTING,
    "paused": PrinterStatus.PAUSED,
    "standby": PrinterStatus.IDLE,
    "complete": PrinterStatus.IDLE,
    "cancelled": PrinterStatus.IDLE,
    "error": PrinterStatus.ERROR,
}

@dataclass
class PrinterState:
    id: str
    name: str
    status: PrinterStatus = PrinterStatus.OFFLINE
    filename: str | None = None
    progress: float = 0.0
    print_duration: float = 0.0
    nozzle_temp: float = 0.0
    nozzle_target: float = 0.0
    bed_temp: float = 0.0
    bed_target: float = 0.0
    fan_speed: float = 0.0
    eta: float | None = None

    def merge(self, data: dict) -> None:
        if ps := data.get("print_stats"):
            if raw := ps.get("state"):
                self.status = MOONRAKER_TO_STATUS.get(raw, PrinterStatus.IDLE)
            if fn := ps.get("filename"):
                self.filename = fn
            if dur := ps.get("print_duration"):
                self.print_duration = dur
        if h := data.get("heaters"):
            if ext := h.get("extruder"):
                self.nozzle_temp = ext.get("temperature", self.nozzle_temp)
                self.nozzle_target = ext.get("target", self.nozzle_target)
            if bed := h.get("heater_bed"):
                self.bed_temp = bed.get("temperature", self.bed_temp)
                self.bed_target = bed.get("target", self.bed_target)
        if vsd := data.get("virtual_sdcard"):
            self.progress = vsd.get("progress", self.progress)
            if self.progress > 0 and self.print_duration > 0:
                elapsed = self.print_duration
                total = elapsed / self.progress
                self.eta = max(0, total - elapsed)
        if fan := data.get("fan"):
            self.fan_speed = fan.get("speed", self.fan_speed)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "filename": self.filename,
            "progress": round(self.progress, 3),
            "print_duration": round(self.print_duration, 1),
            "nozzle_temp": round(self.nozzle_temp, 1),
            "nozzle_target": round(self.nozzle_target, 1),
            "bed_temp": round(self.bed_temp, 1),
            "bed_target": round(self.bed_target, 1),
            "fan_speed": round(self.fan_speed, 2),
            "eta": round(self.eta, 1) if self.eta is not None else None,
        }

class StateStore:
    def __init__(self):
        self._states: dict[str, PrinterState] = {}

    def add_printer(self, id: str, name: str) -> None:
        self._states[id] = PrinterState(id=id, name=name)

    def merge(self, printer_id: str, data: dict) -> PrinterState | None:
        if printer_id not in self._states:
            logger.warning("merge called for unknown printer_id: %s", printer_id)
            return None
        self._states[printer_id].merge(data)
        return self._states[printer_id]

    def mark_offline(self, printer_id: str) -> None:
        if printer_id not in self._states:
            logger.warning("mark_offline called for unknown printer_id: %s", printer_id)
            return
        self._states[printer_id].status = PrinterStatus.OFFLINE

    def get(self, printer_id: str) -> PrinterState | None:
        return self._states.get(printer_id)

    def get_all(self) -> list[PrinterState]:
        return list(self._states.values())
