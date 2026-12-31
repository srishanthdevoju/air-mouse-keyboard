"""
AirType — Virtual Keyboard
Renders an on-screen QWERTY keyboard and detects hover / pinch-to-type.
"""

import time
import cv2
import pyautogui
import config as cfg


# Keyboard layout — each row is a list of (label, width_multiplier) tuples
ROWS = [
    [("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1),
     ("6", 1), ("7", 1), ("8", 1), ("9", 1), ("0", 1)],
    [("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1),
     ("Y", 1), ("U", 1), ("I", 1), ("O", 1), ("P", 1)],
    [("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1),
     ("H", 1), ("J", 1), ("K", 1), ("L", 1)],
    [("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1),
     ("N", 1), ("M", 1)],
    [("Shift", 2), ("Space", 4), ("Bksp", 1.5), ("Enter", 1.5), ("Caps", 1.5)],
]


class VirtualKeyboard:
    """On-screen QWERTY keyboard with hover detection and typing."""

    def __init__(self, frame_w, frame_h):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.shift_active = False
        self.caps_active = False
        self._last_type_time = 0.0
        self._hovered_key = None

        # Pre-compute key rectangles: list of (label, x1, y1, x2, y2)
        self.keys = []
        self._build_layout()

    def _build_layout(self):
        """Compute bounding rectangles for every key."""
        kw = cfg.KEY_W
        kh = cfg.KEY_H
        margin = cfg.KEY_MARGIN
        total_rows = len(ROWS)
        # Keyboard starts from the bottom of the frame
        kb_height = total_rows * (kh + margin) + cfg.KB_BOTTOM_MARGIN
        start_y = self.frame_h - kb_height

        self.keys.clear()
        for row_idx, row in enumerate(ROWS):
            # Calculate total row width to centre it
            row_width = sum(w * kw + margin for _, w in row) - margin
            x_offset = int((self.frame_w - row_width) // 2)
            y = int(start_y + row_idx * (kh + margin))

            for label, w_mult in row:
                w = int(w_mult * kw)
                x1 = int(x_offset)
                y1 = int(y)
                x2 = int(x1 + w)
                y2 = int(y1 + kh)
                self.keys.append((label, x1, y1, x2, y2))
                x_offset = x2 + margin

    # ── Drawing ─────────────────────────────────────────

    def draw(self, frame):
        """Render the keyboard on the frame."""
        overlay = frame.copy()
        for label, x1, y1, x2, y2 in self.keys:
            # Determine key colour
            if label == self._hovered_key:
                bg = cfg.COLOR_KEY_HOVER
            elif (label == "Shift" and self.shift_active) or \
                 (label == "Caps" and self.caps_active):
                bg = cfg.COLOR_KEY_ACTIVE
            else:
                bg = cfg.COLOR_KEY_BG

            # Draw filled rectangle
            cv2.rectangle(overlay, (x1, y1), (x2, y2), bg, cv2.FILLED)
            # Draw border
            cv2.rectangle(overlay, (x1, y1), (x2, y2), cfg.COLOR_KEY_BORDER, 1)

            # Draw label text
            display_label = self._display_label(label)
            font_scale = 0.5 if len(display_label) > 1 else 0.6
            text_size = cv2.getTextSize(display_label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1)[0]
            tx = x1 + (x2 - x1 - text_size[0]) // 2
            ty = y1 + (y2 - y1 + text_size[1]) // 2
            cv2.putText(overlay, display_label, (tx, ty),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale, cfg.COLOR_KEY_TEXT, 1)

        # Blend overlay (semi-transparent)
        cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    def _display_label(self, label):
        """Return the label to display, considering shift/caps state."""
        if len(label) == 1 and label.isalpha():
            if self.shift_active or self.caps_active:
                return label.upper()
            return label.lower()
        return label

    # ── Hover detection ─────────────────────────────────

    def get_hovered_key(self, x, y):
        """Return the key label at pixel position (x, y), or None."""
        for label, x1, y1, x2, y2 in self.keys:
            if x1 <= x <= x2 and y1 <= y <= y2:
                self._hovered_key = label
                return label
        self._hovered_key = None
        return None

    def clear_hover(self):
        """Clear the currently hovered key."""
        self._hovered_key = None

    # ── Typing ──────────────────────────────────────────

    def type_key(self, label):
        """Type the given key with debounce. Returns True if a key was typed."""
        now = time.time()
        if now - self._last_type_time < cfg.TYPE_DEBOUNCE_S:
            return False
        self._last_type_time = now

        if label == "Space":
            pyautogui.press("space")
        elif label == "Bksp":
            pyautogui.press("backspace")
        elif label == "Enter":
            pyautogui.press("enter")
        elif label == "Shift":
            self.shift_active = not self.shift_active
            return True
        elif label == "Caps":
            self.caps_active = not self.caps_active
            return True
        elif len(label) == 1:
            char = label.upper() if (self.shift_active or self.caps_active) else label.lower()
            pyautogui.write(char, interval=0)
            # Shift is one-shot: deactivate after typing
            if self.shift_active:
                self.shift_active = False
        else:
            return False

        return True
