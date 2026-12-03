from airtouch.gesture_recognizer import GestureRecognizer


def make_hand():
    """Create a synthetic upright open hand with 21 normalized landmarks."""
    points = [(0.5, 0.5, 0.0) for _ in range(21)]
    points[0] = (0.50, 0.90, 0.0)

    # Thumb (CMC, MCP, IP, tip)
    points[1] = (0.42, 0.72, 0.0)
    points[2] = (0.38, 0.65, 0.0)
    points[3] = (0.36, 0.59, 0.0)
    points[4] = (0.34, 0.54, 0.0)

    # Index
    points[5] = (0.44, 0.60, 0.0)
    points[6] = (0.44, 0.46, 0.0)
    points[7] = (0.44, 0.36, 0.0)
    points[8] = (0.44, 0.26, 0.0)

    # Middle
    points[9] = (0.50, 0.58, 0.0)
    points[10] = (0.50, 0.43, 0.0)
    points[11] = (0.50, 0.33, 0.0)
    points[12] = (0.50, 0.23, 0.0)

    # Ring
    points[13] = (0.56, 0.60, 0.0)
    points[14] = (0.56, 0.47, 0.0)
    points[15] = (0.56, 0.38, 0.0)
    points[16] = (0.56, 0.29, 0.0)

    # Pinky
    points[17] = (0.62, 0.63, 0.0)
    points[18] = (0.62, 0.52, 0.0)
    points[19] = (0.62, 0.44, 0.0)
    points[20] = (0.62, 0.36, 0.0)
    return points


def fold_finger(points, mcp, pip, tip):
    points[pip] = (points[mcp][0], points[mcp][1] - 0.035, 0.0)
    points[tip] = (points[mcp][0], points[mcp][1] - 0.015, 0.0)


def test_open_hand_defaults_to_cursor_movement():
    recognizer = GestureRecognizer()
    result = recognizer.process(make_hand())
    assert result.name == "MOVE"
    assert result.cursor_point == (0.44, 0.26)


def test_thumb_index_pinch_holds_left_button():
    points = make_hand()
    points[4] = points[8]
    result = GestureRecognizer().process(points)
    assert result.name == "LEFT CLICK / DRAG"
    assert result.left_down is True
    assert result.cursor_point == (0.44, 0.26)


def test_thumb_middle_pinch_triggers_one_right_click():
    points = make_hand()
    points[4] = points[12]
    points[4] = (points[4][0], points[4][1], points[4][2])
    recognizer = GestureRecognizer()
    first = recognizer.process(points)
    second = recognizer.process(points)
    assert first.name == "RIGHT CLICK"
    assert first.right_click is True
    assert first.cursor_point == (0.44, 0.26)
    assert second.right_click is False


def test_fist_pauses_control():
    points = make_hand()
    fold_finger(points, 5, 6, 8)
    fold_finger(points, 9, 10, 12)
    fold_finger(points, 13, 14, 16)
    fold_finger(points, 17, 18, 20)
    result = GestureRecognizer().process(points)
    assert result.name == "PAUSED"
    assert result.paused is True


def test_two_finger_scroll_mode():
    points = make_hand()
    fold_finger(points, 13, 14, 16)
    fold_finger(points, 17, 18, 20)
    recognizer = GestureRecognizer(scroll_sensitivity=1000, scroll_dead_zone=0.0001)
    first = recognizer.process(points)
    assert first.name == "SCROLL"

    # Move both extended fingertips upward (lower y); positive scroll is up.
    points[8] = (points[8][0], points[8][1] - 0.02, points[8][2])
    points[12] = (points[12][0], points[12][1] - 0.02, points[12][2])
    second = recognizer.process(points)
    assert second.name == "SCROLL"
    assert second.scroll_y > 0


def test_no_hand_resets_transient_gesture_state():
    recognizer = GestureRecognizer()
    assert recognizer.process(None).name == "NO HAND"
