export type PrinterStatus = "printing" | "paused" | "idle" | "error" | "offline";

export interface PrinterState {
  id: string;
  name: string;
  status: PrinterStatus;
  filename: string | null;
  progress: number;
  print_duration: number;
  nozzle_temp: number;
  nozzle_target: number;
  bed_temp: number;
  bed_target: number;
  fan_speed: number;
  eta: number | null;
}
