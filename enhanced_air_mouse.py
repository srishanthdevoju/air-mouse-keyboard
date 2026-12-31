"""
AirType Enhanced — Air Mouse with Multi-Monitor Support
Advanced cursor control with gestures, edge handling, and precision modes.
"""

import time
import pyautogui
import math
from typing import Optional, Tuple, List, Dict
from dataclasses import dataclass
from enum import Enum
import enhanced_config as cfg


class MouseMode(Enum):
    NORMAL = "normal"
    PRECISE = "precise"
    GAMING = "gaming"
    EDGE_SCROLL = "edge_scroll"


@dataclass
class MonitorInfo:
    """Information about a monitor."""
    x: int
    y: int
    width: int
    height: int
    index: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height

    def contains(self, x: int, y: int) -> bool:
        return self.x <= x < self.right and self.y <= y < self.bottom


class EnhancedAirMouse:
    """Advanced mouse controller with multi-monitor support and gestures."""

    def __init__(self):
        # Configure pyautogui
        pyautogui.FAILSAFE = cfg.PYAUTOGUI_FAILSAFE
        pyautogui.PAUSE = cfg.PYAUTOGUI_PAUSE

        # Screen info
        self._update_monitor_info()
        self._current_monitor_index = 0

        # Smoothed cursor position
        self._smooth_x = self.screen_w / 2
        self._smooth_y = self.screen_h / 2

        # Debounce timestamps
        self._last_left_click = 0.0
        self._last_right_click = 0.0
        self._last_middle_click = 0.0
        self._last_double_click = 0.0

        # Drag state
        self._dragging = False
        self._drag_start_pos = (0, 0)

        # Mode
        self._mode = MouseMode.NORMAL
        self._precision_mode = False

        # Edge scroll
        self._edge_scroll_active = False
        self._edge_scroll_direction = (0, 0)

        # Gesture state
        self._pinch_zoom_active = False
        self._initial_zoom_distance = 0.0

        # Click-and-hold for drag
        self._click_hold_start = 0.0
        self._click_hold_threshold = 0.3  # seconds

        # Swipe detection
        self._swipe_start_pos = None
        self._swipe_start_time = 0.0

        # Scroll accumulator for smooth scrolling
        self._scroll_accumulator = 0.0

    def _update_monitor_info(self):
        """Update monitor information."""
        # Get all monitors using pyautogui (limited) or fallback to primary
        try:
            # Try to get monitor info - pyautogui only gives primary
            self.screen_w, self.screen_h = pyautogui.size()
            self.monitors = [MonitorInfo(0, 0, self.screen_w, self.screen_h, 0)]
        except:
            self.screen_w, self.screen_h = 1920, 1080
            self.monitors = [MonitorInfo(0, 0, self.screen_w, self.screen_h, 0)]

        # Try to get multi-monitor info on Windows
        if cfg.MULTI_MONITOR_SUPPORT:
            self._detect_monitors_windows()

    def _detect_monitors_windows(self):
        """Detect monitors on Windows using ctypes."""
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32

            # EnumDisplayMonitors callback
            monitors = []

            def callback(hMonitor, hdcMonitor, lprcMonitor, dwData):
                rct = ctypes.cast(lprcMonitor, ctypes.POINTER(wintypes.RECT)).contents
                monitors.append(MonitorInfo(
                    x=rct.left,
                    y=rct.top,
                    width=rct.right - rct.left,
                    height=rct.bottom - rct.top,
                    index=len(monitors)
                ))
                return True

            MONITORENUMPROC = ctypes.WINFUNCTYPE(
                ctypes.c_bool,
                wintypes.HMONITOR,
                wintypes.HDC,
                ctypes.POINTER(wintypes.RECT),
                wintypes.LPARAM
            )

            user32.EnumDisplayMonitors(None, None, MONITORENUMPROC(callback), 0)

            if monitors:
                self.monitors = monitors
                # Calculate total bounds
                min_x = min(m.x for m in monitors)
                min_y = min(m.y for m in monitors)
                max_x = max(m.right for m in monitors)
                max_y = max(m.bottom for m in monitors)
                self.screen_w = max_x - min_x
                self.screen_h = max_y - min_y
                # Offset all monitors to be relative to total bounds
                for m in self.monitors:
                    m.x -= min_x
                    m.y -= min_y
        except Exception as e:
            print(f"[AirMouse] Multi-monitor detection failed: {e}")

    def get_current_monitor(self) -> MonitorInfo:
        """Get the monitor containing the current cursor position."""
        try:
            x, y = pyautogui.position()
            for m in self.monitors:
                if m.contains(x, y):
                    return m
        except:
            pass
        return self.monitors[0] if self.monitors else MonitorInfo(0, 0, self.screen_w, self.screen_h, 0)

    def set_mode(self, mode: MouseMode):
        """Set the mouse mode."""
        self._mode = mode
        self._precision_mode = (mode == MouseMode.PRECISE)

    def toggle_precision_mode(self):
        """Toggle precision mode."""
        self._precision_mode = not self._precision_mode
        if self._precision_mode:
            self.set_mode(MouseMode.PRECISE)
        else:
            self.set_mode(MouseMode.NORMAL)
        print(f"[AirMouse] Precision mode: {'ON' if self._precision_mode else 'OFF'}")

    # ── Cursor movement ─────────────────────────────────

    def move(self, norm_x: float, norm_y: float, hand_label: str = "Right"):
        """Move cursor to position derived from normalised hand coordinates."""
        # Map normalised coords to screen coords
        target_x = norm_x * self.screen_w
        target_y = norm_y * self.screen_h

        # Apply calibration if available
        # target_x, target_y = self.apply_calibration(target_x, target_y)

        # Exponential smoothing
        alpha = cfg.SMOOTHING_PRECISE if self._precision_mode else cfg.SMOOTHING
        self._smooth_x = alpha * target_x + (1 - alpha) * self._smooth_x
        self._smooth_y = alpha * target_y + (1 - alpha) * self._smooth_y

        # Clamp to screen bounds
        sx = max(0, min(self.screen_w - 1, int(self._smooth_x)))
        sy = max(0, min(self.screen_h - 1, int(self._smooth_y)))

        # Handle edge scroll
        if cfg.MULTI_MONITOR_SUPPORT and self._check_edge_scroll(sx, sy):
            self._handle_edge_scroll(sx, sy)
            return

        # Move cursor
        pyautogui.moveTo(sx, sy, _pause=False)

        # Update current monitor
        self._update_current_monitor(sx, sy)

    def _check_edge_scroll(self, x: int, y: int) -> bool:
        """Check if cursor is at screen edge for edge scrolling."""
        margin = cfg.EDGE_SCROLL_MARGIN
        at_left = x <= margin
        at_right = x >= self.screen_w - margin
        at_top = y <= margin
        at_bottom = y >= self.screen_h - margin

        if at_left or at_right or at_top or at_bottom:
            if not self._edge_scroll_active:
                self._edge_scroll_active = True
                self._edge_scroll_direction = (
                    -1 if at_left else (1 if at_right else 0),
                    -1 if at_top else (1 if at_bottom else 0)
                )
            return True

        self._edge_scroll_active = False
        return False

    def _handle_edge_scroll(self, x: int, y: int):
        """Handle edge scrolling (move viewport or scroll)."""
        dx, dy = self._edge_scroll_direction
        speed = cfg.EDGE_SCROLL_SPEED / 30.0  # Per frame at 30fps

        # For now, scroll the active window
        if dy != 0:
            pyautogui.scroll(int(dy * speed * 10), _pause=False)
        if dx != 0:
            pyautogui.hscroll(int(dx * speed * 10), _pause=False)

    def _update_current_monitor(self, x: int, y: int):
        """Update current monitor index based on cursor position."""
        for i, m in enumerate(self.monitors):
            if m.contains(x, y):
                self._current_monitor_index = i
                break

    def move_to_monitor(self, monitor_index: int):
        """Move cursor to center of specified monitor."""
        if 0 <= monitor_index < len(self.monitors):
            m = self.monitors[monitor_index]
            cx = m.x + m.width // 2
            cy = m.y + m.height // 2
            self._smooth_x = cx
            self._smooth_y = cy
            pyautogui.moveTo(cx, cy, _pause=False)
            self._current_monitor_index = monitor_index

    def wrap_to_next_monitor(self, direction: str = "right"):
        """Wrap cursor to next monitor."""
        if not cfg.MONITOR_EDGE_WRAP or len(self.monitors) <= 1:
            return

        current = self.get_current_monitor()
        current_idx = self.monitors.index(current)

        if direction == "right":
            next_idx = (current_idx + 1) % len(self.monitors)
        elif direction == "left":
            next_idx = (current_idx - 1) % len(self.monitors)
        elif direction == "up":
            # Find monitor above
            next_idx = self._find_monitor_relative(current, 0, -1)
        elif direction == "down":
            next_idx = self._find_monitor_relative(current, 0, 1)
        else:
            return

        if next_idx is not None and next_idx != current_idx:
            self.move_to_monitor(next_idx)

    def _find_monitor_relative(self, current: MonitorInfo, dx: int, dy: int) -> Optional[int]:
        """Find monitor in relative direction."""
        best = None
        best_dist = float('inf')
        cx, cy = current.x + current.width // 2, current.y + current.height // 2

        for i, m in enumerate(self.monitors):
            if m == current:
                continue
            mx, my = m.x + m.width // 2, m.y + m.height // 2
            dist = math.hypot(mx - cx, my - cy)
            if dx > 0 and mx > cx and dist < best_dist:
                best_dist = dist
                best = i
            elif dx < 0 and mx < cx and dist < best_dist:
                best_dist = dist
                best = i
            elif dy > 0 and my > cy and dist < best_dist:
                best_dist = dist
                best = i
            elif dy < 0 and my < cy and dist < best_dist:
                best_dist = dist
                best = i

        return best

    # ── Click actions ───────────────────────────────────

    def left_click(self, double_click: bool = False) -> bool:
        """Debounced left click with double-click support."""
        now = time.time()

        if double_click:
            if now - self._last_double_click < cfg.DOUBLE_CLICK_WINDOW:
                pyautogui.doubleClick(_pause=False)
                self._last_double_click = now
                return True
            self._last_double_click = now
            # Fall through to single click

        if now - self._last_left_click < cfg.CLICK_DEBOUNCE_S:
            return False

        self._last_left_click = now
        pyautogui.click(_pause=False)
        return True

    def right_click(self) -> bool:
        """Debounced right click."""
        now = time.time()
        if now - self._last_right_click < cfg.CLICK_DEBOUNCE_S:
            return False
        self._last_right_click = now
        pyautogui.click(button="right", _pause=False)
        return True

    def middle_click(self) -> bool:
        """Debounced middle click."""
        now = time.time()
        if now - self._last_middle_click < cfg.CLICK_DEBOUNCE_S:
            return False
        self._last_middle_click = now
        pyautogui.click(button="middle", _pause=False)
        return True

    def start_click_hold(self):
        """Start tracking a click hold for drag."""
        self._click_hold_start = time.time()

    def check_click_hold(self) -> bool:
        """Check if click has been held long enough for drag."""
        return time.time() - self._click_hold_start > self._click_hold_threshold

    # ── Drag ────────────────────────────────────────────

    def start_drag(self):
        """Begin a drag operation."""
        if not self._dragging:
            x, y = pyautogui.position()
            self._drag_start_pos = (x, y)
            pyautogui.mouseDown(_pause=False)
            self._dragging = True

    def stop_drag(self):
        """End a drag operation."""
        if self._dragging:
            pyautogui.mouseUp(_pause=False)
            self._dragging = False

    def drag_to(self, norm_x: float, norm_y: float):
        """Drag to a new position (while dragging)."""
        if self._dragging:
            target_x = norm_x * self.screen_w
            target_y = norm_y * self.screen_h
            alpha = cfg.SMOOTHING_PRECISE if self._precision_mode else cfg.SMOOTHING
            self._smooth_x = alpha * target_x + (1 - alpha) * self._smooth_x
            self._smooth_y = alpha * target_y + (1 - alpha) * self._smooth_y

            sx = max(0, min(self.screen_w - 1, int(self._smooth_x)))
            sy = max(0, min(self.screen_h - 1, int(self._smooth_y)))
            pyautogui.moveTo(sx, sy, _pause=False)

    @property
    def is_dragging(self) -> bool:
        return self._dragging

    # ── Scroll ──────────────────────────────────────────

    def scroll(self, delta: float, horizontal: bool = False):
        """Scroll based on hand movement delta."""
        # Accumulate for smooth scrolling
        self._scroll_accumulator += delta * cfg.SCROLL_SENSITIVITY * -100

        # Apply accumulated scroll in chunks
        ticks = int(self._scroll_accumulator)
        if ticks != 0:
            self._scroll_accumulator -= ticks
            if horizontal:
                pyautogui.hscroll(ticks, _pause=False)
            else:
                pyautogui.scroll(ticks, _pause=False)

    def scroll_wheel(self, clicks: int, horizontal: bool = False):
        """Direct scroll wheel input."""
        if horizontal:
            pyautogui.hscroll(clicks, _pause=False)
        else:
            pyautogui.scroll(clicks, _pause=False)

    # ── Pinch Zoom ──────────────────────────────────────

    def start_pinch_zoom(self, distance: float):
        """Start pinch zoom gesture."""
        self._pinch_zoom_active = True
        self._initial_zoom_distance = distance

    def update_pinch_zoom(self, distance: float):
        """Update pinch zoom - returns zoom delta."""
        if not self._pinch_zoom_active:
            return 0.0

        delta = (distance - self._initial_zoom_distance) * cfg.ZOOM_SENSITIVITY
        self._initial_zoom_distance = distance
        return delta

    def stop_pinch_zoom(self):
        """Stop pinch zoom gesture."""
        self._pinch_zoom_active = False

    def apply_zoom(self, zoom_delta: float):
        """Apply zoom (Ctrl+scroll on Windows)."""
        if abs(zoom_delta) > 0.01:
            # Simulate Ctrl+scroll for zoom
            pyautogui.keyDown('ctrl')
            pyautogui.scroll(int(zoom_delta * 10), _pause=False)
            pyautogui.keyUp('ctrl')

    # ── Rotation ────────────────────────────────────────

    def rotate(self, angle_delta: float):
        """Handle rotation gesture (e.g., for rotating images)."""
        # Could send Ctrl+Alt+arrow keys or custom shortcuts
        if abs(angle_delta) > cfg.ROTATE_THRESHOLD:
            # For now, map to horizontal scroll (for timeline scrubbing)
            pyautogui.hscroll(int(angle_delta * 50), _pause=False)

    # ── Swipe Gestures ──────────────────────────────────

    def start_swipe(self, x: float, y: float):
        """Start swipe tracking."""
        self._swipe_start_pos = (x, y)
        self._swipe_start_time = time.time()

    def update_swipe(self, x: float, y: float) -> Optional[str]:
        """Update swipe - returns direction if swipe completed."""
        if self._swipe_start_pos is None:
            return None

        dx = x - self._swipe_start_pos[0]
        dy = y - self._swipe_start_pos[1]
        distance = math.hypot(dx, dy)
        elapsed = time.time() - self._swipe_start_time

        if distance > cfg.SWIPE_THRESHOLD and elapsed < 1.0:
            velocity = distance / elapsed
            if velocity > cfg.SWIPE_VELOCITY_THRESHOLD:
                self._swipe_start_pos = None
                if abs(dx) > abs(dy):
                    return "left" if dx < 0 else "right"
                else:
                    return "up" if dy < 0 else "down"

        return None

    def cancel_swipe(self):
        """Cancel swipe tracking."""
        self._swipe_start_pos = None

    # ── Advanced Actions ────────────────────────────────

    def show_desktop(self):
        """Show desktop (Win+D)."""
        pyautogui.hotkey('win', 'd')

    def task_view(self):
        """Open Task View (Win+Tab)."""
        pyautogui.hotkey('win', 'tab')

    def app_switcher(self):
        """Open App Switcher (Alt+Tab)."""
        pyautogui.hotkey('alt', 'tab')

    def snap_window(self, direction: str):
        """Snap window (Win+Arrow)."""
        arrows = {'left': 'left', 'right': 'right', 'up': 'up', 'down': 'down'}
        if direction in arrows:
            pyautogui.hotkey('win', arrows[direction])

    def virtual_desktop_switch(self, direction: str):
        """Switch virtual desktop (Win+Ctrl+Left/Right)."""
        if direction == 'left':
            pyautogui.hotkey('win', 'ctrl', 'left')
        elif direction == 'right':
            pyautogui.hotkey('win', 'ctrl', 'right')

    def screenshot(self):
        """Take screenshot (Win+Shift+S)."""
        pyautogui.hotkey('win', 'shift', 's')

    def copy(self):
        """Copy (Ctrl+C)."""
        pyautogui.hotkey('ctrl', 'c')

    def paste(self):
        """Paste (Ctrl+V)."""
        pyautogui.hotkey('ctrl', 'v')

    def undo(self):
        """Undo (Ctrl+Z)."""
        pyautogui.hotkey('ctrl', 'z')

    def redo(self):
        """Redo (Ctrl+Y)."""
        pyautogui.hotkey('ctrl', 'y')

    def select_all(self):
        """Select all (Ctrl+A)."""
        pyautogui.hotkey('ctrl', 'a')

    # ── Macro Support ───────────────────────────────────

    def execute_macro(self, actions: List[Dict]):
        """Execute a recorded macro."""
        for action in actions:
            action_type = action.get('type')
            delay = action.get('delay', 0)

            if delay > 0:
                time.sleep(delay)

            if action_type == 'move':
                self.move(action['x'], action['y'])
            elif action_type == 'click':
                self.left_click()
            elif action_type == 'right_click':
                self.right_click()
            elif action_type == 'drag_start':
                self.start_drag()
            elif action_type == 'drag_end':
                self.stop_drag()
            elif action_type == 'scroll':
                self.scroll(action['delta'])
            elif action_type == 'key':
                pyautogui.press(action['key'])
            elif action_type == 'hotkey':
                pyautogui.hotkey(*action['keys'])

    # ── Utility ─────────────────────────────────────────

    def get_position(self) -> Tuple[int, int]:
        """Get current cursor position."""
        return pyautogui.position()

    def set_position(self, x: int, y: int):
        """Set cursor position directly."""
        self._smooth_x = x
        self._smooth_y = y
        pyautogui.moveTo(x, y, _pause=False)

    def reset_smoothing(self):
        """Reset smoothing to current cursor position."""
        x, y = pyautogui.position()
        self._smooth_x = x
        self._smooth_y = y