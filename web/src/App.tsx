import { useState } from "react";

export default function App() {
  const [active, setActive] = useState(false);
  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#"><span className="brand-mark">A</span> AirTouch <span className="tag">WEB</span></a>
        <span className="status"><i className={active ? "dot live" : "dot"} />{active ? "Camera session active" : "System ready"}</span>
      </header>
      <section className="hero">
        <div className="eyebrow"><span /> GESTURE CONTROL, REIMAGINED</div>
        <h1>Your hand.<br /><span>Your interface.</span></h1>
        <p className="intro">A touch-free cursor experience powered by real-time hand tracking. Your camera feed stays in your browser.</p>
      </section>
      <section className="workspace">
        <div className="camera-card">
          <div className="card-head"><div><span className="mini-label">01 / CAMERA VIEW</span><h2>Live workspace</h2></div><span className="pill"><i className={active ? "dot live" : "dot"} />{active ? "STARTED" : "STANDBY"}</span></div>
          <div className="camera-stage"><div className="stage-grid" /><div className="camera-symbol">◎</div><p>{active ? "Camera feature is next to be connected" : "Camera preview will appear here"}</p><span className="stage-caption">LOCAL PROCESSING · NO VIDEO UPLOAD</span></div>
          <button className="primary" onClick={() => setActive(v => !v)}>{active ? "End session" : "Start session"} <span>↗</span></button>
        </div>
        <aside className="side-card"><span className="mini-label">02 / GESTURE STATUS</span><h2>Gesture controls</h2><div className="gesture"><span className="gesture-icon">☝</span><div><b>Move cursor</b><small>Index finger tracking</small></div><span className="state">READY</span></div><div className="gesture"><span className="gesture-icon">🤏</span><div><b>Click</b><small>Thumb + index pinch</small></div><span className="state">READY</span></div><div className="gesture"><span className="gesture-icon">✋</span><div><b>Pause</b><small>Open palm gesture</small></div><span className="state">READY</span></div><div className="tip"><b>Quick tip</b><p>Allow camera access when prompted. Hand tracking runs locally in your browser.</p></div></aside>
      </section>
      <footer><span>AirTouch Web <span className="muted">· Browser edition</span></span><span>Built for gesture-first interaction</span></footer>
    </main>
  );
}
