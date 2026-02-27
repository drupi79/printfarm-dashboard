import { render, screen } from "@testing-library/react";
import { FarmHeader } from "./FarmHeader";
import { PrinterState } from "../types";

const makePrinter = (id: string, status: PrinterState["status"]): PrinterState => ({
  id, name: id, status, filename: null, progress: 0,
  print_duration: 0, nozzle_temp: 0, nozzle_target: 0,
  bed_temp: 0, bed_target: 0, fan_speed: 0, eta: null,
});

test("shows correct printing count", () => {
  const printers = [
    makePrinter("p1", "printing"),
    makePrinter("p2", "printing"),
    makePrinter("p3", "idle"),
  ];
  render(<FarmHeader printers={printers} onEmergencyStop={() => {}} />);
  expect(screen.getByText(/2 printing/)).toBeInTheDocument();
});

test("shows emergency stop button", () => {
  render(<FarmHeader printers={[]} onEmergencyStop={() => {}} />);
  expect(screen.getByRole("button", { name: /emergency stop/i })).toBeInTheDocument();
});
