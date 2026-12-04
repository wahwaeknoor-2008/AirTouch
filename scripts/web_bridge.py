"""Local companion bridge for AirTouch Web.

Run this on the Mac that should receive mouse movement. It binds only to
127.0.0.1, validates the browser Origin, requires a random session token,
and releases any held mouse button when the connection ends.
"""
from __future__ import annotations

import argparse
import json
import math
import secrets
import sys
import threading
from urllib.parse import urlparse

from websockets.sync.server import serve

from airtouch.mouse_backend import MouseButton, create_mouse_backend
from airtouch.platform_utils import get_screen_size

HOST = "127.0.0.1"
PORT = 8765


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AirTouch Web local mouse bridge")
    parser.add_argument(
        "--origin",
        required=True,
        help="Exact HTTPS origin of your deployed AirTouch Web app, e.g. https://airtouch.example.vercel.app",
    )
    return parser.parse_args()


def validate_origin(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise SystemExit("Origin must be an exact HTTPS origin, with no path, query, or fragment.")
    if parsed.username or parsed.password:
        raise SystemExit("Do not include credentials in the origin.")
    return f"https://{parsed.netloc}"


def main() -> None:
    args = parse_args()
    origin = validate_origin(args.origin)
    token = secrets.token_urlsafe(24)
    active_lock = threading.Lock()

    print("\nAirTouch Web local companion")
    print(f"Allowed website: {origin}")
    print(f"Listening only on: ws://{HOST}:{PORT}")
    print("\nPaste this one-time token into AirTouch Web:")
    print(token)
    print("\nKeep this Terminal window open while using AirTouch.")
    print("Press Ctrl+C here to stop the companion.\n")

    def handle_connection(connection) -> None:
        if not active_lock.acquire(blocking=False):
            connection.send(json.dumps({"type": "error", "message": "Another AirTouch session is already connected."}))
            return

        mouse = None
        left_is_down = False
        try:
            try:
                first = connection.recv(timeout=10)
                auth = json.loads(first)
            except Exception:
                connection.send(json.dumps({"type": "error", "message": "Authentication timed out."}))
                return

            if not isinstance(auth, dict) or auth.get("type") != "auth" or not secrets.compare_digest(str(auth.get("token", "")), token):
                connection.send(json.dumps({"type": "error", "message": "Invalid session token."}))
                return

            mouse = create_mouse_backend()
            screen_width, screen_height = get_screen_size()
            connection.send(json.dumps({"type": "ready", "message": "Mac pointer control is connected."}))
            print("AirTouch Web connected. Move your hand to control the Mac pointer.")

            for raw_message in connection:
                try:
                    message = json.loads(raw_message)
                    x = float(message.get("x"))
                    y = float(message.get("y"))
                    left_down = message.get("left_down", False)
                    if not (math.isfinite(x) and math.isfinite(y) and isinstance(left_down, bool)):
                        continue
                    x = min(1.0, max(0.0, x))
                    y = min(1.0, max(0.0, y))
                    px = round(x * max(0, screen_width - 1))
                    py = round(y * max(0, screen_height - 1))
                    mouse.set_position(px, py)

                    if left_down and not left_is_down:
                        mouse.press(MouseButton.LEFT)
                        left_is_down = True
                    elif not left_down and left_is_down:
                        mouse.release(MouseButton.LEFT)
                        left_is_down = False
                except (TypeError, ValueError, json.JSONDecodeError):
                    continue
                except Exception as exc:
                    print(f"Mouse-control error: {exc}", file=sys.stderr)
                    break
        finally:
            if mouse is not None and left_is_down:
                try:
                    mouse.release(MouseButton.LEFT)
                except Exception:
                    pass
            print("AirTouch Web disconnected; mouse buttons released.")
            active_lock.release()

    try:
        with serve(
            handle_connection,
            HOST,
            PORT,
            origins=[origin],
            max_size=2048,
            compression=None,
            ping_interval=20,
            ping_timeout=20,
        ) as server:
            server.serve_forever()
    except KeyboardInterrupt:
        print("\nAirTouch Web companion stopped.")


if __name__ == "__main__":
    main()
