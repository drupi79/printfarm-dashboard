import pytest
from backend.state import PrinterState, StateStore, PrinterStatus

def test_initial_state_is_offline():
    state = PrinterState(id="p1", name="Test")
    assert state.status == PrinterStatus.OFFLINE

def test_merge_print_stats_updates_status():
    state = PrinterState(id="p1", name="Test")
    state.merge({"print_stats": {"state": "printing", "filename": "benchy.gcode", "print_duration": 300.0}})
    assert state.status == PrinterStatus.PRINTING
    assert state.filename == "benchy.gcode"

def test_merge_heaters_updates_temps():
    state = PrinterState(id="p1", name="Test")
    state.merge({"heaters": {"extruder": {"temperature": 235.1, "target": 235.0}, "heater_bed": {"temperature": 65.2, "target": 65.0}}})
    assert state.nozzle_temp == pytest.approx(235.1, abs=0.1)
    assert state.bed_temp == pytest.approx(65.2, abs=0.1)

def test_merge_virtual_sdcard_updates_progress():
    state = PrinterState(id="p1", name="Test")
    state.merge({"virtual_sdcard": {"progress": 0.67}})
    assert state.progress == pytest.approx(0.67, abs=0.01)

def test_state_store_get_all():
    store = StateStore()
    store.add_printer("p1", "Printer 1")
    store.add_printer("p2", "Printer 2")
    all_states = store.get_all()
    assert len(all_states) == 2

def test_state_store_mark_offline():
    store = StateStore()
    store.add_printer("p1", "Printer 1")
    store.merge("p1", {"print_stats": {"state": "printing", "filename": "x.gcode", "print_duration": 0}})
    store.mark_offline("p1")
    assert store.get("p1").status == PrinterStatus.OFFLINE
