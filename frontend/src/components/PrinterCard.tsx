import { PrinterState } from "../types";

const STATUS_DOT: Record<PrinterState["status"], string> = {
  printing: "🟢", paused: "🟡", idle: "⚪", error: "🔴", offline: "⛔",
};

function formatEta(seconds: number | null): string {
  if (!seconds) return "";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return h > 0 ? `${h}h ${m}m` : `${m}m`;
}

interface Props {
  printer: PrinterState;
  cameraUrl?: string;
  onCommand: (printerId: string, script: string) => void;
  onExpand: (printerId: string) => void;
}

export function PrinterCard({ printer, cameraUrl, onCommand, onExpand }: Props) {
  const isActive = printer.status === "printing" || printer.status === "paused";

  return (
    <div className="bg-gray-800 rounded-lg overflow-hidden border border-gray-700 flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2 bg-gray-750">
        <span className="font-semibold text-white">
          <span>{STATUS_DOT[printer.status]}</span>{" "}
          <span>{printer.name}</span>
        </span>
        {printer.eta && (
          <span className="text-sm text-gray-400">{formatEta(printer.eta)}</span>
        )}
      </div>

      {/* Webcam */}
      {cameraUrl ? (
        <img src={cameraUrl} alt="webcam" className="w-full aspect-video object-cover bg-gray-900" />
      ) : (
        <div className="w-full aspect-video bg-gray-900 flex items-center justify-center text-gray-600 text-sm">
          No camera
        </div>
      )}

      {/* Progress */}
      <div className="px-4 py-2">
        {printer.filename && (
          <div className="flex justify-between text-sm text-gray-300 mb-1">
            <span className="truncate">{printer.filename}</span>
            <span className="ml-2 shrink-0">{Math.round(printer.progress * 100)}%</span>
          </div>
        )}
        <div className="h-2 bg-gray-700 rounded-full">
          <div
            className="h-2 bg-blue-500 rounded-full transition-all"
            style={{ width: `${printer.progress * 100}%` }}
          />
        </div>
      </div>

      {/* Temps */}
      <div className="px-4 py-2 flex gap-4 text-sm text-gray-300 border-t border-gray-700">
        <span>🌡 {printer.nozzle_temp.toFixed(0)}° / {printer.nozzle_target.toFixed(0)}°</span>
        <span>🛏 {printer.bed_temp.toFixed(0)}° / {printer.bed_target.toFixed(0)}°</span>
      </div>

      {/* Actions */}
      <div className="px-4 py-2 flex gap-2 border-t border-gray-700">
        {printer.status === "printing" && (
          <button onClick={() => onCommand(printer.id, "PAUSE")}
            className="text-xs bg-yellow-600 hover:bg-yellow-700 text-white px-3 py-1 rounded">
            Pause
          </button>
        )}
        {printer.status === "paused" && (
          <button onClick={() => onCommand(printer.id, "RESUME")}
            className="text-xs bg-green-600 hover:bg-green-700 text-white px-3 py-1 rounded">
            Resume
          </button>
        )}
        {isActive && (
          <button onClick={() => onCommand(printer.id, "CANCEL_PRINT")}
            className="text-xs bg-red-700 hover:bg-red-800 text-white px-3 py-1 rounded">
            Cancel
          </button>
        )}
        <button onClick={() => onExpand(printer.id)}
          className="text-xs bg-gray-600 hover:bg-gray-500 text-white px-3 py-1 rounded ml-auto">
          Details
        </button>
      </div>
    </div>
  );
}
