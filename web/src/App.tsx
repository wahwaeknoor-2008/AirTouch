import { useEffect, useRef, useState } from "react";
import { FilesetResolver, HandLandmarker } from "@mediapipe/tasks-vision";

type CameraStatus = "idle" | "starting" | "live" | "error";
type CursorState = { x: number; y: number; visible: boolean; pinched: boolean };

const WASM_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.2.3/wasm";
const HAND_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const CONNECTIONS: [number, number][] = [
  [0,1],[1,2],[2,3],[3,4],[0,5],[5,6],[6,7],[7,8],[5,9],[9,10],
  [10,11],[11,12],[9,13],[13,14],[14,15],[15,16],[13,17],[17,18],
  [18,19],[19,20],[0,17],
];

export default function App() {
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const surfaceRef = useRef<HTMLDivElement>(null);
  const targetRef = useRef<HTMLButtonElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const landmarkerRef = useRef<HandLandmarker | null>(null);
  const frameRef = useRef<number | null>(null);
  const lastVideoTimeRef = useRef(-1);
  const wasPinchedRef = useRef(false);
  const smoothRef = useRef({ x: 0.5, y: 0.5 });
  const pointerSocketRef = useRef<WebSocket | null>(null);

  const [status, setStatus] = useState<CameraStatus>("idle");
  const [error, setError] = useState("");
  const [handDetected, setHandDetected] = useState(false);
  const [gesture, setGesture] = useState("Waiting for hand");
  const [clickCount, setClickCount] = useState(0);
  const [cursor, setCursor] = useState<CursorState>({ x: 50, y: 50, visible: false, pinched: false });
  const [bridgeToken, setBridgeToken] = useState("");
  const [pointerStatus, setPointerStatus] = useState<"disconnected" | "connecting" | "connected">("disconnected");
  const [pointerMessage, setPointerMessage] = useState("Start the local companion on your Mac, then connect here.");

  function sendPointerControl(x: number, y: number, leftDown: boolean) {
    const socket = pointerSocketRef.current;
    if (socket?.readyState === WebSocket.OPEN && socket.bufferedAmount < 8192) {
      socket.send(JSON.stringify({ x, y, left_down: leftDown }));
    }
  }

  function connectPointer() {
    const token = bridgeToken.trim();
    if (!token) {
      setPointerMessage("Paste the one-time token shown in your Mac Terminal.");
      return;
    }
    setPointerStatus("connecting");
    setPointerMessage("Connecting to the local Mac companion…");
    try {
      const socket = new WebSocket("ws://127.0.0.1:8765");
      pointerSocketRef.current = socket;
      socket.onopen = () => {
        socket.send(JSON.stringify({ type: "auth", token }));
      };
      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(String(event.data)) as { type?: string; message?: string };
          if (message.type === "ready") {
            setPointerStatus("connected");
            setPointerMessage("Connected. Your real Mac pointer will now follow your index finger when tracking is on.");
          } else if (message.type === "error") {
            setPointerMessage(message.message || "The local companion rejected the connection.");
            setPointerStatus("disconnected");
            socket.close();
          }
        } catch {
          setPointerMessage("Received an unreadable response from the local companion.");
        }
      };
      socket.onerror = () => {
        setPointerMessage("Could not reach the Mac companion. Check that its Terminal window is still running and allow Loopback network access in Chrome.");
      };
      socket.onclose = () => {
        if (pointerSocketRef.current === socket) pointerSocketRef.current = null;
        setPointerStatus("disconnected");
      };
    } catch {
      setPointerStatus("disconnected");
      setPointerMessage("The browser could not open a connection to the local companion.");
    }
  }

  function disconnectPointer() {
    sendPointerControl(smoothRef.current.x, smoothRef.current.y, false);
    pointerSocketRef.current?.close();
    pointerSocketRef.current = null;
    setPointerStatus("disconnected");
    setPointerMessage("Disconnected. Your Mac pointer is no longer controlled by AirTouch Web.");
  }

  function clearCanvas() {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (canvas && ctx) ctx.clearRect(0, 0, canvas.width, canvas.height);
  }

  function stopResources() {
    sendPointerControl(smoothRef.current.x, smoothRef.current.y, false);
    if (frameRef.current !== null) cancelAnimationFrame(frameRef.current);
    frameRef.current = null;
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    landmarkerRef.current?.close();
    landmarkerRef.current = null;
    wasPinchedRef.current = false;
    clearCanvas();
  }

  function stopSession() {
    stopResources();
    setStatus("idle");
    setHandDetected(false);
    setGesture("Waiting for hand");
    setCursor({ x: 50, y: 50, visible: false, pinched: false });
    setError("");
  }

  function drawHand(landmarks: { x: number; y: number }[], video: HTMLVideoElement) {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    const bounds = video.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    const width = Math.max(1, Math.round(bounds.width * dpr));
    const height = Math.max(1, Math.round(bounds.height * dpr));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, bounds.width, bounds.height);
    const scale = Math.max(bounds.width / video.videoWidth, bounds.height / video.videoHeight);
    const drawnWidth = video.videoWidth * scale;
    const drawnHeight = video.videoHeight * scale;
    const cropX = (drawnWidth - bounds.width) / 2;
    const cropY = (drawnHeight - bounds.height) / 2;
    const point = (i: number) => ({
      x: landmarks[i].x * drawnWidth - cropX,
      y: landmarks[i].y * drawnHeight - cropY,
    });
    ctx.lineWidth = 2.5;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#a4f36d";
    for (const [aIndex, bIndex] of CONNECTIONS) {
      const a = point(aIndex);
      const b = point(bIndex);
      ctx.beginPath();
      ctx.moveTo(a.x, a.y);
      ctx.lineTo(b.x, b.y);
      ctx.stroke();
    }
    landmarks.forEach((_, i) => {
      const p = point(i);
      ctx.beginPath();
      ctx.arc(p.x, p.y, i === 8 ? 6 : 3, 0, Math.PI * 2);
      ctx.fillStyle = i === 8 ? "#ffffff" : "#a4f36d";
      ctx.fill();
    });
  }

  function tryVirtualClick(x: number, y: number) {
    const surface = surfaceRef.current;
    const target = targetRef.current;
    if (!surface || !target) return;
    const s = surface.getBoundingClientRect();
    const t = target.getBoundingClientRect();
    const px = s.left + x * s.width;
    const py = s.top + y * s.height;
    if (px >= t.left && px <= t.right && py >= t.top && py <= t.bottom) target.click();
  }

  function renderFrame() {
    const video = videoRef.current;
    const landmarker = landmarkerRef.current;
    if (video && landmarker && video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
        video.currentTime !== lastVideoTimeRef.current) {
      lastVideoTimeRef.current = video.currentTime;
      const result = landmarker.detectForVideo(video, performance.now());
      const hand = result.landmarks[0];
      if (hand) {
        drawHand(hand, video);
        setHandDetected(true);
        const targetX = Math.min(1, Math.max(0, 1 - hand[8].x));
        const targetY = Math.min(1, Math.max(0, hand[8].y));
        const smooth = smoothRef.current;
        smooth.x += (targetX - smooth.x) * 0.35;
        smooth.y += (targetY - smooth.y) * 0.35;
        const pinchDistance = Math.hypot(hand[4].x - hand[8].x, hand[4].y - hand[8].y);
        const pinched = pinchDistance < 0.055;
        setCursor({ x: smooth.x * 100, y: smooth.y * 100, visible: true, pinched });
        setGesture(pinched ? "Pinch detected" : "Move index finger");
        sendPointerControl(smooth.x, smooth.y, pinched);
        if (pinched && !wasPinchedRef.current) tryVirtualClick(smooth.x, smooth.y);
        wasPinchedRef.current = pinched;
      } else {
        clearCanvas();
        setHandDetected(false);
        setGesture("Show one hand to the camera");
        setCursor((current) => ({ ...current, visible: false, pinched: false }));
        sendPointerControl(smoothRef.current.x, smoothRef.current.y, false);
        wasPinchedRef.current = false;
      }
    }
    frameRef.current = requestAnimationFrame(renderFrame);
  }

  async function startSession() {
    setStatus("starting");
    setError("");
    setGesture("Requesting camera access");
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        throw new Error("Camera access needs a modern browser and a secure HTTPS connection (localhost is also supported).");
      }
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      streamRef.current = stream;
      if (!videoRef.current) throw new Error("The camera preview could not be opened.");
      videoRef.current.srcObject = stream;
      await videoRef.current.play();

      setGesture("Loading hand-tracking model");
      const vision = await FilesetResolver.forVisionTasks(WASM_URL);
      const landmarker = await HandLandmarker.createFromOptions(vision, {
        baseOptions: { modelAssetPath: HAND_MODEL_URL },
        runningMode: "VIDEO",
        numHands: 1,
        minHandDetectionConfidence: 0.55,
        minHandPresenceConfidence: 0.55,
        minTrackingConfidence: 0.55,
      });
      landmarkerRef.current = landmarker;
      lastVideoTimeRef.current = -1;
      smoothRef.current = { x: 0.5, y: 0.5 };
      wasPinchedRef.current = false;
      setStatus("live");
      setGesture("Show one hand to the camera");
      frameRef.current = requestAnimationFrame(renderFrame);
    } catch (err) {
      stopResources();
      setStatus("error");
      setGesture("Camera unavailable");
      setError(err instanceof Error ? err.message : "An unexpected camera error occurred.");
    }
  }

  useEffect(() => () => {
    if (frameRef.current !== null) cancelAnimationFrame(frameRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop());
    landmarkerRef.current?.close();
    pointerSocketRef.current?.close();
  }, []);

  const live = status === "live";
  const starting = status === "starting";

  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="#"><span className="brand-mark">A</span> AirTouch <span className="tag">WEB</span></a>
        <span className="status"><i className={live ? "dot live" : "dot"} />{live ? "Camera session active" : starting ? "Starting session" : "System ready"}</span>
      </header>

      <section className="hero">
        <div className="eyebrow"><span /> GESTURE CONTROL, REIMAGINED</div>
        <h1>Your hand.<br /><span>Your interface.</span></h1>
        <p className="intro">A touch-free cursor experience powered by real-time hand tracking. Move your index finger to navigate, then pinch your thumb and index finger to click.</p>
      </section>

      <section className="workspace">
        <div className="camera-card">
          <div className="card-head">
            <div><span className="mini-label">01 / CAMERA VIEW</span><h2>Live workspace</h2></div>
            <span className="pill"><i className={live ? "dot live" : "dot"} />{live ? "TRACKING" : starting ? "LOADING" : "STANDBY"}</span>
          </div>
          <div className={live ? "camera-stage camera-on" : "camera-stage"}>
            <video ref={videoRef} className="camera-video" autoPlay playsInline muted />
            <canvas ref={canvasRef} className="landmark-canvas" />
            {!live && <div className="camera-placeholder">
              <span className="camera-symbol">◎</span>
              <p>{starting ? "Preparing your camera and hand tracker…" : "Your camera preview will appear here"}</p>
              <span className="stage-caption">CAMERA FRAMES STAY ON THIS DEVICE</span>
            </div>}
            {live && <div className="tracking-chip"><i className={handDetected ? "dot live" : "dot"} />{handDetected ? "HAND DETECTED" : "SEARCHING FOR HAND"}</div>}
          </div>
          {error && <div className="error-banner">{error}</div>}
          <button className="primary" onClick={live ? stopSession : startSession} disabled={starting}>
            {starting ? "Starting camera…" : live ? "End session" : status === "error" ? "Try again" : "Start camera & tracking"} <span>{live ? "■" : "↗"}</span>
          </button>
        </div>

        <aside className="side-card">
          <span className="mini-label">02 / GESTURE STATUS</span>
          <h2>Gesture controls</h2>
          <div className="live-gesture">
            <span className="gesture-icon">✦</span>
            <div><small>LIVE DETECTION</small><b>{gesture}</b></div>
            <span className={handDetected ? "state active" : "state"}>{handDetected ? "ON" : "—"}</span>
          </div>
          <div className="gesture"><span className="gesture-icon">☝</span><div><b>Move cursor</b><small>Point with your index finger</small></div><span className="state">01</span></div>
          <div className="gesture"><span className="gesture-icon">🤏</span><div><b>Pinch to click</b><small>Touch thumb to index finger</small></div><span className="state">02</span></div>
          <div className="gesture"><span className="gesture-icon">✋</span><div><b>Pause</b><small>End the session to pause</small></div><span className="state">03</span></div>
          <div className="tip"><b>Quick setup</b><p>Use good lighting, keep your hand in view, and hold your palm toward the camera. The first model load may take a moment.</p></div>
        </aside>
      </section>

      <section className="pointer-card">
        <div className="interaction-heading">
          <div><span className="mini-label">03 / MAC DESKTOP BRIDGE</span><h2>Control your actual Mac pointer</h2></div>
          <span className={pointerStatus === "connected" ? "connection-badge connected" : "connection-badge"}>
            <i className={pointerStatus === "connected" ? "dot live" : "dot"} />
            {pointerStatus === "connected" ? "CONNECTED" : pointerStatus === "connecting" ? "CONNECTING" : "NOT CONNECTED"}
          </span>
        </div>
        <p className="interaction-copy">Connect to the small Python companion running on this Mac. Once connected, your index finger moves the system cursor and a pinch presses/releases the left mouse button.</p>
        <div className="bridge-controls">
          <label className="token-field">
            <span>ONE-TIME SESSION TOKEN</span>
            <input type="password" value={bridgeToken} onChange={(event) => setBridgeToken(event.target.value)} placeholder="Paste token from Terminal" autoComplete="off" spellCheck={false} />
          </label>
          <button className="bridge-button" onClick={pointerStatus === "connected" ? disconnectPointer : connectPointer} disabled={pointerStatus === "connecting"}>
            {pointerStatus === "connected" ? "Disconnect Mac" : pointerStatus === "connecting" ? "Connecting…" : "Connect Mac pointer"}
          </button>
        </div>
        <p className={pointerStatus === "connected" ? "bridge-message success" : "bridge-message"}>{pointerMessage}</p>
        <p className="bridge-safety">Security: the companion listens only on this Mac, checks this website's origin, and needs the session token. Pinch and release to click; holding a pinch acts like click-and-drag.</p>
      </section>

      <section className="interaction-card">
        <div className="interaction-heading">
          <div><span className="mini-label">04 / IN-PAGE TEST</span><h2>Try your air cursor</h2></div>
          <span className="click-counter">{clickCount} {clickCount === 1 ? "click" : "clicks"}</span>
        </div>
        <p className="interaction-copy">Move your index finger to guide the green cursor. Pinch while the cursor is over the button to activate it.</p>
        <div className="interaction-surface" ref={surfaceRef}>
          <div className="surface-grid" />
          <div className="surface-label">INTERACTION AREA</div>
          <button ref={targetRef} className="click-target" onClick={() => setClickCount((count) => count + 1)}>
            <span>⌁</span> Pinch to activate
          </button>
          <div className={cursor.visible ? (cursor.pinched ? "virtual-cursor visible pinched" : "virtual-cursor visible") : "virtual-cursor"}
            style={{ left: cursor.x + "%", top: cursor.y + "%" }}><span /></div>
          {!live && <div className="surface-hint">Start the camera to enable your virtual cursor</div>}
        </div>
      </section>

      <footer>
        <span>AirTouch Web <span className="muted">· Browser edition</span></span>
        <span>Video is processed on-device. MediaPipe may send limited usage and performance metrics.</span>
      </footer>
    </main>
  );
}
