import { useState } from "react";
import { useFarmSocket } from "./hooks/useFarmSocket";
import { FarmHeader } from "./components/FarmHeader";
import { PrinterCard } from "./components/PrinterCard";

const CAMERA_URLS: Record<string, string> = {
  // Populated from env or hardcoded per deployment
  // e.g. twin1: "http://192.168.1.100:8080/?action=stream"
};

async function sendCommand(printerId: string, script: string) {
  await fetch(`/api/printers/${printerId}/command`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ script }),
  });
}

async function emergencyStopAll(printerIds: string[]) {
  if (!confirm("Emergency stop ALL printers?")) return;
  await Promise.all(printerIds.map((id) => sendCommand(id, "FIRMWARE_RESTART")));
}

export default function App() {
  const { printers, connected } = useFarmSocket();
  const [_expanded, setExpanded] = useState<string | null>(null);

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      <FarmHeader
        printers={printers}
        onEmergencyStop={() => emergencyStopAll(printers.map((p) => p.id))}
      />
      {!connected && (
        <div className="text-center py-2 bg-yellow-800 text-yellow-200 text-sm">
          Connecting to farm…
        </div>
      )}
      <main className="p-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {printers.map((printer) => (
          <PrinterCard
            key={printer.id}
            printer={printer}
            cameraUrl={CAMERA_URLS[printer.id]}
            onCommand={sendCommand}
            onExpand={setExpanded}
          />
        ))}
      </main>
    </div>
  );
}
