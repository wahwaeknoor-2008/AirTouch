"""OpenCV drawing helpers for the AirTouch camera preview."""

from __future__ import annotations

import cv2

HAND_CONNECTIONS = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
)


def draw_hand(frame, landmarks) -> None:
    if landmarks is None:
        return
    height, width = frame.shape[:2]
    points = [(int(x * width), int(y * height)) for x, y, _ in landmarks]
    for start, end in HAND_CONNECTIONS:
        cv2.line(frame, points[start], points[end], (70, 220, 130), 2, cv2.LINE_AA)
    for point in points:
        cv2.circle(frame, point, 4, (40, 180, 255), -1, cv2.LINE_AA)
    cv2.circle(frame, points[8], 9, (255, 255, 0), -1, cv2.LINE_AA)


def draw_status(
    frame, status: str, fps: float, mirror_view: bool,
    margin_ratio_x: float = 0.12, margin_ratio_y: float = 0.12,
) -> None:
    height, width = frame.shape[:2]
    margin_x = int(width * margin_ratio_x)
    margin_y = int(height * margin_ratio_y)
    cv2.rectangle(
        frame,
        (margin_x, margin_y),
        (width - margin_x, height - margin_y),
        (180, 180, 180),
        1,
    )
    cv2.rectangle(frame, (0, 0), (width, 76), (20, 25, 32), -1)
    cv2.putText(frame, f"AirTouch  |  {status}", (18, 31), cv2.FONT_HERSHEY_SIMPLEX,
                0.75, (245, 245, 245), 2, cv2.LINE_AA)
    cv2.putText(frame, f"{fps:.0f} FPS", (18, 59), cv2.FONT_HERSHEY_SIMPLEX,
                0.48, (170, 210, 220), 1, cv2.LINE_AA)
    hint = "Q / ESC: quit   SPACE: pause/resume   |   Thumb + index: click/drag"
    cv2.putText(frame, hint, (18, height - 18), cv2.FONT_HERSHEY_SIMPLEX,
                0.43, (245, 245, 245), 1, cv2.LINE_AA)
