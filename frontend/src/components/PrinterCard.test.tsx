import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PrinterCard } from "./PrinterCard";
import { PrinterState } from "../types";

const printingPrinter: PrinterState = {
  id: "p1", name: "Neptune 3 Max", status: "printing",
  filename: "benchy.gcode", progress: 0.67, print_duration: 3600,
  nozzle_temp: 235, nozzle_target: 235, bed_temp: 65, bed_target: 65,
  fan_speed: 1.0, eta: 1800,
};

test("shows printer name and filename", () => {
  render(<PrinterCard printer={printingPrinter} onCommand={() => {}} onExpand={() => {}} />);
  expect(screen.getByText("Neptune 3 Max")).toBeInTheDocument();
  expect(screen.getByText("benchy.gcode")).toBeInTheDocument();
});

test("shows progress percentage", () => {
  render(<PrinterCard printer={printingPrinter} onCommand={() => {}} onExpand={() => {}} />);
  expect(screen.getByText("67%")).toBeInTheDocument();
});

test("shows temperatures", () => {
  render(<PrinterCard printer={printingPrinter} onCommand={() => {}} onExpand={() => {}} />);
  expect(screen.getByText(/235/)).toBeInTheDocument();
  expect(screen.getByText(/65/)).toBeInTheDocument();
});

test("calls onCommand with pause script", async () => {
  const onCommand = vi.fn();
  render(<PrinterCard printer={printingPrinter} onCommand={onCommand} onExpand={() => {}} />);
  await userEvent.click(screen.getByRole("button", { name: /pause/i }));
  expect(onCommand).toHaveBeenCalledWith("p1", "PAUSE");
});
