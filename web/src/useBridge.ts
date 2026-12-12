import { useCallback, useEffect, useRef, useState } from "react";
import type { Position } from "./useTracking";

type Connection = "offline" | "connecting" | "connected";
const unreachable = "Check that the companion is running with this site’s HTTPS origin and allow local network access in Chrome.";

export function useBridge() {
  const socket = useRef<WebSocket | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const ready = useRef(false);
  const last = useRef<Position | null>(null);
  const [state, setState] = useState<Connection>("offline");
  const [message, setMessage] = useState("");

  // Release at the last known pointer position. Never drive the system pointer
  // toward the center while waiting for the first hand.
  const send = useCallback((position: Position | null) => {
    const ws = socket.current;
    if (!ready.current || ws?.readyState !== WebSocket.OPEN) return;
    const point = position ?? last.current;
    if (!point || (!position && !point.pinched)) return;
    const down = !!position?.pinched;
    if (ws.bufferedAmount >= 8192 && down === last.current?.pinched) return;
    ws.send(JSON.stringify({ x: point.x, y: point.y, left_down: down }));
    last.current = { ...point, pinched: down };
  }, []);

  const close = useCallback(() => {
    clearTimeout(timer.current);
    send(null);
    ready.current = false;
    last.current = null;
    socket.current?.close();
    socket.current = null;
  }, [send]);

  const disconnect = useCallback((reason = "") => {
    close();
    setState("offline");
    setMessage(reason);
  }, [close]);

  useEffect(() => {
    const leave = () => disconnect();
    window.addEventListener("pagehide", leave);
    return () => {
      window.removeEventListener("pagehide", leave);
      close();
    };
  }, [close, disconnect]);

  function connect(token: string) {
    if (socket.current) return;
    if (!token.trim()) {
      setMessage("Enter the session token from Terminal.");
      return;
    }
    setState("connecting");
    setMessage("");
    try {
      const ws = new WebSocket("ws://127.0.0.1:8765");
      socket.current = ws;
      timer.current = window.setTimeout(() => disconnect(unreachable), 15000);
      ws.onopen = () => {
        if (socket.current === ws) ws.send(JSON.stringify({ type: "auth", token: token.trim() }));
        ws.onopen = null;
      };
      ws.onmessage = event => {
        if (socket.current !== ws) return;
        try {
          const reply = JSON.parse(event.data);
          if (reply.type === "ready") {
            clearTimeout(timer.current);
            ready.current = true;
            setState("connected");
          } else {
            disconnect(reply.type === "error" && typeof reply.message === "string"
              ? reply.message : "The companion didn’t recognize this request.");
          }
        } catch {
          disconnect("The companion sent an unreadable response.");
        }
      };
      ws.onclose = ws.onerror = () => {
        if (socket.current === ws) disconnect(ready.current ? "Connection lost. Restart the companion and reconnect." : unreachable);
      };
    } catch {
      disconnect(unreachable);
    }
  }

  return { state, message, connect, disconnect, send };
}
