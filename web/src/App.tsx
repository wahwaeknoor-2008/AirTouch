import { useEffect, useRef, useState } from "react";
import { BridgeDialog, Help, repository } from "./Dialogs";
import { Gestures } from "./Gestures";
import { Icon } from "./Icon";
import { useBridge } from "./useBridge";
import { useCursor } from "./useCursor";
import { useTracking } from "./useTracking";

function Header({ help, inert }: { help: () => void; inert: boolean }) {
  const [dark, setDark] = useState(() => {
    try { return localStorage.getItem("airtouch-theme") === "dark"; }
    catch { return false; }
  });
  useEffect(() => {
    const theme = dark ? "dark" : "light";
    document.documentElement.dataset.theme = theme;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", dark ? "#181918" : "#fafaf8");
    try { localStorage.setItem("airtouch-theme", theme); }
    catch { /* Keep the theme in memory when storage is unavailable. */ }
  }, [dark]);

  return <header inert={inert}>
    <div className="wrap bar">
      <div className="wordmark"><img src="/mark.svg" width="36" height="32" alt=""/>AirTouch</div>
      <nav aria-label="Resources">
        <button onClick={help} aria-haspopup="dialog"><Icon name="book" size={18}/>How to use</button>
        <a href={repository} target="_blank" rel="noreferrer">GitHub <Icon name="arrow" size={15}/></a>
        <button className="icon-button" onClick={() => setDark(!dark)}
          aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}>
          <Icon name={dark ? "sun" : "moon"} />
        </button>
      </nav>
    </div>
  </header>;
}

function HandPreview() {
  return <div className="scan" aria-hidden="true">
    <img src="/hand.webp" srcSet="/hand-768.webp 768w, /hand.webp 1254w"
      sizes="(max-width: 650px) 80vw, (max-width: 1100px) 380px, 480px" width="1254" height="1254" alt="" fetchPriority="high"/>
    <svg viewBox="0 0 1254 1254" fill="none">
      <g stroke="currentColor" strokeWidth="3">
        <circle cx="212" cy="173" r="72"/>
        <circle cx="212" cy="173" r="104" opacity=".52"/>
        <path d="M212 35v52m0 172v52M74 173h52m172 0h52"/>
      </g>
      <circle cx="212" cy="173" r="20" fill="currentColor"/>
    </svg>
  </div>;
}

type Tracking = ReturnType<typeof useTracking>;
const actions = { off: "Start camera", permission: "Cancel", loading: "Cancel", live: "Stop camera", error: "Try again" };

function Camera({ tracking, expanded, setExpanded }: {
  tracking: Tracking; expanded: boolean; setExpanded: (expanded: boolean) => void;
}) {
  const { phase, video, canvas, gesture, error, toggle } = tracking;
  const exit = useRef<HTMLButtonElement>(null);
  const live = phase === "live";
  const waiting = phase === "permission" || phase === "loading";
  const label = live ? (gesture === "none" ? "Looking for hand" : gesture === "move" ? "Tracking" : "Pinching")
    : waiting ? "Starting" : error ? "Camera unavailable" : "Camera off";

  return <div className={"stage " + phase + (expanded ? " expanded" : "")}
    role={expanded ? "dialog" : "region"} aria-modal={expanded || undefined} aria-label="Camera preview"
    onKeyDown={event => {
      if (event.key === "Escape" && expanded) {
        setExpanded(false);
        exit.current?.focus();
      }
    }}>
    <video ref={video} playsInline muted aria-label="Mirrored camera preview"/>
    <canvas ref={canvas} aria-hidden="true"/>
    {phase === "off" && <HandPreview/>}
    <div className="overlay bar">
      <span className="status" role="status"><i/>{label}</span>
      <button ref={exit} className="icon-button" aria-label={expanded ? "Collapse camera view" : "Expand camera view"}
        onClick={() => { setExpanded(!expanded); exit.current?.focus(); }}>
        <Icon name={expanded ? "shrink" : "expand"} size={22}/>
      </button>
    </div>
    {waiting && <div className="notice" role="status">
      <span className="spinner"/>
      {phase === "permission" ? "Allow camera access in your browser." : "Loading hand tracking…"}
    </div>}
    {error && <div className="notice" role="alert">{error}</div>}
    <div className="stage-bottom">
      <span><Icon name="lock" size={15}/>Video stays on this device</span>
      {expanded && <button className="secondary" onClick={toggle}>
        {actions[phase]}
      </button>}
    </div>
  </div>;
}

function CursorTest({ test, inert }: { test: ReturnType<typeof useCursor>; inert: boolean }) {
  const { field, target, cursor, count, setCount } = test;
  return <section className="test" inert={inert} aria-labelledby="test-title">
    <div className="bar">
      <h2 id="test-title">Cursor test</h2>
      <div className="counter">
        <output>{count} {count === 1 ? "click" : "clicks"}</output>
        <button className="icon-button" aria-label="Reset click count" disabled={!count} onClick={() => setCount(0)}>
          <Icon name="reset" size={17}/>
        </button>
      </div>
    </div>
    <div className="field" ref={field}>
      <button ref={target} className="target" onClick={() => setCount(current => current + 1)}>
        <span key={count} className={count ? "hit" : ""}><Icon name="target" size={21}/></span>
        Pinch here
      </button>
      <span className="cursor" aria-hidden="true" hidden ref={cursor}/>
    </div>
  </section>;
}

export default function App() {
  const [expanded, setExpanded] = useState(false);
  const [dialog, setDialog] = useState<"help" | "mac" | null>(null);
  const bridge = useBridge();
  const test = useCursor(bridge.send);
  const tracking = useTracking(test.move);
  const { phase, toggle } = tracking;
  const starting = phase === "permission" || phase === "loading";
  const close = () => setDialog(null);
  const setup = () => setDialog("mac");

  function toggleCamera(button: HTMLButtonElement) {
    // Bring the target into reach on short screens without hiding Stop camera.
    if ((phase === "off" || phase === "error") && test.field.current) {
      const overflow = test.field.current.getBoundingClientRect().bottom + 16 - window.innerHeight;
      const top = Math.min(overflow, button.getBoundingClientRect().top - 16);
      if (top > 0) window.scrollBy({ top, behavior: "auto" });
    }
    toggle();
  }

  return <>
    <Header inert={expanded} help={() => setDialog("help")}/>
    <main className="wrap">
      <div className="intro bar" inert={expanded}>
        <div>
          <h1>Gesture control</h1>
          <p>Point to move the cursor. Pinch to click.</p>
        </div>
        <button className="primary" onClick={event => toggleCamera(event.currentTarget)}>
          <Icon name={phase === "live" ? "stop" : starting ? "close" : "video"}/>
          {actions[phase]}
        </button>
      </div>
      <div className="workspace">
        <Camera tracking={tracking} expanded={expanded} setExpanded={setExpanded}/>
        <Gestures inert={expanded} gesture={tracking.gesture} connection={bridge.state} open={setup}/>
        <CursorTest test={test} inert={expanded || dialog !== null}/>
      </div>
    </main>
    <footer className="wrap bar" inert={expanded}>
      <span>AirTouch Web</span>
      <span>Hand tracking runs locally. MediaPipe may send limited usage and performance metrics.</span>
      <a href={repository} target="_blank" rel="noreferrer">GitHub <Icon name="arrow" size={14}/></a>
    </footer>
    {dialog === "help" && <Help close={close} setup={setup}/>}
    {dialog === "mac" && <BridgeDialog bridge={bridge} close={close}/>}
  </>;
}
