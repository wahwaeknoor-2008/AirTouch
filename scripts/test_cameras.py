"""Preview available camera indexes so the correct webcam can be selected."""

from __future__ import annotations

import platform
import time

import cv2


def main() -> int:
    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    max_index = 7
    found_any = False

    print("AirTouch camera diagnostic")
    print("Each camera preview stays open for up to 8 seconds.")
    print("Press N or SPACE to move to the next camera; Q or ESC to quit.")
    print("Look for the MacBook's built-in camera preview and note its index.\n")

    for index in range(max_index):
        capture = cv2.VideoCapture(index, backend)
        if not capture.isOpened():
            capture.release()
            print(f"Index {index}: could not open")
            continue

        capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        window_name = f"AirTouch camera test — index {index}"
        started = time.monotonic()
        frames_read = 0
        consecutive_failures = 0
        found_any = True

        print(f"Index {index}: opened. Check the preview window.")
        try:
            while time.monotonic() - started < 8:
                ok, frame = capture.read()
                if not ok or frame is None:
                    consecutive_failures += 1
                    if consecutive_failures >= 15:
                        print(f"Index {index}: stream stopped before a stable preview.")
                        break
                    cv2.waitKey(30)
                    continue

                consecutive_failures = 0
                frames_read += 1
                cv2.putText(
                    frame,
                    f"Camera index {index} | N/SPACE: next | Q: quit",
                    (12, 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2,
                    cv2.LINE_AA,
                )
                cv2.imshow(window_name, frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord("q"), ord("Q"), 27):
                    print(f"Index {index}: read {frames_read} frames.")
                    return 0
                if key in (ord("n"), ord("N"), 32):
                    break
        finally:
            capture.release()
            cv2.destroyWindow(window_name)

        print(f"Index {index}: read {frames_read} frames.")

    cv2.destroyAllWindows()
    if not found_any:
        print("\nNo camera indexes could be opened. Check macOS Camera permissions.")
        return 1

    print("\nDone. Use the index that showed the MacBook's built-in camera in config.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
