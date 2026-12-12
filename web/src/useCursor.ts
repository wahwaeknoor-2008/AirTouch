import { useCallback, useRef, useState } from "react";
import type { Position } from "./useTracking";

export function useCursor(send: (position: Position | null) => void) {
  const field = useRef<HTMLDivElement>(null);
  const target = useRef<HTMLButtonElement>(null);
  const cursor = useRef<HTMLSpanElement>(null);
  const pressed = useRef(false);
  const [count, setCount] = useState(0);

  const move = useCallback((position: Position | null) => {
    send(position);
    const marker = cursor.current;
    const click = position?.pinched && !pressed.current;
    pressed.current = !!position?.pinched;
    if (!marker) return;
    marker.hidden = !position;
    if (!position) return;

    // Keep frame-by-frame coordinates out of React's render cycle.
    const { x, y, pinched } = position;
    marker.style.left = x * 100 + "%";
    marker.style.top = y * 100 + "%";
    marker.classList.toggle("pressed", pinched);
    if (click && field.current && target.current && !target.current.closest("[inert]")) {
      const area = field.current.getBoundingClientRect();
      const button = target.current.getBoundingClientRect();
      const px = area.left + x * area.width;
      const py = area.top + y * area.height;
      if (px >= button.left && px <= button.right && py >= button.top && py <= button.bottom) {
        target.current.click();
      }
    }
  }, [send]);

  return { field, target, cursor, count, setCount, move };
}
