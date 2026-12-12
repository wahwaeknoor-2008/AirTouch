# Connect AirTouch Web to your Mac

This guide lets you use the hosted AirTouch Web interface to move the cursor on **your own Mac**.

AirTouch Web performs hand tracking in the browser. A small Python companion runs on the same Mac and receives only normalized pointer coordinates and left-button state over a local WebSocket connection. The companion uses `pynput` to control that Mac's pointer.

**Each person runs their own companion on their own Mac.** The public website does not connect to the project author's computer, and you should never use or share another person's session token.

> **Current scope:** This bridge is documented for macOS. The native desktop app and the browser-based bridge are separate run modes. The Web bridge currently supports index-finger pointer movement and thumb/index pinch press-and-release (including click-and-drag); it does not expose every gesture supported by the native desktop app.

## What you need

- A Mac with a built-in or USB camera.
- macOS and Python **3.10, 3.11, or 3.12** (3.12 recommended).
- Git.
- A current version of Google Chrome.
- An internet connection for installing Python packages and loading the hosted web app's hand-tracking assets.

If you need Python 3.12 and use Homebrew:

~~~bash
brew install python@3.12
~~~

## 1. Download the project and install the companion

Open Terminal. Clone the repository and enter its folder:

~~~bash
git clone https://github.com/wahwaeknoor-2008/AirTouch.git
cd AirTouch
~~~

Create a virtual environment and install the dependencies:

~~~bash
python3.12 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install -e .
~~~

The editable install makes the local `airtouch` package importable by the companion. The requirements include the WebSocket server dependency.

If you already have a local AirTouch clone, enter that folder, activate its environment, run `git pull`, then run the two install commands again:

~~~bash
source venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
~~~

## 2. Grant macOS Accessibility permission

The companion moves and clicks the real system pointer, so macOS must allow the app that runs it to control the computer.

1. Open **System Settings → Privacy & Security → Accessibility**.
2. Enable **Terminal** (or the terminal app you use).
3. If it is not listed, use **+** to add it from Applications → Utilities.
4. Quit Terminal completely with **Cmd+Q**, reopen it, return to the AirTouch folder, and activate the environment again.

The browser will separately ask for camera permission when you start AirTouch Web. Allow camera access for the AirTouch website in Chrome.

See [the full macOS permission guide](macos_permissions.md) for more help.

## 3. Start your local Mac companion

In Terminal, from the AirTouch project root with the virtual environment active, run:

~~~bash
python scripts/web_bridge.py --origin "https://air-touch-alpha.vercel.app"
~~~

Use the exact HTTPS origin of the AirTouch website you opened. The default command above is for the public AirTouch deployment. If you are using a different deployment or a local development server, replace the origin with the exact supported HTTPS origin; do not add a page path, query string, or trailing slash.

The companion prints a **one-time session token**. Leave this Terminal window open while you use AirTouch Web.

**Keep the token private.** It authorizes a browser session to control your Mac. It is generated again each time the companion starts, so use the current token only.

## 4. Connect the website to your Mac

1. In Chrome, open [AirTouch Web](https://air-touch-alpha.vercel.app).
2. Choose **Start camera** and allow camera access when Chrome asks.
3. Wait for the tracker to load. You can practice with **Cursor test** before connecting your Mac.
4. Choose **Connect** beside **Mac pointer**.
5. Paste the one-time token printed in Terminal into **Session token**.
6. Choose **Connect Mac pointer**. While connected, a tracked hand controls the system pointer.
7. If Chrome asks to allow the website to access the local network or loopback connection, choose **Allow**.

When the companion reports **Connected to this Mac**, close the dialog and point with your index finger to move your Mac pointer. Touch your thumb and index fingertip together to press the left mouse button; separate them to release it. Holding the pinch while moving performs click-and-drag.

The browser's camera processing stays in the browser. The local bridge receives pointer coordinates and the left-button state; it does not receive camera frames or video.

## 5. Disconnect safely

- Choose **Stop camera** to stop tracking and release a held click.
- Choose **Manage** beside **Mac pointer**, then **Disconnect Mac pointer**.
- Press **Ctrl+C** in the Terminal window running the companion.

The companion releases a held left mouse button when the browser disconnects or the companion stops.

## Security and privacy notes

- The companion listens on **127.0.0.1:8765** only. It is not intended to be reachable from other devices on your Wi-Fi network or the public internet.
- The companion accepts connections only from the exact website origin supplied with `--origin`.
- A fresh random one-time token is required for each companion run.
- Only one browser session can control the Mac at a time.
- Do not post, commit, screenshot, or send your token to anyone. Do not expose port 8765 through your router or firewall.
- Only connect when you trust the website whose origin you supplied. While connected, that page can move your pointer and press/release the left mouse button.

## Troubleshooting

| Problem | What to check |
|---|---|
| `ModuleNotFoundError: websockets` | Activate the environment and run `python -m pip install -r requirements.txt`. |
| `ModuleNotFoundError: airtouch` | From the repository root, run `python -m pip install -e .` in the active environment. |
| Connection refused | Make sure the companion is still running in Terminal. Check whether another process is already using port 8765. |
| Invalid session token | Copy the complete, current token from the Terminal window. Restarting the companion creates a new token. |
| Origin rejected | Stop the companion and restart it with the exact HTTPS origin shown in Chrome's address bar, without a path or trailing slash. |
| Chrome cannot reach the local companion | Allow the website's Local network / Loopback access in Chrome when prompted, then reload the page and reconnect. |
| Website cannot see the hand | Allow camera access for the site in Chrome and close other apps that may be using the camera. |
| Website says connected, but pointer does not move | Confirm **Accessibility** is enabled for the Terminal app that started the companion. Also make sure the camera session is active and a hand is detected. |
| Port 8765 is already in use | Stop the other AirTouch companion process before starting another one. |

For the native desktop app (which uses its own camera and gesture pipeline), see the [main installation guide](installation.md).
