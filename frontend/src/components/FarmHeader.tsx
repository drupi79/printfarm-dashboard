import { PrinterState } from "../types";

interface Props {
  printers: PrinterState[];
  onEmergencyStop: () => void;
}

export function FarmHeader({ printers, onEmergencyStop }: Props) {
  const counts = printers.reduce(
    (acc, p) => { acc[p.status] = (acc[p.status] ?? 0) + 1; return acc; },
    {} as Record<string, number>
  );

  return (
    <header className="flex items-center justify-between px-6 py-3 bg-gray-900 text-white border-b border-gray-700">
      <div className="flex items-center gap-6">
        <span className="font-bold text-lg">PrintFarm</span>
        <span className="text-sm text-gray-400">
          {printers.length} printers
          {counts.printing ? ` · ${counts.printing} printing` : ""}
          {counts.paused ? ` · ${counts.paused} paused` : ""}
          {counts.idle ? ` · ${counts.idle} idle` : ""}
          {counts.offline ? ` · ${counts.offline} offline` : ""}
        </span>
      </div>
      <button
        onClick={onEmergencyStop}
        className="bg-red-600 hover:bg-red-700 text-white text-sm font-semibold px-4 py-2 rounded"
        aria-label="Emergency Stop All"
      >
        ⛔ Emergency Stop All
      </button>
    </header>
  );
}
