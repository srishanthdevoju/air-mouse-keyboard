"""
AirType Enhanced — Virtual Keyboard with Extended Layouts
Multi-layer keyboard with symbols, numpad, macros, and customization.
"""

import time
import cv2
import pyautogui
import json
import os
from typing import List, Tuple, Optional, Dict, Any
from dataclasses import dataclass, field
from enum import Enum
import enhanced_config as cfg


class KeyboardLayer(Enum):
    MAIN = "main"
    SYMBOLS = "symbols"
    NUMPAD = "numpad"
    FUNCTION = "function"
    MACROS = "macros"
    EMOJI = "emoji"


@dataclass
class Key:
    """Represents a single key on the keyboard."""
    label: str
    display_label: str
    x1: int
    y1: int
    x2: int
    y2: int
    width_mult: float = 1.0
    action: Optional[str] = None  # Special action identifier
    layer_switch: Optional[KeyboardLayer] = None  # Switch to layer on press
    long_press_action: Optional[str] = None  # Action on long press
    macros: Dict[str, List[Dict]] = field(default_factory=dict)  # Macro sequences


class KeyboardLayout:
    """Defines a keyboard layout with rows of keys."""

    def __init__(self, name: str, rows: List[List[Tuple[str, float]]], key_map: Dict[str, Dict] = None):
        self.name = name
        self.rows = rows
        self.key_map = key_map or {}

    def get_key_info(self, label: str) -> Dict:
        """Get additional info for a key."""
        return self.key_map.get(label, {})


# ── Default Layouts ─────────────────────────────────────

MAIN_LAYOUT = KeyboardLayout("main", [
    [("Esc", 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1)],
    [("~`", 1), ("1!", 1), ("2@", 1), ("3#", 1), ("4$", 1), ("5%", 1), ("6^", 1), ("7&", 1), ("8*", 1), ("9(", 1), ("0)", 1), ("-_", 1), ("=+", 1), ("Bksp", 1.5)],
    [("Tab", 1.5), ("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1), ("Y", 1), ("U", 1), ("I", 1), ("O", 1), ("P", 1), ("[{", 1), ("]}", 1), ("\\|", 1.2)],
    [("Caps", 1.8), ("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1), ("H", 1), ("J", 1), ("K", 1), ("L", 1), (";:", 1), ("'\"", 1), ("Enter", 1.8)],
    [("Shift", 2.2), ("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1), ("N", 1), ("M", 1), (",<", 1), (".>", 1), ("/?", 1), ("Shift", 2.2)],
    [("Ctrl", 1.3), ("Win", 1.3), ("Alt", 1.3), ("Space", 6), ("AltGr", 1.3), ("Menu", 1.3), ("Ctrl", 1.3)],
], {
    "Esc": {"action": "escape"},
    "Bksp": {"action": "backspace"},
    "Tab": {"action": "tab"},
    "Caps": {"action": "caps_lock"},
    "Enter": {"action": "enter"},
    "Shift": {"action": "shift"},
    "Ctrl": {"action": "ctrl"},
    "Win": {"action": "win"},
    "Alt": {"action": "alt"},
    "AltGr": {"action": "altgr", "layer_switch": KeyboardLayer.SYMBOLS},
    "Menu": {"action": "menu"},
    "Space": {"action": "space"},
    "F1": {"action": "f1"}, "F2": {"action": "f2"}, "F3": {"action": "f3"}, "F4": {"action": "f4"},
    "F5": {"action": "f5"}, "F6": {"action": "f6"}, "F7": {"action": "f7"}, "F8": {"action": "f8"},
    "F9": {"action": "f9"}, "F10": {"action": "f10"}, "F11": {"action": "f11"}, "F12": {"action": "f12"},
})

SYMBOLS_LAYOUT = KeyboardLayout("symbols", [
    [("Esc", 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1)],
    [("`", 1), ("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1), ("6", 1), ("7", 1), ("8", 1), ("9", 1), ("0", 1), ("-", 1), ("=", 1), ("Bksp", 1.5)],
    [("Tab", 1.5), ("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1), ("Y", 1), ("U", 1), ("I", 1), ("O", 1), ("P", 1), ("[", 1), ("]", 1), ("\\", 1.2)],
    [("Caps", 1.8), ("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1), ("H", 1), ("J", 1), ("K", 1), ("L", 1), (";", 1), ("'", 1), ("Enter", 1.8)],
    [("Shift", 2.2), ("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1), ("N", 1), ("M", 1), (",", 1), (".", 1), ("/", 1), ("Shift", 2.2)],
    [("Ctrl", 1.3), ("Win", 1.3), ("Alt", 1.3), ("Space", 6), ("ABC", 1.3), ("Menu", 1.3), ("Ctrl", 1.3)],
], {
    "ABC": {"action": "switch_layer", "layer": KeyboardLayer.MAIN},
})

NUMPAD_LAYOUT = KeyboardLayout("numpad", [
    [("NumLk", 1), ("/", 1), ("*", 1), ("-", 1)],
    [("7", 1), ("8", 1), ("9", 1), ("+", 1)],
    [("4", 1), ("5", 1), ("6", 1), ("+", 1)],
    [("1", 1), ("2", 1), ("3", 1), ("Enter", 1)],
    [("0", 2), (".", 1), ("Enter", 1)],
], {
    "NumLk": {"action": "numlock"},
})

FUNCTION_LAYOUT = KeyboardLayout("function", [
    [("Esc", 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1)],
    [("Brightness-", 1.5), ("Brightness+", 1.5), ("Vol-", 1.5), ("Vol+", 1.5), ("Mute", 1.5), ("Play", 1.5), ("Prev", 1.5), ("Next", 1.5)],
    [("Home", 1), ("End", 1), ("PgUp", 1), ("PgDn", 1), ("Ins", 1), ("Del", 1), ("←", 1), ("↑", 1), ("↓", 1), ("→", 1)],
    [("Cut", 1.5), ("Copy", 1.5), ("Paste", 1.5), ("Undo", 1.5), ("Redo", 1.5), ("SelAll", 1.5), ("Find", 1.5), ("Save", 1.5)],
    [("Screenshot", 2), ("TaskView", 2), ("AppSwitch", 2), ("Desktop", 2), ("Lock", 2)],
    [("Back", 1.5), ("ABC", 1.5), ("Space", 3), ("Enter", 1.5), ("Shift", 1.5)],
], {
    "Brightness-": {"action": "brightness_down"},
    "Brightness+": {"action": "brightness_up"},
    "Vol-": {"action": "volume_down"},
    "Vol+": {"action": "volume_up"},
    "Mute": {"action": "volume_mute"},
    "Play": {"action": "media_play_pause"},
    "Prev": {"action": "media_prev"},
    "Next": {"action": "media_next"},
    "Home": {"action": "home"},
    "End": {"action": "end"},
    "PgUp": {"action": "pageup"},
    "PgDn": {"action": "pagedown"},
    "Ins": {"action": "insert"},
    "Del": {"action": "delete"},
    "←": {"action": "left"},
    "↑": {"action": "up"},
    "↓": {"action": "down"},
    "→": {"action": "right"},
    "Cut": {"action": "cut"},
    "Copy": {"action": "copy"},
    "Paste": {"action": "paste"},
    "Undo": {"action": "undo"},
    "Redo": {"action": "redo"},
    "SelAll": {"action": "select_all"},
    "Find": {"action": "find"},
    "Save": {"action": "save"},
    "Screenshot": {"action": "screenshot"},
    "TaskView": {"action": "task_view"},
    "AppSwitch": {"action": "app_switcher"},
    "Desktop": {"action": "show_desktop"},
    "Lock": {"action": "lock"},
    "ABC": {"action": "switch_layer", "layer": KeyboardLayer.MAIN},
})


MACRO_LAYOUT = KeyboardLayout("macros", [
    [("Rec", 1.5), ("Play", 1.5), ("Stop", 1.5), ("Save", 1.5), ("Load", 1.5)],
    [("M1", 1), ("M2", 1), ("M3", 1), ("M4", 1), ("M5", 1), ("M6", 1), ("M7", 1), ("M8", 1)],
    [("M9", 1), ("M10", 1), ("M11", 1), ("M12", 1), ("M13", 1), ("M14", 1), ("M15", 1), ("M16", 1)],
    [("Edit", 1.5), ("Del", 1.5), ("Clr", 1.5), ("ABC", 1.5), ("Space", 3), ("Enter", 1.5)],
], {
    "Rec": {"action": "macro_record"},
    "Play": {"action": "macro_play"},
    "Stop": {"action": "macro_stop"},
    "Save": {"action": "macro_save"},
    "Load": {"action": "macro_load"},
    "Edit": {"action": "macro_edit"},
    "Del": {"action": "macro_delete"},
    "Clr": {"action": "macro_clear"},
    "ABC": {"action": "switch_layer", "layer": KeyboardLayer.MAIN},
})


EMOJI_LAYOUT = KeyboardLayout("emoji", [
    [("😀", 1), ("😂", 1), ("😍", 1), ("😭", 1), ("😡", 1), ("🤔", 1), ("😎", 1), ("🤯", 1), ("😴", 1), ("🤢", 1), ("🤮", 1), ("😷", 1), ("🥳", 1)],
    [("👍", 1), ("👎", 1), ("👏", 1), ("🙏", 1), ("🤝", 1), ("👌", 1), ("✌️", 1), ("🤞", 1), ("🤟", 1), ("🤘", 1), ("👈", 1), ("👉", 1), ("👆", 1)],
    [("❤️", 1), ("🧡", 1), ("💛", 1), ("💚", 1), ("💙", 1), ("💜", 1), ("🖤", 1), ("🤍", 1), ("🤎", 1), ("💔", 1), ("❣️", 1), ("💕", 1), ("💞", 1)],
    [("🔥", 1), ("✨", 1), ("⭐", 1), ("💫", 1), ("🌟", 1), ("💥", 1), ("💯", 1), ("🎉", 1), ("🎊", 1), ("🏆", 1), ("🥇", 1), ("🎁", 1), ("🎈", 1)],
    [("ABC", 1.5), ("Sym", 1.5), ("Space", 6), ("Enter", 1.5), ("Bksp", 1.5)],
], {
    "ABC": {"action": "switch_layer", "layer": KeyboardLayer.MAIN},
    "Sym": {"action": "switch_layer", "layer": KeyboardLayer.SYMBOLS},
})


ALL_LAYOUTS = {
    KeyboardLayer.MAIN: MAIN_LAYOUT,
    KeyboardLayer.SYMBOLS: SYMBOLS_LAYOUT,
    KeyboardLayer.NUMPAD: NUMPAD_LAYOUT,
    KeyboardLayer.FUNCTION: FUNCTION_LAYOUT,
    KeyboardLayer.MACROS: MACRO_LAYOUT,
    KeyboardLayer.EMOJI: EMOJI_LAYOUT,
}


class EnhancedVirtualKeyboard:
    """Enhanced virtual keyboard with multiple layers, macros, and customization."""

    def __init__(self, frame_w: int, frame_h: int):
        self.frame_w = frame_w
        self.frame_h = frame_h

        # State
        self.current_layer = KeyboardLayer.MAIN
        self.shift_active = False
        self.caps_active = False
        self.altgr_active = False
        self.ctrl_active = False
        self.alt_active = False

        self._last_type_time = 0.0
        self._hovered_key: Optional[Key] = None
        self._pressed_key: Optional[Key] = None
        self._press_start_time = 0.0
        self._long_press_threshold = 0.5  # seconds

        # Macro system
        self.macros: Dict[str, List[Dict]] = {}
        self._macro_recording = False
        self._macro_playing = False
        self._current_macro_actions: List[Dict] = []
        self._macro_recording_name: Optional[str] = None

        # Key preview
        self._show_key_preview = cfg.SHOW_KEY_PREVIEW
        self._preview_key: Optional[Key] = None
        self._preview_timer = 0.0

        # Layout cache
        self._keys: List[Key] = []
        self._build_layout()

        # Load macros
        self._load_macros()

    def _build_layout(self):
        """Build the current layout's key rectangles."""
        layout = ALL_LAYOUTS[self.current_layer]
        kw = cfg.KEY_W
        kh = cfg.KEY_H
        margin = cfg.KEY_MARGIN
        total_rows = len(layout.rows)

        # Keyboard starts from the bottom of the frame
        kb_height = total_rows * (kh + margin) + cfg.KB_BOTTOM_MARGIN
        start_y = self.frame_h - kb_height

        self._keys.clear()
        for row_idx, row in enumerate(layout.rows):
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

                # Get key info
                info = layout.get_key_info(label)

                key = Key(
                    label=label,
                    display_label=self._get_display_label(label),
                    x1=x1,
                    y1=y1,
                    x2=x2,
                    y2=y2,
                    width_mult=w_mult,
                    action=info.get('action'),
                    layer_switch=info.get('layer'),
                    long_press_action=info.get('long_press'),
                )
                self._keys.append(key)
                x_offset = x2 + margin

    def _get_display_label(self, label: str) -> str:
        """Get the display label considering shift/caps state."""
        # Handle special keys
        special_labels = {
            "Bksp": "⌫",
            "Enter": "⏎",
            "Shift": "⇧",
            "Caps": "⇪",
            "Tab": "⇥",
            "Ctrl": "Ctrl",
            "Win": "⊞",
            "Alt": "Alt",
            "AltGr": "AltGr",
            "Menu": "≡",
            "Space": "Space",
            "Esc": "Esc",
            "ABC": "ABC",
            "Sym": "Sym",
            "NumLk": "NumLk",
            "Rec": "●Rec",
            "Play": "▶Play",
            "Stop": "■Stop",
            "Save": "💾",
            "Load": "📁",
            "Edit": "✎",
            "Del": "🗑",
            "Clr": "🧹",
        }

        if label in special_labels:
            return special_labels[label]

        # Handle single character keys with shift/caps
        if len(label) == 1 and label.isalpha():
            if self.shift_active or self.caps_active:
                return label.upper()
            return label.lower()

        # Handle dual-character keys (like "1!", "Q", etc.)
        if len(label) == 2 and label[0].isdigit() or label in ["~`", "-_", "=+", "[{", "]}", "\\|", ";:", "'\"", ",<", ".>", "/?"]:
            if self.shift_active:
                return label[1]
            return label[0]

        return label

    # ── Drawing ─────────────────────────────────────────

    def draw(self, frame):
        """Render the keyboard on the frame."""
        overlay = frame.copy()

        for key in self._keys:
            # Determine key colour
            bg = self._get_key_color(key)

            # Draw filled rectangle with rounded corners
            self._draw_rounded_rect(overlay, (key.x1, key.y1), (key.x2, key.y2), 8, bg)

            # Draw border
            border_color = cfg.COLOR_KEY_BORDER
            if key == self._hovered_key:
                border_color = cfg.COLOR_KEY_HOVER
            cv2.rectangle(overlay, (key.x1, key.y1), (key.x2, key.y2), border_color, 2)

            # Draw label text
            font_scale = self._get_font_scale(key)
            text_size = cv2.getTextSize(key.display_label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2)[0]
            tx = key.x1 + (key.x2 - key.x1 - text_size[0]) // 2
            ty = key.y1 + (key.y2 - key.y1 + text_size[1]) // 2
            cv2.putText(overlay, key.display_label, (tx, ty),
                        cv2.FONT_HERSHEY_SIMPLEX, font_scale, cfg.COLOR_KEY_TEXT, 2)

        # Blend overlay
        cv2.addWeighted(overlay, cfg.KB_OPACITY, frame, 1 - cfg.KB_OPACITY, 0, frame)

        # Draw key preview if enabled
        if self._show_key_preview and self._preview_key:
            self._draw_key_preview(frame)

    def _get_key_color(self, key: Key) -> Tuple[int, int, int]:
        """Get the background color for a key."""
        if key == self._hovered_key:
            return cfg.COLOR_KEY_HOVER
        elif key == self._pressed_key:
            return cfg.COLOR_KEY_ACTIVE
        elif key.action in ("shift", "caps_lock") and (self.shift_active or self.caps_active):
            return cfg.COLOR_KEY_ACTIVE
        elif key.action in ("ctrl", "alt", "altgr", "win") and (self.ctrl_active or self.alt_active or self.altgr_active):
            return cfg.COLOR_KEY_ACTIVE
        else:
            return cfg.COLOR_KEY_BG

    def _draw_rounded_rect(self, img, pt1, pt2, radius, color):
        """Draw a rounded rectangle."""
        x1, y1 = pt1
        x2, y2 = pt2
        # Simple rectangle for now - can be enhanced with actual rounded corners
        cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, -1)
        # Corners
        cv2.circle(img, (x1 + radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x1 + radius, y2 - radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y2 - radius), radius, color, -1)

    def _get_font_scale(self, key: Key) -> float:
        """Calculate font scale based on key size and label length."""
        label_len = len(key.display_label)
        key_w = key.x2 - key.x1
        if label_len <= 1:
            return min(0.8, key_w / 40.0)
        elif label_len <= 3:
            return min(0.6, key_w / 60.0)
        else:
            return min(0.45, key_w / 80.0)

    def _draw_key_preview(self, frame):
        """Draw enlarged key preview above the keyboard."""
        if not self._preview_key:
            return

        key = self._preview_key
        preview_w = 80
        preview_h = 80
        px = key.x1 + (key.x2 - key.x1 - preview_w) // 2
        py = key.y1 - preview_h - 10

        # Keep on screen
        px = max(10, min(self.frame_w - preview_w - 10, px))
        py = max(10, py)

        overlay = frame.copy()
        cv2.rectangle(overlay, (px, py), (px + preview_w, py + preview_h),
                      cfg.COLOR_KEY_PREVIEW, -1)
        cv2.rectangle(overlay, (px, py), (px + preview_w, py + preview_h),
                      cfg.COLOR_KEY_HOVER, 3)

        # Large label
        font_scale = 1.5 if len(key.display_label) <= 1 else 1.0
        text_size = cv2.getTextSize(key.display_label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 2)[0]
        tx = px + (preview_w - text_size[0]) // 2
        ty = py + (preview_h + text_size[1]) // 2
        cv2.putText(overlay, key.display_label, (tx, ty),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255, 255, 255), 2)

        cv2.addWeighted(overlay, 0.9, frame, 0.1, 0, frame)

    # ── Hover detection ─────────────────────────────────

    def get_hovered_key(self, x: int, y: int) -> Optional[Key]:
        """Return the key at pixel position (x, y), or None."""
        self._hovered_key = None
        for key in self._keys:
            if key.x1 <= x <= key.x2 and key.y1 <= y <= key.y2:
                self._hovered_key = key
                if self._show_key_preview:
                    self._preview_key = key
                    self._preview_timer = time.time()
                return key

        if self._show_key_preview and time.time() - self._preview_timer > 0.5:
            self._preview_key = None

        return None

    def clear_hover(self):
        """Clear the currently hovered key."""
        self._hovered_key = None
        self._preview_key = None

    # ── Typing ──────────────────────────────────────────

    def type_key(self, key: Key) -> bool:
        """Type the given key with debounce. Returns True if a key was typed."""
        now = time.time()
        debounce = cfg.TYPE_DEBOUNCE_FAST if self._macro_playing else cfg.TYPE_DEBOUNCE_S

        if now - self._last_type_time < debounce:
            return False
        self._last_type_time = now

        action = key.action

        # Handle special actions
        if action == "space":
            pyautogui.press("space")
        elif action == "backspace":
            pyautogui.press("backspace")
        elif action == "enter":
            pyautogui.press("enter")
        elif action == "tab":
            pyautogui.press("tab")
        elif action == "escape":
            pyautogui.press("esc")
        elif action == "shift":
            self.shift_active = not self.shift_active
            self._refresh_key_labels()
            return True
        elif action == "caps_lock":
            self.caps_active = not self.caps_active
            self._refresh_key_labels()
            return True
        elif action == "ctrl":
            self.ctrl_active = not self.ctrl_active
            return True
        elif action == "alt":
            self.alt_active = not self.alt_active
            return True
        elif action == "altgr":
            self.altgr_active = not self.altgr_active
            if self.altgr_active:
                self.switch_layer(KeyboardLayer.SYMBOLS)
            else:
                self.switch_layer(KeyboardLayer.MAIN)
            return True
        elif action == "win":
            pyautogui.press("win")
        elif action == "menu":
            pyautogui.press("menu")
        elif action == "numlock":
            pyautogui.press("numlock")
        elif action == "switch_layer":
            self.switch_layer(key.layer_switch)
            return True
        elif action and action.startswith("f") and action[1:].isdigit():
            pyautogui.press(action)
        elif action in ("left", "right", "up", "down", "home", "end", "pageup", "pagedown",
                        "insert", "delete", "cut", "copy", "paste", "undo", "redo",
                        "select_all", "find", "save", "screenshot", "task_view",
                        "app_switcher", "show_desktop", "lock",
                        "brightness_down", "brightness_up", "volume_down", "volume_up",
                        "volume_mute", "media_play_pause", "media_prev", "media_next"):
            self._execute_special_action(action)
        elif len(key.label) == 1:
            # Regular character
            char = key.label.upper() if (self.shift_active or self.caps_active) else key.label.lower()
            if self.shift_active and not self.caps_active:
                self.shift_active = False  # One-shot shift
                self._refresh_key_labels()
            pyautogui.write(char, interval=0)
        elif len(key.label) == 2:
            # Dual character key
            char = key.label[1] if self.shift_active else key.label[0]
            if self.shift_active and not self.caps_active:
                self.shift_active = False
                self._refresh_key_labels()
            pyautogui.write(char, interval=0)
        elif key.label.startswith("M") and key.label[1:].isdigit():
            # Macro key
            self.play_macro(key.label)
            return True
        else:
            return False

        # Record macro action if recording
        if self._macro_recording:
            self._record_macro_action(key)

        return True

    def _execute_special_action(self, action: str):
        """Execute a special system action."""
        actions = {
            "left": lambda: pyautogui.press("left"),
            "right": lambda: pyautogui.press("right"),
            "up": lambda: pyautogui.press("up"),
            "down": lambda: pyautogui.press("down"),
            "home": lambda: pyautogui.press("home"),
            "end": lambda: pyautogui.press("end"),
            "pageup": lambda: pyautogui.press("pageup"),
            "pagedown": lambda: pyautogui.press("pagedown"),
            "insert": lambda: pyautogui.press("insert"),
            "delete": lambda: pyautogui.press("delete"),
            "cut": lambda: pyautogui.hotkey("ctrl", "x"),
            "copy": lambda: pyautogui.hotkey("ctrl", "c"),
            "paste": lambda: pyautogui.hotkey("ctrl", "v"),
            "undo": lambda: pyautogui.hotkey("ctrl", "z"),
            "redo": lambda: pyautogui.hotkey("ctrl", "y"),
            "select_all": lambda: pyautogui.hotkey("ctrl", "a"),
            "find": lambda: pyautogui.hotkey("ctrl", "f"),
            "save": lambda: pyautogui.hotkey("ctrl", "s"),
            "screenshot": lambda: pyautogui.hotkey("win", "shift", "s"),
            "task_view": lambda: pyautogui.hotkey("win", "tab"),
            "app_switcher": lambda: pyautogui.hotkey("alt", "tab"),
            "show_desktop": lambda: pyautogui.hotkey("win", "d"),
            "lock": lambda: pyautogui.hotkey("win", "l"),
            "brightness_down": lambda: self._send_media_key("brightness_down"),
            "brightness_up": lambda: self._send_media_key("brightness_up"),
            "volume_down": lambda: self._send_media_key("volume_down"),
            "volume_up": lambda: self._send_media_key("volume_up"),
            "volume_mute": lambda: self._send_media_key("volume_mute"),
            "media_play_pause": lambda: self._send_media_key("playpause"),
            "media_prev": lambda: self._send_media_key("prevtrack"),
            "media_next": lambda: self._send_media_key("nexttrack"),
        }
        if action in actions:
            actions[action]()

    def _send_media_key(self, key: str):
        """Send media key (requires special handling on Windows)."""
        try:
            pyautogui.press(key)
        except:
            pass  # Media keys may not work on all systems

    def _refresh_key_labels(self):
        """Refresh display labels for all keys after shift/caps change."""
        for key in self._keys:
            key.display_label = self._get_display_label(key.label)

    def switch_layer(self, layer: Optional[KeyboardLayer]):
        """Switch to a different keyboard layer."""
        if layer and layer in ALL_LAYOUTS:
            self.current_layer = layer
            self._build_layout()
            print(f"[Keyboard] Switched to {layer.value} layer")

    def get_current_layer(self) -> KeyboardLayer:
        return self.current_layer

    # ── Long press handling ─────────────────────────────

    def start_press(self, key: Key):
        """Start tracking a key press for long-press detection."""
        self._pressed_key = key
        self._press_start_time = time.time()

    def end_press(self) -> bool:
        """End key press - returns True if it was a long press."""
        if self._pressed_key:
            elapsed = time.time() - self._press_start_time
            was_long = elapsed >= self._long_press_threshold
            self._pressed_key = None
            return was_long
        return False

    def check_long_press(self) -> Optional[str]:
        """Check if current press has become a long press."""
        if self._pressed_key:
            elapsed = time.time() - self._press_start_time
            if elapsed >= self._long_press_threshold:
                return self._pressed_key.long_press_action or self._pressed_key.action
        return None

    # ── Macro System ────────────────────────────────────

    def start_macro_recording(self, name: str):
        """Start recording a macro."""
        self._macro_recording = True
        self._macro_recording_name = name
        self._current_macro_actions = []
        print(f"[Keyboard] Recording macro: {name}")

    def stop_macro_recording(self) -> bool:
        """Stop recording and save macro."""
        if self._macro_recording and self._macro_recording_name:
            self.macros[self._macro_recording_name] = self._current_macro_actions.copy()
            self._save_macros()
            print(f"[Keyboard] Macro '{self._macro_recording_name}' saved with {len(self._current_macro_actions)} actions")
        self._macro_recording = False
        self._macro_recording_name = None
        self._current_macro_actions = []
        return True

    def _record_macro_action(self, key: Key):
        """Record a key press as part of a macro."""
        if self._macro_recording:
            action = {
                'type': 'key',
                'label': key.label,
                'action': key.action,
                'timestamp': time.time(),
            }
            self._current_macro_actions.append(action)

    def play_macro(self, name: str):
        """Play a recorded macro."""
        if name in self.macros:
            self._macro_playing = True
            print(f"[Keyboard] Playing macro: {name}")
            for action in self.macros[name]:
                # Find the key
                for key in self._keys:
                    if key.label == action['label']:
                        self.type_key(key)
                        break
                # Small delay between actions
                time.sleep(0.05)
            self._macro_playing = False

    def delete_macro(self, name: str):
        """Delete a macro."""
        if name in self.macros:
            del self.macros[name]
            self._save_macros()

    def _save_macros(self):
        """Save macros to file."""
        try:
            with open("airtype_macros.json", "w") as f:
                json.dump(self.macros, f, indent=2)
        except Exception as e:
            print(f"[Keyboard] Failed to save macros: {e}")

    def _load_macros(self):
        """Load macros from file."""
        try:
            if os.path.exists("airtype_macros.json"):
                with open("airtype_macros.json", "r") as f:
                    self.macros = json.load(f)
        except Exception as e:
            print(f"[Keyboard] Failed to load macros: {e}")

    # ── Customization ───────────────────────────────────

    def add_custom_key(self, layer: KeyboardLayer, label: str, width_mult: float, action: str = None):
        """Add a custom key to a layout (runtime modification)."""
        if layer in ALL_LAYOUTS:
            layout = ALL_LAYOUTS[layer]
            layout.rows[-1].append((label, width_mult))
            if action:
                layout.key_map[label] = {"action": action}
            self._build_layout()

    def set_key_action(self, label: str, action: str, layer: KeyboardLayer = None):
        """Set a custom action for a key."""
        target_layers = [layer] if layer else ALL_LAYOUTS.values()
        for layout in target_layers:
            if label in layout.key_map:
                layout.key_map[label]["action"] = action
            else:
                layout.key_map[label] = {"action": action}
        self._build_layout()

    def resize_keys(self, width: int, height: int, margin: int):
        """Resize all keys."""
        cfg.KEY_W = width
        cfg.KEY_H = height
        cfg.KEY_MARGIN = margin
        self._build_layout()


# Backward compatibility
ROWS = MAIN_LAYOUT.rows
VirtualKeyboard = EnhancedVirtualKeyboard