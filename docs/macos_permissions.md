# macOS permissions

macOS protects your camera and your mouse. AirTouch needs **two** permissions, and both are given to
the **app you launch AirTouch from** (Terminal, iTerm2, VS Code, PyCharm, ...), *not* to Python itself.

| Permission | Why AirTouch needs it | Where to grant it |
|------------|----------------------|--------------------|
| **Camera** | To see your hand | System Settings > Privacy & Security > **Camera** |
| **Accessibility** | To move the cursor, click and scroll | System Settings > Privacy & Security > **Accessibility** |

AirTouch never records or uploads video. See the Privacy section of the [README](../README.md).

## Camera permission

1. Run `python air_mouse.py --dry-run`.
2. macOS shows *"Terminal would like to access the camera"* - click **OK**.
3. If you clicked *Don't Allow* earlier, or no dialog appeared:
   1. Open **System Settings > Privacy & Security > Camera**.
   2. Switch **on** your terminal app (Terminal / iTerm / VS Code ...).
   3. Quit that app completely with **Cmd+Q** and open it again - the permission only applies to newly started apps.
4. Run AirTouch again.

Symptoms of a missing camera permission: AirTouch prints *"Could not open camera number 0"* or
*"The camera opened but did not deliver any pictures"*.

## Accessibility permission

1. Run `python air_mouse.py`.
2. AirTouch checks the permission. If it is missing, macOS shows a dialog with an
   **Open System Settings** button and AirTouch prints instructions, then exits.
3. In **System Settings > Privacy & Security > Accessibility**, switch **on** your terminal app.
   If it is not listed, click **+** and add it from the *Applications* folder
   (Terminal lives in *Applications > Utilities*).
4. Quit the terminal app completely (**Cmd+Q**), reopen it, `cd` back into the project,
   re-activate the environment (`source venv/bin/activate`) and start AirTouch again.

Symptom of a missing Accessibility permission *without* the check (for example when using
`--skip-permission-check`): the preview works and gestures are recognised, but **the cursor does not move**.

## Which app do I grant it to?

The app that *started* AirTouch:

* Started it from the **Terminal** app -> grant Terminal.
* Started it from **VS Code's built-in terminal** -> grant Visual Studio Code.
* Started it from **iTerm2** -> grant iTerm.

If you switch terminals later, grant the new one too.

## Resetting a stuck permission

If a permission looks enabled but does not work, remove your terminal app from the list with the **-** button,
add it again, and restart the app. As a last resort you can reset the Camera permission list from the Terminal:

```bash
tccutil reset Camera
```

(macOS will ask again the next time an app wants the camera.)

## Staying in control

* **Ctrl+C** in the Terminal always stops AirTouch (and releases any held mouse button).
* Click the AirTouch preview window and press **Q** or **ESC**.
* Close your fist to pause cursor control without quitting.
* `python air_mouse.py --dry-run` never touches the mouse.
