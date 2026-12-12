/// <reference types="vite/client" />
import { HandLandmarker } from "@mediapipe/tasks-vision";
import wasmLoaderPath from "@mediapipe/tasks-vision/vision_wasm_internal.js?url";
import wasmBinaryPath from "@mediapipe/tasks-vision/vision_wasm_internal.wasm?url";

const modelAssetPath = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";

export function createTracker() {
  // Bundle the loader and WASM from the same install as the JS API.
  return HandLandmarker.createFromOptions({ wasmLoaderPath, wasmBinaryPath }, {
    baseOptions: { modelAssetPath },
    runningMode: "VIDEO",
    numHands: 1,
    minHandDetectionConfidence: 0.55,
    minHandPresenceConfidence: 0.55,
    minTrackingConfidence: 0.55,
  });
}

type Point = { x: number; y: number };

export function drawHand(context: CanvasRenderingContext2D, hand: Point[]) {
  const { width, height } = context.canvas;
  const points = hand.map(({x, y}) => ({ x: x * width, y: y * height }));
  context.lineWidth = Math.max(2, width / 440);
  context.strokeStyle = "#ff622a";
  context.beginPath();
  for (const { start, end } of HandLandmarker.HAND_CONNECTIONS) {
    context.moveTo(points[start].x, points[start].y);
    context.lineTo(points[end].x, points[end].y);
  }
  context.stroke();
  points.forEach(({x, y}, index) => {
    context.beginPath();
    context.arc(x, y, context.lineWidth * (index === 8 ? 3.5 : 1.7), 0, 2 * Math.PI);
    context.fillStyle = index === 8 ? "white" : "#ff622a";
    context.fill();
    if (index === 8) context.stroke();
  });
}
