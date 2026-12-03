# macOS permissions

AirTouch uses the webcam for hand tracking and sends mouse events to your Mac. Webcam frames are processed locally by the application and are not saved by AirTouch.

## 1. Camera permission

1. Start AirTouch from Terminal or VS Code.
2. When macOS asks whether the app may access the camera, choose **Allow**.
3. If you previously denied access, open **System Settings → Privacy & Security → Camera**.
4. Enable camera access for the app that launches Python (for example, Terminal, iTerm, or Visual Studio Code).
5. Quit and reopen that app before trying again.

## 2. Accessibility permission for mouse control

macOS may require Accessibility permission before Python can control the pointer.

1. Open **System Settings → Privacy & Security → Accessibility**.
2. Enable the application that launches Python, usually Terminal, iTerm, or Visual Studio Code.
3. If the application is not listed, use the **+** control to add it from Applications.
4. Quit and reopen the terminal/editor, then start AirTouch again.

The exact permission entry can depend on how Python was installed and which application launched it. Do not grant permission to an unfamiliar executable. Only enable the application you intentionally use to run this project.

## 3. Accessibility troubleshooting

- Confirm the virtual environment is active before starting AirTouch.
- Run the program from the same terminal/editor that you enabled in Accessibility settings.
- Restart that terminal/editor after changing permissions.
- If permission controls are managed by an organization, contact the device administrator.

## 4. Stop immediately

Press **Q** or **Esc** while the AirTouch preview window is focused, or press **Ctrl+C** in Terminal. AirTouch releases a held left mouse button during normal shutdown and common error paths.
