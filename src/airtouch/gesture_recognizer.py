"""Recognises hand gestures from hand landmarks.

This is the "brain" that turns 21 points into a meaning such as "the user is
pinching" or "the user made a fist".  It has two layers:

1. **Pose helpers** - small pure functions such as ``is_finger_extended`` and
   ``pinch_distance``.  They look at ONE frame and know nothing about time.
2. **GestureRecognizer** - classifies every frame using the helpers, then
   *debounces* the result: a new gesture must last a few frames before it is
   accepted, so a single bad frame cannot trigger a click.

Gesture priority (highest first).  The first rule that matches wins:

    1. no hand           -> NO_HAND
    2. fist              -> PAUSED
    3. thumb+index pinch -> LEFT_PINCH     (closest pinch wins if both match)
       thumb+middle pinch -> RIGHT_PINCH
    4. index+middle up, ring+pinky folded -> SCROLL
    5. anything else     -> MOVE

All distances are divided by the *palm size* (wrist to middle-finger knuckle),
so the thresholds work the same whether your hand is close to the camera or
far away.

HOW TO ADD A NEW GESTURE
    1. Add a member to the ``Gesture`` enum.
    2. Write a pose helper (e.g. ``is_thumbs_up``).
    3. Add one ``if`` for it in ``GestureRecognizer._analyse`` at the right
       priority.
    4. Teach ``CursorController`` what to do with it, and add a test.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Optional, Tuple

from .config import GestureConfig
from .landmarks import HandLandmarks, Landmark


class Gesture(Enum):
    """Every gesture AirTouch understands."""

    NO_HAND = "NO_HAND"
    PAUSED = "PAUSED"
    MOVE = "MOVE"
    LEFT_PINCH = "LEFT_PINCH"
    RIGHT_PINCH = "RIGHT_PINCH"
    SCROLL = "SCROLL"


class Finger(Enum):
    """The four fingers (the thumb is handled separately)."""

    INDEX = "index"
    MIDDLE = "middle"
    RING = "ring"
    PINKY = "pinky"


_FINGER_MCP: Dict[Finger, Landmark] = {
    Finger.INDEX: Landmark.INDEX_FINGER_MCP,
    Finger.MIDDLE: Landmark.MIDDLE_FINGER_MCP,
    Finger.RING: Landmark.RING_FINGER_MCP,
    Finger.PINKY: Landmark.PINKY_MCP,
}
_FINGER_PIP: Dict[Finger, Landmark] = {
    Finger.INDEX: Landmark.INDEX_FINGER_PIP,
    Finger.MIDDLE: Landmark.MIDDLE_FINGER_PIP,
    Finger.RING: Landmark.RING_FINGER_PIP,
    Finger.PINKY: Landmark.PINKY_PIP,
}
_FINGER_TIP: Dict[Finger, Landmark] = {
    Finger.INDEX: Landmark.INDEX_FINGER_TIP,
    Finger.MIDDLE: Landmark.MIDDLE_FINGER_TIP,
    Finger.RING: Landmark.RING_FINGER_TIP,
    Finger.PINKY: Landmark.PINKY_TIP,
}

# When both pinches are close, the other one must be at least this much closer
# (in palm sizes) before we switch to it.  Stops flickering between the two.
_PINCH_SWITCH_MARGIN = 0.08


# --------------------------------------------------------------------------
# Layer 1: pose helpers (one frame, no memory)
# --------------------------------------------------------------------------


def palm_size(hand: HandLandmarks) -> float:
    """Wrist-to-middle-knuckle distance.  Used to make distances size-independent."""
    return max(hand.distance(Landmark.WRIST, Landmark.MIDDLE_FINGER_MCP), 1e-6)


def finger_curl_ratio(hand: HandLandmarks, finger: Finger) -> float:
    """Fingertip-to-wrist distance divided by middle-joint-to-wrist distance.

    A straight finger has its tip much farther from the wrist than its middle
    joint (ratio well above 1).  A curled finger folds the tip back towards
    the palm (ratio below 1).  Because it only compares distances to the
    wrist, it works no matter how the hand is rotated.
    """
    tip = hand.distance(Landmark.WRIST, _FINGER_TIP[finger])
    pip = max(hand.distance(Landmark.WRIST, _FINGER_PIP[finger]), 1e-6)
    return tip / pip


def is_finger_extended(hand: HandLandmarks, finger: Finger, ratio: float = 1.1) -> bool:
    """True if the finger is straight enough to count as "extended"."""
    return finger_curl_ratio(hand, finger) > ratio


def finger_reach(hand: HandLandmarks, finger: Finger) -> float:
    """Distance from a fingertip to its own base knuckle, in palm sizes.

    Near zero for a tightly curled finger, around 1 for a straight one.
    """
    return hand.distance(_FINGER_TIP[finger], _FINGER_MCP[finger]) / palm_size(hand)


def pinch_distance(hand: HandLandmarks, finger: Finger) -> float:
    """Distance between the thumb tip and a fingertip, in palm sizes."""
    return hand.distance(Landmark.THUMB_TIP, _FINGER_TIP[finger]) / palm_size(hand)


def is_fist(hand: HandLandmarks, ratio: float = 1.1) -> bool:
    """True if all four fingers are folded (the pause gesture)."""
    return not any(is_finger_extended(hand, f, ratio) for f in Finger)


def is_scroll_pose(hand: HandLandmarks, ratio: float = 1.1) -> bool:
    """True for the "peace sign": index and middle up, ring and pinky folded."""
    return (
        is_finger_extended(hand, Finger.INDEX, ratio)
        and is_finger_extended(hand, Finger.MIDDLE, ratio)
        and not is_finger_extended(hand, Finger.RING, ratio)
        and not is_finger_extended(hand, Finger.PINKY, ratio)
    )


def scroll_anchor_y(hand: HandLandmarks) -> float:
    """Vertical position (0..1) used to measure scrolling: between the two fingertips."""
    return (
        hand.point(Landmark.INDEX_FINGER_TIP)[1] + hand.point(Landmark.MIDDLE_FINGER_TIP)[1]
    ) / 2.0


# --------------------------------------------------------------------------
# Layer 2: the recogniser (adds hysteresis and debouncing over time)
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class GestureResult:
    """What the recogniser decided for one frame."""

    gesture: Gesture                    # the stable, debounced gesture to act on
    raw_gesture: Gesture                # what this single frame looked like
    pinch_index: Optional[float] = None   # thumb-index distance (palm sizes), for debugging
    pinch_middle: Optional[float] = None  # thumb-middle distance (palm sizes), for debugging


class GestureRecognizer:
    """Turns a stream of hands into a stream of stable gestures."""

    def __init__(self, config: Optional[GestureConfig] = None) -> None:
        self._config = config or GestureConfig()
        self._active_pinch: Optional[Finger] = None
        self._stable = Gesture.NO_HAND
        self._candidate: Optional[Gesture] = None
        self._candidate_count = 0

    @property
    def stable_gesture(self) -> Gesture:
        return self._stable

    def reset(self) -> None:
        """Forget everything (used after the camera reconnects)."""
        self._active_pinch = None
        self._stable = Gesture.NO_HAND
        self._candidate = None
        self._candidate_count = 0

    def classify(self, hand: Optional[HandLandmarks]) -> Gesture:
        """Classify a single frame (no debouncing)."""
        return self._analyse(hand)[0]

    def update(self, hand: Optional[HandLandmarks]) -> GestureResult:
        """Process one frame and return the debounced gesture."""
        raw, d_index, d_middle = self._analyse(hand)
        stable = self._debounce(raw)
        return GestureResult(stable, raw, d_index, d_middle)

    # ------------------------------------------------------------ internals

    def _analyse(self, hand: Optional[HandLandmarks]) -> Tuple[Gesture, Optional[float], Optional[float]]:
        if hand is None:
            self._active_pinch = None
            return Gesture.NO_HAND, None, None

        ratio = self._config.finger_extended_ratio
        d_index = pinch_distance(hand, Finger.INDEX)
        d_middle = pinch_distance(hand, Finger.MIDDLE)

        # Priority 2: a fist always wins, so closing your hand is a reliable "stop".
        if is_fist(hand, ratio):
            self._active_pinch = None
            return Gesture.PAUSED, d_index, d_middle

        # Priority 3: pinches.
        pinch = self._update_pinch(hand, d_index, d_middle)
        if pinch is Finger.INDEX:
            return Gesture.LEFT_PINCH, d_index, d_middle
        if pinch is Finger.MIDDLE:
            return Gesture.RIGHT_PINCH, d_index, d_middle

        # Priority 4: scrolling.
        if is_scroll_pose(hand, ratio):
            return Gesture.SCROLL, d_index, d_middle

        # Priority 5: default - just move the cursor.
        return Gesture.MOVE, d_index, d_middle

    def _update_pinch(self, hand: HandLandmarks, d_index: float, d_middle: float) -> Optional[Finger]:
        """Decide which pinch (if any) is active, with hysteresis.

        Hysteresis means two different thresholds: it takes a *closer* pinch
        to start one than to keep one going.  Without it, a pinch right at the
        threshold would flicker on and off and cause repeated clicks.
        """
        cfg = self._config
        start_limit = cfg.pinch_threshold
        keep_limit = cfg.pinch_threshold * cfg.pinch_release_factor

        candidates: Dict[Finger, float] = {}
        for finger, distance in ((Finger.INDEX, d_index), (Finger.MIDDLE, d_middle)):
            limit = keep_limit if self._active_pinch is finger else start_limit
            # A tightly curled finger resting against the thumb is not a pinch.
            if distance < limit and finger_reach(hand, finger) >= cfg.pinch_min_reach:
                candidates[finger] = distance

        if not candidates:
            self._active_pinch = None
            return None

        best = min(candidates, key=candidates.get)
        current = self._active_pinch
        if current in candidates and best is not current:
            # Only switch pinches if the other one is clearly closer.
            if candidates[best] + _PINCH_SWITCH_MARGIN >= candidates[current]:
                best = current
        self._active_pinch = best
        return best

    def _debounce(self, raw: Gesture) -> Gesture:
        """Accept a new gesture only after it has lasted a few frames."""
        if raw is self._stable:
            self._candidate = None
            self._candidate_count = 0
            return self._stable

        if raw is self._candidate:
            self._candidate_count += 1
        else:
            self._candidate = raw
            self._candidate_count = 1

        needed = (
            self._config.hand_lost_frames
            if raw is Gesture.NO_HAND
            else self._config.confirm_frames
        )
        if self._candidate_count >= needed:
            self._stable = raw
            self._candidate = None
            self._candidate_count = 0
        return self._stable
