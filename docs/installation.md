# Installation guide

This guide takes you from "nothing installed" to "AirTouch running" on a MacBook.
Every command can be copied and pasted into the **Terminal** app.

## 1. What you need

| Requirement | Details |
|-------------|---------|
| Computer | A Mac with a built-in or USB webcam (Apple Silicon or Intel) |
| Python | **3.10, 3.11 or 3.12** (3.12 recommended and what the project is developed against) |
| Git | To clone the repository (`git --version` to check) |
| Internet | Once, to install packages and download the ~8 MB hand model |

> **Why not the newest Python?** AirTouch depends on MediaPipe. The pinned version in
> `requirements.txt` (0.10.21) needs NumPy 1.x, which only has installers for Python up to 3.12.
> If your `python3` is newer (for example 3.13 or 3.14), install 3.12 next to it as shown below -
> it will not replace anything.

## 2. Check your Python

```bash
python3 --version
```

If it prints `3.10.x`, `3.11.x` or `3.12.x` you are fine. Otherwise install 3.12 with
[Homebrew](https://brew.sh):

```bash
brew install python@3.12
python3.12 --version
```

## 3. Get the code

Replace `YOUR_REPOSITORY_URL` with the URL of **your** GitHub repository (the green **Code** button
on GitHub shows it, e.g. `https://github.com/<your-username>/AirTouch.git`).

```bash
git clone YOUR_REPOSITORY_URL
cd AirTouch
```

## 4. Create a virtual environment and install

A *virtual environment* is a private folder of Python packages just for this project, so it never
clashes with anything else on your computer.

```bash
python3.12 -m venv venv          # use python3.11 or python3.10 if that is what you have
source venv/bin/activate         # your prompt now starts with (venv)

python -m pip install --upgrade pip
pip install -r requirements.txt
python -m pip install -e .       # make the local airtouch package available to companion scripts
```

Every time you open a **new** Terminal window you must run `source venv/bin/activate` again.
The editable install is required by the optional [AirTouch Web Mac companion](web_pointer_bridge.md).

### Shortcut

`scripts/setup.sh` does steps 4 and 5 for you (it also finds a suitable Python by itself):

```bash
bash scripts/setup.sh
```

## 5. Download the hand model

AirTouch downloads this automatically on first start, but you can do it now:

```bash
python air_mouse.py --download-model
```

The file is saved as `models/hand_landmarker.task`. If the download fails, the error message
contains a link so you can download it in your browser and place the file there yourself.

## 6. Try it safely (dry run)

```bash
python air_mouse.py --dry-run
```

This opens the camera preview and prints what *would* happen, **without moving your real mouse**.
macOS will ask for **Camera** permission the first time - click *OK*
(see [macos_permissions.md](macos_permissions.md)). Wave your hand and check that the green
landmarks follow it.

## 7. Run it for real

```bash
python air_mouse.py
```

On the first real run macOS also needs the **Accessibility** permission so AirTouch may control the
mouse. AirTouch detects the missing permission and explains what to do; the full walkthrough is in
[macos_permissions.md](macos_permissions.md).

To quit: click the AirTouch window and press **Q** or **ESC**, or press **Ctrl+C** in the Terminal.

## 8. Run the tests (optional, no webcam needed)

```bash
python -m unittest discover -s tests -v
```

If you prefer pytest:

```bash
pip install -r requirements-dev.txt
pytest
```

## 9. Optional: install as a command

```bash
pip install -e .
airtouch --dry-run
```

`-e` ("editable") means changes you make to the code take effect immediately.

## Updating

```bash
git pull
source venv/bin/activate
pip install -r requirements.txt
```

## Uninstalling

Delete the project folder. Nothing is installed anywhere else (the virtual environment lives inside it).
To revoke the permissions, remove your terminal app from the Camera and Accessibility lists in
System Settings > Privacy & Security.
