"""
AirType Enhanced — Configuration UI
Runtime configuration overlay with sliders, toggles, and profile management.
"""

import cv2
import numpy as np
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import enhanced_config as cfg


class UIElementType(Enum):
    SLIDER = "slider"
    TOGGLE = "toggle"
    BUTTON = "button"
    DROPDOWN = "dropdown"
    LABEL = "label"
    SECTION = "section"
    COLOR_PICKER = "color_picker"
    KEY_BIND = "key_bind"


@dataclass
class UIElement:
    """Base UI element."""
    type: UIElementType
    label: str
    x: int
    y: int
    width: int
    height: int
    value: Any = None
    min_val: float = 0.0
    max_val: float = 1.0
    step: float = 0.01
    options: List[str] = field(default_factory=list)
    callback: Optional[Callable] = None
    enabled: bool = True
    visible: bool = True
    tooltip: str = ""


class ConfigUI:
    """Runtime configuration overlay UI."""

    def __init__(self, frame_w: int, frame_h: int):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.elements: List[UIElement] = []
        self.visible = False
        self.dragging = False
        self.drag_element: Optional[UIElement] = None
        self.drag_offset = (0, 0)
        self.hovered_element: Optional[UIElement] = None
        self.panel_x = 50
        self.panel_y = 50
        self.panel_w = 400
        self.panel_h = 500
        self.scroll_offset = 0
        self.content_height = 0

        # Colors
        self.bg_color = (30, 30, 40)
        self.border_color = (100, 100, 120)
        self.text_color = (230, 230, 240)
        self.accent_color = (0, 200, 120)
        self.accent_hover = (0, 255, 150)
        self.disabled_color = (80, 80, 90)
        self.slider_bg = (50, 50, 60)
        self.slider_fill = (0, 200, 120)

        self._build_ui()

    def _build_ui(self):
        """Build the configuration UI elements."""
        y = 10
        spacing = 5
        element_h = 35
        label_w = 180
        control_w = self.panel_w - label_w - 30

        def add_element(elem: UIElement):
            nonlocal y
            elem.x = 15
            elem.y = y
            elem.width = self.panel_w - 30
            elem.height = element_h
            self.elements.append(elem)
            y += element_h + spacing

        # Section: Profiles
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Sensitivity Profiles",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.DROPDOWN,
            label="Active Profile",
            x=0, y=0, width=0, height=element_h,
            value=cfg.CURRENT_PROFILE,
            options=list(cfg.DEFAULT_PROFILES.keys()),
            callback=self._on_profile_change
        ))

        # Section: Mouse Settings
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Mouse Control",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Smoothing",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SMOOTHING,
            min_val=0.05,
            max_val=0.8,
            step=0.05,
            callback=lambda v: setattr(cfg, 'SMOOTHING', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Precision Smoothing",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SMOOTHING_PRECISE,
            min_val=0.05,
            max_val=0.5,
            step=0.05,
            callback=lambda v: setattr(cfg, 'SMOOTHING_PRECISE', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Pinch Threshold",
            x=0, y=0, width=0, height=element_h,
            value=cfg.PINCH_THRESHOLD,
            min_val=0.02,
            max_val=0.08,
            step=0.005,
            callback=lambda v: setattr(cfg, 'PINCH_THRESHOLD', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Scroll Sensitivity",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SCROLL_SENSITIVITY,
            min_val=5,
            max_val=40,
            step=1,
            callback=lambda v: setattr(cfg, 'SCROLL_SENSITIVITY', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Zoom Sensitivity",
            x=0, y=0, width=0, height=element_h,
            value=cfg.ZOOM_SENSITIVITY,
            min_val=0.3,
            max_val=2.0,
            step=0.1,
            callback=lambda v: setattr(cfg, 'ZOOM_SENSITIVITY', v)
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Precision Mode",
            x=0, y=0, width=0, height=element_h,
            value=False,
            callback=lambda v: print(f"Precision mode: {v}")
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Edge Scrolling",
            x=0, y=0, width=0, height=element_h,
            value=cfg.MULTI_MONITOR_SUPPORT,
            callback=lambda v: setattr(cfg, 'MULTI_MONITOR_SUPPORT', v)
        ))

        # Section: Keyboard Settings
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Keyboard",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Type Debounce",
            x=0, y=0, width=0, height=element_h,
            value=cfg.TYPE_DEBOUNCE_S,
            min_val=0.05,
            max_val=1.0,
            step=0.05,
            callback=lambda v: setattr(cfg, 'TYPE_DEBOUNCE_S', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Fast Type Debounce",
            x=0, y=0, width=0, height=element_h,
            value=cfg.TYPE_DEBOUNCE_FAST,
            min_val=0.05,
            max_val=0.5,
            step=0.02,
            callback=lambda v: setattr(cfg, 'TYPE_DEBOUNCE_FAST', v)
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Key Preview",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SHOW_KEY_PREVIEW,
            callback=lambda v: setattr(cfg, 'SHOW_KEY_PREVIEW', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Keyboard Opacity",
            x=0, y=0, width=0, height=element_h,
            value=cfg.KB_OPACITY,
            min_val=0.3,
            max_val=1.0,
            step=0.05,
            callback=lambda v: setattr(cfg, 'KB_OPACITY', v)
        ))

        # Section: Gestures
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Advanced Gestures",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Pinch Zoom",
            x=0, y=0, width=0, height=element_h,
            value=True,
            callback=lambda v: print(f"Pinch zoom: {v}")
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Two-Hand Gestures",
            x=0, y=0, width=0, height=element_h,
            value=cfg.MAX_HANDS > 1,
            callback=lambda v: setattr(cfg, 'MAX_HANDS', 2 if v else 1)
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Swipe Detection",
            x=0, y=0, width=0, height=element_h,
            value=True,
            callback=lambda v: print(f"Swipe detection: {v}")
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Swipe Threshold",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SWIPE_THRESHOLD,
            min_val=0.05,
            max_val=0.3,
            step=0.01,
            callback=lambda v: setattr(cfg, 'SWIPE_THRESHOLD', v)
        ))

        # Section: Camera
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Camera",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Camera Width",
            x=0, y=0, width=0, height=element_h,
            value=cfg.CAM_W,
            min_val=320,
            max_val=1920,
            step=80,
            callback=lambda v: setattr(cfg, 'CAM_W', int(v))
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Camera Height",
            x=0, y=0, width=0, height=element_h,
            value=cfg.CAM_H,
            min_val=240,
            max_val=1080,
            step=60,
            callback=lambda v: setattr(cfg, 'CAM_H', int(v))
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Threading",
            x=0, y=0, width=0, height=element_h,
            value=cfg.USE_THREADING,
            callback=lambda v: setattr(cfg, 'USE_THREADING', v)
        ))

        # Section: Visual
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Visual Feedback",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Gesture Trail",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SHOW_GESTURE_TRAIL,
            callback=lambda v: setattr(cfg, 'SHOW_GESTURE_TRAIL', v)
        ))

        add_element(UIElement(
            type=UIElementType.TOGGLE,
            label="Fingertip Cursor",
            x=0, y=0, width=0, height=element_h,
            value=cfg.SHOW_FINGERTIP_CURSOR,
            callback=lambda v: setattr(cfg, 'SHOW_FINGERTIP_CURSOR', v)
        ))

        add_element(UIElement(
            type=UIElementType.SLIDER,
            label="Trail Length",
            x=0, y=0, width=0, height=element_h,
            value=cfg.TRAIL_LENGTH,
            min_val=5,
            max_val=30,
            step=1,
            callback=lambda v: setattr(cfg, 'TRAIL_LENGTH', int(v))
        ))

        # Buttons
        add_element(UIElement(
            type=UIElementType.SECTION,
            label="Actions",
            x=0, y=0, width=0, height=25
        ))

        add_element(UIElement(
            type=UIElementType.BUTTON,
            label="Start Calibration",
            x=0, y=0, width=0, height=element_h,
            callback=self._on_calibrate
        ))

        add_element(UIElement(
            type=UIElementType.BUTTON,
            label="Save Config",
            x=0, y=0, width=0, height=element_h,
            callback=self._on_save
        ))

        add_element(UIElement(
            type=UIElementType.BUTTON,
            label="Reset to Defaults",
            x=0, y=0, width=0, height=element_h,
            callback=self._on_reset
        ))

        self.content_height = y + 20

    def _on_profile_change(self, profile_name: str):
        """Handle profile change."""
        cfg.apply_profile(profile_name)
        print(f"[ConfigUI] Applied profile: {profile_name}")
        # Rebuild UI to reflect new values
        self.elements.clear()
        self._build_ui()

    def _on_calibrate(self):
        """Handle calibration button."""
        print("[ConfigUI] Calibration requested")
        # This would trigger calibration mode in main

    def _on_save(self):
        """Handle save button."""
        cfg.save_config()
        print("[ConfigUI] Configuration saved")

    def _on_reset(self):
        """Handle reset button."""
        # Reset to balanced profile
        cfg.apply_profile("balanced")
        self.elements.clear()
        self._build_ui()
        print("[ConfigUI] Reset to defaults")

    def toggle(self):
        """Toggle UI visibility."""
        self.visible = not self.visible
        print(f"[ConfigUI] {'Opened' if self.visible else 'Closed'}")

    def handle_mouse(self, x: int, y: int, event: int, flags: int = 0):
        """Handle mouse events on the UI."""
        if not self.visible:
            return False

        # Check if click is within panel
        px, py = self.panel_x, self.panel_y
        if not (px <= x <= px + self.panel_w and py <= y <= py + self.panel_h):
            # Click outside - close if not dragging
            if event == cv2.EVENT_LBUTTONDOWN and not self.dragging:
                self.visible = False
            return False

        # Adjust for panel position and scroll
        local_x = x - px
        local_y = y - py + self.scroll_offset

        # Handle dragging panel
        if event == cv2.EVENT_LBUTTONDOWN and local_y < 30:
            self.dragging = True
            self.drag_offset = (x - px, y - py)
            return True

        if event == cv2.EVENT_MOUSEMOVE and self.dragging:
            self.panel_x = x - self.drag_offset[0]
            self.panel_y = y - self.drag_offset[1]
            # Clamp to screen
            self.panel_x = max(0, min(self.frame_w - self.panel_w, self.panel_x))
            self.panel_y = max(0, min(self.frame_h - self.panel_h, self.panel_y))
            return True

        if event == cv2.EVENT_LBUTTONUP:
            self.dragging = False
            self.drag_element = None

        # Find hovered element
        self.hovered_element = None
        for elem in self.elements:
            if not elem.visible or not elem.enabled:
                continue
            ex, ey = elem.x, elem.y
            if ex <= local_x <= ex + elem.width and ey <= local_y <= ey + elem.height:
                self.hovered_element = elem
                break

        # Handle element interaction
        if event == cv2.EVENT_LBUTTONDOWN and self.hovered_element:
            elem = self.hovered_element
            self.drag_element = elem

            if elem.type == UIElementType.BUTTON and elem.callback:
                elem.callback()

            elif elem.type == UIElementType.TOGGLE:
                elem.value = not elem.value
                if elem.callback:
                    elem.callback(elem.value)

            elif elem.type == UIElementType.DROPDOWN:
                # Cycle through options
                idx = elem.options.index(elem.value) if elem.value in elem.options else 0
                elem.value = elem.options[(idx + 1) % len(elem.options)]
                if elem.callback:
                    elem.callback(elem.value)

            elif elem.type == UIElementType.SLIDER:
                # Calculate value from click position
                rel_x = local_x - ex - 100  # Label width approx
                rel_x = max(0, min(elem.width - 100, rel_x))
                ratio = rel_x / (elem.width - 100)
                elem.value = elem.min_val + ratio * (elem.max_val - elem.min_val)
                # Snap to step
                elem.value = round(elem.value / elem.step) * elem.step
                elem.value = max(elem.min_val, min(elem.max_val, elem.value))
                if elem.callback:
                    elem.callback(elem.value)

        elif event == cv2.EVENT_MOUSEMOVE and self.drag_element:
            elem = self.drag_element
            if elem.type == UIElementType.SLIDER:
                ex = elem.x
                rel_x = local_x - ex - 100
                rel_x = max(0, min(elem.width - 100, rel_x))
                ratio = rel_x / (elem.width - 100)
                elem.value = elem.min_val + ratio * (elem.max_val - elem.min_val)
                elem.value = round(elem.value / elem.step) * elem.step
                elem.value = max(elem.min_val, min(elem.max_val, elem.value))
                if elem.callback:
                    elem.callback(elem.value)

        # Handle scroll wheel
        if flags & cv2.EVENT_FLAG_CTRLKEY or event == cv2.EVENT_MOUSEWHEEL:
            # Would need wheel delta - simplified
            pass

        return True

    def handle_key(self, key: int) -> bool:
        """Handle keyboard input."""
        if not self.visible:
            return False

        if key == 27:  # ESC
            self.visible = False
            return True
        elif key == ord('h') or key == ord('H'):
            self.visible = False
            return True

        return False

    def draw(self, frame: np.ndarray) -> np.ndarray:
        """Draw the configuration UI on the frame."""
        if not self.visible:
            return frame

        h, w = frame.shape[:2]
        px, py = self.panel_x, self.panel_y

        # Clamp panel to screen
        px = max(0, min(w - self.panel_w, px))
        py = max(0, min(h - self.panel_h, py))
        self.panel_x, self.panel_y = px, py

        # Create overlay
        overlay = frame.copy()

        # Draw panel background
        cv2.rectangle(overlay, (px, py), (px + self.panel_w, py + self.panel_h),
                      self.bg_color, -1)
        cv2.rectangle(overlay, (px, py), (px + self.panel_w, py + self.panel_h),
                      self.border_color, 2)

        # Title bar
        cv2.rectangle(overlay, (px, py), (px + self.panel_w, py + 30),
                      (50, 50, 60), -1)
        cv2.putText(overlay, "AirType Configuration", (px + 10, py + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.text_color, 1)
        # Close button
        cv2.putText(overlay, "✕", (px + self.panel_w - 25, py + 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.text_color, 1)

        # Draw elements
        clip_y1 = py + 30
        clip_y2 = py + self.panel_h

        for elem in self.elements:
            if not elem.visible:
                continue

            ex = px + elem.x
            ey = py + elem.y - self.scroll_offset

            # Skip if outside clip region
            if ey + elem.height < clip_y1 or ey > clip_y2:
                continue

            self._draw_element(overlay, elem, ex, ey)

        # Draw scrollbar if needed
        if self.content_height > self.panel_h - 30:
            self._draw_scrollbar(overlay, px, py)

        # Blend
        cv2.addWeighted(overlay, 0.95, frame, 0.05, 0, frame)
        return frame

    def _draw_element(self, overlay: np.ndarray, elem: UIElement, x: int, y: int):
        """Draw a single UI element."""
        font = cv2.FONT_HERSHEY_SIMPLEX
        text_color = self.text_color if elem.enabled else self.disabled_color
        accent = self.accent_hover if elem == self.hovered_element else self.accent_color

        if elem.type == UIElementType.SECTION:
            # Section header
            cv2.putText(overlay, elem.label, (x, y + 18),
                        font, 0.55, self.accent_color, 1)
            # Underline
            cv2.line(overlay, (x, y + 22), (x + elem.width, y + 22),
                     self.accent_color, 1)

        elif elem.type == UIElementType.LABEL:
            cv2.putText(overlay, elem.label, (x, y + 22),
                        font, 0.5, text_color, 1)

        elif elem.type == UIElementType.SLIDER:
            # Label
            cv2.putText(overlay, elem.label, (x, y + 22),
                        font, 0.5, text_color, 1)

            # Slider track
            track_x = x + 100
            track_y = y + 8
            track_w = elem.width - 110
            track_h = 6

            cv2.rectangle(overlay, (track_x, track_y),
                          (track_x + track_w, track_y + track_h),
                          self.slider_bg, -1)

            # Fill
            ratio = (elem.value - elem.min_val) / (elem.max_val - elem.min_val)
            fill_w = int(track_w * ratio)
            cv2.rectangle(overlay, (track_x, track_y),
                          (track_x + fill_w, track_y + track_h),
                          accent, -1)

            # Handle
            handle_x = track_x + fill_w
            handle_y = track_y + track_h // 2
            cv2.circle(overlay, (handle_x, handle_y), 10, accent, -1)
            cv2.circle(overlay, (handle_x, handle_y), 10, (255, 255, 255), 1)

            # Value text
            val_text = f"{elem.value:.2f}" if isinstance(elem.value, float) else str(elem.value)
            cv2.putText(overlay, val_text, (track_x + track_w + 5, y + 22),
                        font, 0.45, text_color, 1)

        elif elem.type == UIElementType.TOGGLE:
            # Label
            cv2.putText(overlay, elem.label, (x, y + 22),
                        font, 0.5, text_color, 1)

            # Toggle switch
            switch_x = x + elem.width - 60
            switch_y = y + 5
            switch_w = 50
            switch_h = 25

            bg_color = accent if elem.value else self.slider_bg
            cv2.rectangle(overlay, (switch_x, switch_y),
                          (switch_x + switch_w, switch_y + switch_h),
                          bg_color, -1)
            cv2.rectangle(overlay, (switch_x, switch_y),
                          (switch_x + switch_w, switch_y + switch_h),
                          self.border_color, 1)

            # Knob
            knob_x = switch_x + (switch_w - 18) if elem.value else switch_x + 2
            knob_y = switch_y + 2
            cv2.circle(overlay, (knob_x + 9, knob_y + 9), 9, (255, 255, 255), -1)

            # On/Off text
            state_text = "ON" if elem.value else "OFF"
            cv2.putText(overlay, state_text, (switch_x + switch_w + 5, y + 22),
                        font, 0.45, text_color, 1)

        elif elem.type == UIElementType.DROPDOWN:
            # Label
            cv2.putText(overlay, elem.label, (x, y + 22),
                        font, 0.5, text_color, 1)

            # Dropdown box
            box_x = x + 100
            box_y = y + 3
            box_w = elem.width - 110
            box_h = elem.height - 6

            bg = accent if elem == self.hovered_element else self.slider_bg
            cv2.rectangle(overlay, (box_x, box_y),
                          (box_x + box_w, box_y + box_h), bg, -1)
            cv2.rectangle(overlay, (box_x, box_y),
                          (box_x + box_w, box_y + box_h), self.border_color, 1)

            # Selected value
            cv2.putText(overlay, str(elem.value), (box_x + 8, y + 20),
                        font, 0.45, text_color, 1)

            # Arrow
            cv2.putText(overlay, "▼", (box_x + box_w - 20, y + 20),
                        font, 0.4, text_color, 1)

        elif elem.type == UIElementType.BUTTON:
            # Button
            btn_x = x + 10
            btn_y = y + 3
            btn_w = elem.width - 20
            btn_h = elem.height - 6

            bg = accent if elem == self.hovered_element else (60, 60, 80)
            cv2.rectangle(overlay, (btn_x, btn_y),
                          (btn_x + btn_w, btn_y + btn_h), bg, -1)
            cv2.rectangle(overlay, (btn_x, btn_y),
                          (btn_x + btn_w, btn_y + btn_h), self.border_color, 1)

            cv2.putText(overlay, elem.label, (btn_x + btn_w // 2 - 40, y + 20),
                        font, 0.5, text_color, 1)

        # Tooltip
        if elem == self.hovered_element and elem.tooltip:
            self._draw_tooltip(overlay, elem.tooltip, x, y)

    def _draw_tooltip(self, overlay: np.ndarray, text: str, x: int, y: int):
        """Draw tooltip for hovered element."""
        font = cv2.FONT_HERSHEY_SIMPLEX
        padding = 5
        text_size = cv2.getTextSize(text, font, 0.4, 1)[0]
        tw, th = text_size[0] + 2 * padding, text_size[1] + 2 * padding

        tx = x + 10
        ty = y - th - 5

        # Keep on screen
        if tx + tw > self.frame_w:
            tx = self.frame_w - tw - 10
        if ty < 10:
            ty = y + 35

        cv2.rectangle(overlay, (tx, ty), (tx + tw, ty + th), (0, 0, 0), -1)
        cv2.rectangle(overlay, (tx, ty), (tx + tw, ty + th), self.accent_color, 1)
        cv2.putText(overlay, text, (tx + padding, ty + th - padding),
                    font, 0.4, self.text_color, 1)

    def _draw_scrollbar(self, overlay: np.ndarray, px: int, py: int):
        """Draw vertical scrollbar."""
        track_h = self.panel_h - 30
        thumb_h = max(20, int(track_h * (track_h / self.content_height)))
        thumb_y = int((self.scroll_offset / max(1, self.content_height - track_h)) * (track_h - thumb_h))

        sx = px + self.panel_w - 8
        sy = py + 30

        cv2.rectangle(overlay, (sx, sy), (sx + 6, sy + track_h), (50, 50, 60), -1)
        cv2.rectangle(overlay, (sx, sy + thumb_y), (sx + 6, sy + thumb_y + thumb_h),
                      self.accent_color, -1)


class QuickSettingsPanel:
    """Compact quick settings panel for common adjustments."""

    def __init__(self, frame_w: int, frame_h: int):
        self.frame_w = frame_w
        self.frame_h = frame_h
        self.visible = False
        self.x = frame_w - 220
        self.y = 50
        self.w = 200
        self.h = 300

    def toggle(self):
        self.visible = not self.visible

    def draw(self, frame: np.ndarray) -> np.ndarray:
        if not self.visible:
            return frame

        overlay = frame.copy()

        # Panel
        cv2.rectangle(overlay, (self.x, self.y), (self.x + self.w, self.y + self.h),
                      (30, 30, 40), -1)
        cv2.rectangle(overlay, (self.x, self.y), (self.x + self.w, self.y + self.h),
                      (100, 100, 120), 2)

        # Title
        cv2.putText(overlay, "Quick Settings", (self.x + 10, self.y + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 120), 1)

        # Settings items
        items = [
            ("Smoothing", cfg.SMOOTHING, 0.05, 0.8),
            ("Pinch Thresh", cfg.PINCH_THRESHOLD, 0.02, 0.08),
            ("Scroll Sens", cfg.SCROLL_SENSITIVITY, 5, 40),
            ("Type Debounce", cfg.TYPE_DEBOUNCE_S, 0.05, 1.0),
            ("KB Opacity", cfg.KB_OPACITY, 0.3, 1.0),
        ]

        for i, (label, value, min_v, max_v) in enumerate(items):
            y = self.y + 35 + i * 45
            # Label
            cv2.putText(overlay, label, (self.x + 10, y + 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (220, 220, 230), 1)
            # Value
            cv2.putText(overlay, f"{value:.2f}", (self.x + self.w - 50, y + 15),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 120), 1)
            # Mini slider
            track_x = self.x + 10
            track_y = y + 20
            track_w = self.w - 20
            track_h = 4
            cv2.rectangle(overlay, (track_x, track_y), (track_x + track_w, track_y + track_h),
                          (50, 50, 60), -1)
            ratio = (value - min_v) / (max_v - min_v)
            cv2.rectangle(overlay, (track_x, track_y), (track_x + int(track_w * ratio), track_y + track_h),
                          (0, 200, 120), -1)

        cv2.addWeighted(overlay, 0.9, frame, 0.1, 0, frame)
        return frame