import { useEffect, useRef, useState } from "react";
import type { HandLandmarker } from "@mediapipe/tasks-vision";

export type Position = { x: number; y: number; pinched: boolean };
type Phase = "off" | "permission" | "loading" | "live" | "error";
type Gesture = "none" | "move" | "pinch";

function smooth(previous: number, next: number) {
  return previous + (Math.min(1, Math.max(0, next)) - previous) * 0.35;
}

function cameraError(error: unknown) {
  switch (error instanceof Error && error.name) {
    case "NotAllowedError":
    case "SecurityError":
      return "Allow camera access in your browser’s site settings, then try again.";
    case "NotFoundError":
      return "No camera found. Connect a camera and try again.";
    case "NotReadableError":
      return "Close any other apps using your camera and try again.";
    default:
      return "Check that your camera is connected and enabled in system settings.";
  }
}

export function useTracking(onPosition: (position: Position | null) => void) {
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [phase, setPhase] = useState<Phase>("off");
  const [gesture, setGesture] = useState<Gesture>("none");
  const [error, setError] = useState("");
  const running = phase !== "off" && phase !== "error";

  useEffect(() => {
    if (!running) return;
    const preview = video.current!;
    const layer = canvas.current!;
    const context = layer.getContext("2d")!;
    let track: MediaStreamTrack;
    let stream: MediaStream | undefined;
    let tracker: HandLandmarker | undefined;
    let frame = 0;
    let disposed = false;
    let previousTime = -1;
    let lastGesture: Gesture = "none";
    let position: Position = { x: 0.5, y: 0.5, pinched: false };

    function fail(reason: string) {
      if (disposed) return;
      setError(reason);
      setPhase("error");
    }

    function updateGesture(next: Gesture) {
      if (next !== lastGesture) {
        lastGesture = next;
        setGesture(next);
      }
    }

    function loseHand() {
      if (lastGesture === "none") return;
      context.clearRect(0, 0, layer.width, layer.height);
      position = { ...position, pinched: false };
      onPosition(null);
      updateGesture("none");
    }

    function renderHand(hand: { x: number; y: number }[], draw: typeof import("./tracker").drawHand) {
      if (layer.width !== preview.videoWidth || layer.height !== preview.videoHeight) {
        layer.width = preview.videoWidth;
        layer.height = preview.videoHeight;
      }
      context.clearRect(0, 0, layer.width, layer.height);
      draw(context, hand);
      const tip = hand[8];
      const distance = Math.hypot(hand[4].x - tip.x, hand[4].y - tip.y);
      // A wider release threshold prevents a shaky pinch from clicking twice.
      const pinched = distance < (position.pinched ? 0.07 : 0.055);
      position = {
        x: smooth(position.x, 1 - tip.x),
        y: smooth(position.y, tip.y),
        pinched,
      };
      onPosition(position);
      updateGesture(pinched ? "pinch" : "move");
    }

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        fail("Open AirTouch over HTTPS or localhost in a browser that supports camera access.");
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          audio: false,
          video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
        });
        if (disposed) {
          stream.getTracks().forEach(track => track.stop());
          return;
        }
        track = stream.getVideoTracks()[0];
        track.onended = () => fail("The camera disconnected. Reconnect it and try again.");
        track.onmute = loseHand;
        preview.srcObject = stream;
        await preview.play();
      } catch (cause) {
        fail(cameraError(cause));
        return;
      }
      if (disposed) return;
      setPhase("loading");
      try {
        const { createTracker, drawHand } = await import("./tracker");
        if (disposed) return;
        tracker = await createTracker();
        if (disposed) {
          tracker.close();
          return;
        }

        function tick() {
          if (disposed || !tracker) return;
          if (!document.hidden && !track.muted && preview.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
              preview.currentTime !== previousTime) {
            previousTime = preview.currentTime;
            try {
              const hand = tracker.detectForVideo(preview, performance.now()).landmarks[0];
              if (hand) renderHand(hand, drawHand);
              else loseHand();
            } catch {
              fail("Hand tracking stopped. Restart your camera to continue.");
              return;
            }
          }
          frame = requestAnimationFrame(tick);
        }
        setPhase("live");
        frame = requestAnimationFrame(tick);
      } catch {
        fail("The hand tracker couldn’t load. Check your connection and try again.");
      }
    }

    function stop() {
      setPhase("off");
    }
    function visibilityChanged() {
      if (document.hidden) loseHand();
    }
    document.addEventListener("visibilitychange", visibilityChanged);
    window.addEventListener("pagehide", stop);
    void start();
    return () => {
      disposed = true;
      document.removeEventListener("visibilitychange", visibilityChanged);
      window.removeEventListener("pagehide", stop);
      cancelAnimationFrame(frame);
      loseHand();
      stream?.getTracks().forEach(track => track.stop());
      preview.srcObject = null;
      tracker?.close();
    };
  }, [running, onPosition]);

  function toggle() {
    setError("");
    setPhase(running ? "off" : "permission");
  }

  return { phase, video, canvas, gesture, error, toggle };
}
