import { useLayoutEffect, useRef, type ReactNode } from "react";
import { Icon } from "./Icon";
import type { useBridge } from "./useBridge";

export const repository = "https://github.com/wahwaeknoor-2008/AirTouch";

function Dialog({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDialogElement>(null);
  useLayoutEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);

  return <dialog ref={ref} aria-labelledby="dialog-title" onCancel={close}
    onClick={event => { if (event.target === ref.current) close(); }}>
    <div className="sheet">
      <div className="bar">
        <h2 id="dialog-title">{title}</h2>
        <button className="icon-button" aria-label="Close" onClick={close}><Icon name="close"/></button>
      </div>
      {children}
    </div>
  </dialog>;
}

export function Help({ close, setup }: { close: () => void; setup: () => void }) {
  return <Dialog title="How to use AirTouch" close={close}>
    <ol>
      <li><h3>Start the camera</h3>
        <p>Allow camera access when your browser asks. Face a light source and hold one hand in view, palm toward the camera.</p></li>
      <li><h3>Try the cursor test</h3>
        <p>Move your index finger to guide the orange cursor over “Pinch here”. Touch your thumb to your index fingertip to click. Separate them before the next click.</p></li>
      <li><h3>Control your Mac</h3>
        <p>By default, your hand only controls the test area. To move, click and drag across your desktop, <button className="text-link" onClick={setup}>connect the Mac companion</button>.</p></li>
      <li><h3>Stop tracking</h3>
        <p>Choose Stop camera to turn off the camera and release any held click. Disconnect the companion when you’re done.</p></li>
    </ol>
    <p className="note">Video stays on your device. MediaPipe may send limited usage and performance metrics.</p>
  </Dialog>;
}

export function BridgeDialog({ bridge, close }: {
  bridge: ReturnType<typeof useBridge>; close: () => void;
}) {
  const { state, message, connect, disconnect } = bridge;
  const connected = state === "connected";
  return <Dialog title="Mac pointer" close={close}>
    {connected ? <>
      <h3 className="success" role="status"><Icon name="check"/> Connected to this Mac</h3>
      <p>While the camera is on, your index finger moves the system pointer. Pinch to click or hold a pinch to drag. Open your fingers to release.</p>
      <button className="primary" onClick={() => { disconnect(); close(); }}>Disconnect Mac pointer</button>
    </> : <>
      <p>Let AirTouch move and click the system pointer on this Mac. The companion receives only cursor coordinates and button presses.</p>
      <details>
        <summary>Set up the Mac companion</summary>
        <p>Follow the <a href={repository + "/blob/main/docs/web_pointer_bridge.md"} target="_blank" rel="noreferrer">installation guide <Icon name="arrow" size={13}/></a> and allow Terminal in macOS Accessibility settings.</p>
        {location.protocol === "https:" ? <>
          <p>From the AirTouch folder with the Python environment active, run this command and leave Terminal open.</p>
          <code>python scripts/web_bridge.py --origin "{location.origin}"</code>
        </> : <p>The companion requires HTTPS. Open <a href="https://air-touch-alpha.vercel.app">AirTouch over HTTPS</a> to connect.</p>}
      </details>
      {state === "offline" ? <form onSubmit={event => {
        event.preventDefault();
        const input = event.currentTarget.elements.namedItem("token") as HTMLInputElement;
        connect(input.value);
        input.value = "";
      }}>
        <label htmlFor="token">Session token</label>
        <input type="password" id="token" name="token" placeholder="Paste token from Terminal" autoComplete="off"
          spellCheck={false} required aria-describedby="connection-error"/>
        <p id="connection-error" role="alert">{message}</p>
        <button className="primary">Connect Mac pointer <Icon name="right"/></button>
      </form> : <>
        <p role="status">Connecting to the local companion…</p>
        <button className="secondary" onClick={() => disconnect()}>Cancel connection</button>
      </>}
      <p className="note">Only use a token from your own Mac. Keep it private.</p>
    </>}
  </Dialog>;
}
