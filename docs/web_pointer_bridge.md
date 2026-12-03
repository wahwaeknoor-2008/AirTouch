# AirTouch Web: control the real Mac pointer

AirTouch Web performs hand tracking in the browser. Browsers do not let a website move the operating system's pointer directly, so the Mac runs a small local companion that receives hand coordinates and uses AirTouch's existing `CursorController`.

## 1. Update the Mac project

Open Terminal and run:

```bash
cd ~/AirTouch
source .venv/bin/activate
python -m pip install -e .
```

This installs the `websockets` dependency used by the local companion.

## 2. Start the local companion

Use the exact HTTPS origin of your AirTouch Web deployment (no path and no trailing slash):

```bash
python scripts/web_bridge.py --origin https://YOUR-AIRTOUCH-DEPLOYMENT.vercel.app
```

Replace the example domain with the exact domain shown in your browser's address bar. Keep this Terminal window open. The companion prints a one-time session token.

The companion binds only to `127.0.0.1`, validates the requesting website's Origin, accepts one connection at a time, and requires the one-time token. It is not exposed to your Wi-Fi network or the public internet.

## 3. Connect from the website

1. Open the deployed AirTouch Web page in Chrome.
2. Allow camera access and start hand tracking.
3. In **Mac Desktop Bridge**, paste the one-time token from Terminal.
4. Click **Connect Mac pointer**. When Chrome asks for Loopback / Local network access, choose **Allow**.
5. Move your index finger to move the actual Mac pointer. Pinch thumb and index finger to press the left mouse button; separate them to release it. Holding a pinch while moving performs click-and-drag.

## 4. macOS permission

The Terminal application running the companion must have **System Settings → Privacy & Security → Accessibility** permission. This is the same permission required by the original AirTouch desktop mouse controller. Quit and reopen Terminal after changing the permission.

## Stop

Click **Disconnect Mac pointer**, stop the camera, or press `Ctrl+C` in the companion Terminal. The companion releases a held mouse button when the browser disconnects or the service stops.

## Troubleshooting

- **Connection refused:** confirm the companion is running in Terminal and that the port 8765 is not already occupied.
- **Origin rejected:** rerun the companion with the exact Vercel origin from the browser address bar.
- **Loopback permission denied:** in Chrome, open the website's Site settings and allow Local network / Loopback access, then reload the website.
- **Pointer does not move:** verify Terminal has Accessibility permission and that the website reports **CONNECTED**. The camera and hand tracker must also be running.
