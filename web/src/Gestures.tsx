import { Icon } from "./Icon";
import type { useTracking } from "./useTracking";
import type { useBridge } from "./useBridge";

type Gesture = ReturnType<typeof useTracking>["gesture"];
type Connection = ReturnType<typeof useBridge>["state"];

function Hand({ action }: { action: "move" | "click" | "drag" }) {
  const accent = "var(--signal)";
  return <svg className="hand" viewBox="0 0 64 64" fill="none" stroke="currentColor"
    strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    {action === "move" ? <>
      <path stroke={accent} d="M8 12h10M12 8l-4 4 4 4M32 12h10m-4-4 4 4-4 4"/>
      <path d="M25 54c0-7-6-10-12-18-3-4 1-8 5-5l6 5V14a4 4 0 0 1 8 0v16-4a4 4 0 0 1 8 0v6-4a4 4 0 0 1 8 0v6-3a4 4 0 0 1 8 0v7c0 7-5 12-5 16Z" transform="translate(-3 3) scale(.99)"/>
    </> : <>
      <g transform={action === "drag" ? "translate(0 6)" : "translate(0 1)"}>
        <path d="M31 54c-1-5-4-8-9-11L10 35c-4-3-1-8 4-7l11 4-4-8-9-3c-5-2-3-8 2-8l11 2 6 5c-1-4 3-6 6-4l5 4c0-4 4-5 7-2l4 4c1-3 5-2 7 2l2 5c2 7-8 15-8 25Z" transform="translate(0 4) scale(.93)"/>
        <path d="M29 22l5 4m5-4 4 4m6-2 2 2"/>
        {action === "click" && <path d="M3 23l3 1m-4 6 4-1m6-3h5" stroke={accent}/>}
      </g>
      {action === "drag" && <path d="M14 8h35M18 4l-4 4 4 4m27-8 4 4-4 4" stroke={accent}/>}
    </>}
  </svg>;
}

const gestures = [
  { action: "move", label: "Move cursor", hint: "Point and move your index finger." },
  { action: "click", label: "Click", hint: "Touch your thumb to your index finger." },
  { action: "drag", label: "Drag on Mac", hint: "Hold the pinch and move your hand." },
] as const;

export function Gestures({ gesture, connection, open, inert }: {
  gesture: Gesture; connection: Connection; open: () => void; inert: boolean;
}) {
  return <aside inert={inert} className="guide" aria-labelledby="guide-title">
    <h2 id="guide-title">Gesture guide</h2>
    <ul>
      {gestures.map(({ action, label, hint }) => (
        <li key={action} className={(gesture === "move" && action === "move") ||
          (gesture === "pinch" && action === "click") ? "active" : undefined}>
          <Hand action={action}/>
          <div><h3>{label}</h3><p>{hint}</p></div>
        </li>
      ))}
    </ul>
    <div className="companion">
      <Icon name="monitor" size={24}/>
      <div>
        <h3>Mac pointer</h3>
        <p role="status">{connection === "connected" ? "Connected" : connection === "connecting" ? "Connecting…" : "Not connected"}</p>
      </div>
      <button className="secondary" onClick={open} aria-haspopup="dialog">
        {connection === "offline" ? "Connect" : "Manage"} <Icon name="right" size={16}/>
      </button>
    </div>
  </aside>;
}
