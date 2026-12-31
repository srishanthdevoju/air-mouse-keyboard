"""
AirType — Air Mouse
Controls the OS mouse cursor using hand tracking data.
"""

import time
import pyautogui
import config as cfg


# Configure pyautogui
pyautogui.FAILSAFE = cfg.PYAUTOGUI_FAILSAFE
pyautogui.PAUSE = cfg.PYAUTOGUI_PAUSE


class AirMouse:
    """Maps hand position to mouse cursor with smoothing and gestures."""

    def __init__(self):
        self.screen_w, self.screen_h = pyautogui.size()
        # Smoothed cursor position
        self._smooth_x = self.screen_w / 2
        self._smooth_y = self.screen_h / 2
        # Debounce timestamps
        self._last_left_click = 0.0
        self._last_right_click = 0.0
        # Drag state
        self._dragging = False

    # ── Cursor movement ─────────────────────────────────

    def move(self, norm_x, norm_y):
        """Move cursor to position derived from normalised hand coordinates.

        norm_x, norm_y are in 0-1 range from MediaPipe (already mirrored).
        Applies exponential smoothing for stability.
        """
        # Map normalised coords to screen coords
        # Webcam x is already flipped (frame is mirrored in main), so invert x
        target_x = norm_x * self.screen_w
        target_y = norm_y * self.screen_h

        # Exponential smoothing
        alpha = cfg.SMOOTHING
        self._smooth_x = alpha * target_x + (1 - alpha) * self._smooth_x
        self._smooth_y = alpha * target_y + (1 - alpha) * self._smooth_y

        # Clamp to screen bounds (avoid edge corner issues)
        sx = max(2, min(self.screen_w - 3, int(self._smooth_x)))
        sy = max(2, min(self.screen_h - 3, int(self._smooth_y)))

        pyautogui.moveTo(sx, sy, _pause=False)

    # ── Click actions ───────────────────────────────────

    def left_click(self):
        """Debounced left click."""
        now = time.time()
        if now - self._last_left_click < cfg.CLICK_DEBOUNCE_S:
            return False
        self._last_left_click = now
        pyautogui.click(_pause=False)
        return True

    def right_click(self):
        """Debounced right click."""
        now = time.time()
        if now - self._last_right_click < cfg.CLICK_DEBOUNCE_S:
            return False
        self._last_right_click = now
        pyautogui.click(button="right", _pause=False)
        return True

    # ── Drag ────────────────────────────────────────────

    def start_drag(self):
        """Begin a drag operation."""
        if not self._dragging:
            pyautogui.mouseDown(_pause=False)
            self._dragging = True

    def stop_drag(self):
        """End a drag operation."""
        if self._dragging:
            pyautogui.mouseUp(_pause=False)
            self._dragging = False

    @property
    def is_dragging(self):
        return self._dragging

    # ── Scroll ──────────────────────────────────────────

    def scroll(self, delta):
        """Scroll based on hand movement delta.

        delta > 0 means hand moved down → scroll down.
        delta < 0 means hand moved up → scroll up.
        """
        ticks = int(delta * cfg.SCROLL_SENSITIVITY * -100)  # Invert for natural scroll
        if ticks != 0:
            pyautogui.scroll(ticks, _pause=False)
