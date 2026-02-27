import { useEffect, useRef, useState } from "react";
import { PrinterState } from "../types";

const WS_URL = import.meta.env.VITE_WS_URL ?? "ws://localhost:8000/ws";

export function useFarmSocket() {
  const [printers, setPrinters] = useState<Record<string, PrinterState>>({});
  const [connected, setConnected] = useState(false);
  const ws = useRef<WebSocket | null>(null);

  useEffect(() => {
    function connect() {
      ws.current = new WebSocket(WS_URL);

      ws.current.onopen = () => setConnected(true);
      ws.current.onclose = () => {
        setConnected(false);
        setTimeout(connect, 3000);
      };
      ws.current.onmessage = (e) => {
        const msg = JSON.parse(e.data);
        if (msg.type === "snapshot") {
          const map: Record<string, PrinterState> = {};
          msg.printers.forEach((p: PrinterState) => { map[p.id] = p; });
          setPrinters(map);
        } else if (msg.type === "update") {
          setPrinters((prev) => ({ ...prev, [msg.printer.id]: msg.printer }));
        }
      };
    }
    connect();
    return () => ws.current?.close();
  }, []);

  return { printers: Object.values(printers), connected };
}
