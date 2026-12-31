"""
AirType Enhanced — Main Entry Point
Contactless mouse + virtual keyboard with advanced gestures, multi-threading, and configuration UI.
"""

import time
import cv2
import threading
import queue
from enum import Enum
import enhanced_config as cfg
from enhanced_hand_tracker import AdvancedHandTracker, HandData, DualHandGestureRecognizer, GestureEvent
from enhanced_air_mouse import EnhancedAirMouse, MouseMode
from enhanced_virtual_keyboard import EnhancedVirtualKeyboard, KeyboardLayer
from calibration import CalibrationSystem, get_calibration_system
from config_ui import ConfigUI, QuickSettingsPanel


# ── Modes ───────────────────────────────────────────────
class AppMode(Enum):
    MOUSE = "MOUSE"
    KEYBOARD = "KEYBOARD"
    CALIBRATION = "CALIBRATION"
    CONFIG = "CONFIG"


# ── Global state ────────────────────────────────────────
class AppState:
    def __init__(self):
        self.mode = AppMode.MOUSE
        self.running = True
        self.gesture_label = "none"
        self.fps = 0
        self.prev_time = time.time()
        self.was_pinching = False
        self.pinch_start_time = 0.0
        self.mode_switch_start = 0.0
        self.show_config = False
        self.show_quick_settings = False
        self.calibration_active = False
        self.last_gesture_time = {}
        self.gesture_cooldown = 0.5  # seconds

        # Frame queue for threading
        self.frame_queue = queue.Queue(maxsize=2)
        self.latest_frame = None
        self.frame_lock = threading.Lock()


def main():
    state = AppState()

    # ── Initialise components ───────────────────────────
    cap = cv2.VideoCapture(cfg.CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.CAM_H)
    cap.set(cv2.CAP_PROP_FPS, cfg.CAM_FPS)

    if not cap.isOpened():
        print("[ERROR] Cannot open webcam. Check CAM_INDEX in config.py.")
        return

    # Warm up camera
    for attempt in range(10):
        ret, _ = cap.read()
        if ret:
            break
        time.sleep(0.1)
    else:
        print("[ERROR] Camera not delivering frames. Is it in use by another app?")
        cap.release()
        return

    # Get actual frame size
    ret, frame = cap.read()
    if ret:
        frame_h, frame_w = frame.shape[:2]
    else:
        frame_w, frame_h = cfg.CAM_W, cfg.CAM_H

    # Initialize components
    tracker = AdvancedHandTracker()
    mouse = EnhancedAirMouse()
    keyboard = EnhancedVirtualKeyboard(frame_w, frame_h)
    calibration = get_calibration_system(mouse.screen_w, mouse.screen_h, frame_w, frame_h)
    dual_hand_recognizer = DualHandGestureRecognizer()
    config_ui = ConfigUI(frame_w, frame_h)
    quick_settings = QuickSettingsPanel(frame_w, frame_h)

    # Apply current profile
    cfg.apply_profile(cfg.CURRENT_PROFILE)

    print("[AirType Enhanced] Running...")
    print("Controls:")
    print("  m          - Toggle MOUSE/KEYBOARD mode")
    print("  c          - Open Configuration UI")
    print("  q/ESC      - Quit")
    print("  h          - Toggle Quick Settings")
    print("  k          - Start Calibration")
    print("  1-6        - Switch sensitivity profile")
    print("  p          - Toggle precision mode")
    print("  Peace sign - Hold 1s to switch mode")

    cv2.namedWindow("AirType Enhanced", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("AirType Enhanced", frame_w, frame_h)
    cv2.setWindowProperty("AirType Enhanced", cv2.WND_PROP_TOPMOST, 1)

    # Set mouse callback for UI
    def mouse_callback(event, x, y, flags, param):
        state.handle_mouse_event(event, x, y, flags)

    cv2.setMouseCallback("AirType Enhanced", mouse_callback)

    # Attach mouse handler to state
    def handle_mouse_event(event, x, y, flags):
        handled = False

        if state.show_config:
            handled = config_ui.handle_mouse(x, y, event, flags)

        if not handled and state.show_quick_settings:
            handled = quick_settings.handle_mouse(x, y, event, flags)

        # Handle calibration clicks
        if state.calibration_active and event == cv2.EVENT_LBUTTONDOWN:
            # Could add manual calibration point confirmation
            pass

    state.handle_mouse_event = handle_mouse_event

    # ── Main loop ───────────────────────────────────────
    while state.running:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to read frame.")
            break

        # Mirror the frame
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        # Store frame for UI
        with state.frame_lock:
            state.latest_frame = frame.copy()

        # ── Hand tracking ───────────────────────────────
        hands_data = tracker.process(frame)

        if hands_data:
            # Draw hand skeletons
            for hand in hands_data:
                tracker.draw_landmarks(frame, hand.landmarks)

            # Get gestures
            for hand in hands_data:
                hand.gesture = tracker._classify_gesture(
                    hand.landmarks, hand.finger_states, hand.pinch_distances, hand.handedness
                )[0]

            # Update tracker state
            tracker.update_prev_state(hands_data)

            # Process dual-hand gestures
            left_hand = next((h for h in hands_data if h.handedness == "Left"), None)
            right_hand = next((h for h in hands_data if h.handedness == "Right"), None)
            dual_events = dual_hand_recognizer.recognize(left_hand, right_hand)

            # Get primary hand (right hand preferred for mouse)
            primary_hand = right_hand or left_hand

            if primary_hand:
                state.gesture_label = primary_hand.gesture
                ix, iy = tracker.get_tip_coords(primary_hand.landmarks, 8, w, h)  # INDEX_TIP
                inx, iny = tracker.get_normalised(primary_hand.landmarks, 8)

                # Apply calibration if available
                if calibration.has_calibration():
                    cal_x, cal_y = calibration.map_coordinates(inx, iny)
                    inx, iny = cal_x / mouse.screen_w, cal_y / mouse.screen_h

                # Draw fingertip cursor
                if cfg.SHOW_FINGERTIP_CURSOR:
                    tracker.draw_fingertip_cursor(frame, primary_hand.landmarks, w, h)

                # Draw gesture trails
                if cfg.SHOW_GESTURE_TRAIL:
                    for hand in hands_data:
                        tracker.draw_gesture_trail(frame, hand.handedness)

                # ── Mode-specific handling ─────────────────
                if state.mode == AppMode.MOUSE:
                    _handle_mouse_mode(state, tracker, mouse, primary_hand, hands_data,
                                       inx, iny, dual_events)

                elif state.mode == AppMode.KEYBOARD:
                    _handle_keyboard_mode(state, tracker, keyboard, primary_hand, hands_data,
                                          ix, iy, frame)

                elif state.mode == AppMode.CALIBRATION:
                    _handle_calibration_mode(state, calibration, primary_hand, inx, iny, frame)

        else:
            state.gesture_label = "none"
            state.mode_switch_start = 0.0
            if state.was_pinching:
                mouse.stop_drag()
                state.was_pinching = False

        # ── Draw overlays ────────────────────────────────
        if state.mode == AppMode.KEYBOARD:
            keyboard.draw(frame)
        else:
            keyboard.clear_hover()

        if state.calibration_active:
            frame = calibration.draw_calibration_ui(frame)

        if state.show_config:
            frame = config_ui.draw(frame)

        if state.show_quick_settings:
            frame = quick_settings.draw(frame)

        # ── HUD ──────────────────────────────────────────
        now = time.time()
        state.fps = 1.0 / (now - state.prev_time) if (now - state.prev_time) > 0 else 0
        state.prev_time = now

        _draw_hud(frame, state)

        # ── Display ──────────────────────────────────────
        cv2.imshow("AirType Enhanced", frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):  # q or ESC
            break
        elif key == ord("m"):
            _toggle_mode(state, mouse, keyboard)
        elif key == ord("c"):
            state.show_config = not state.show_config
            config_ui.visible = state.show_config
        elif key == ord("h"):
            state.show_quick_settings = not state.show_quick_settings
            quick_settings.visible = state.show_quick_settings
        elif key == ord("k"):
            _start_calibration(state, calibration)
        elif key == ord("p"):
            mouse.toggle_precision_mode()
        elif ord("1") <= key <= ord("6"):
            profiles = list(cfg.DEFAULT_PROFILES.keys())
            idx = key - ord("1")
            if idx < len(profiles):
                cfg.apply_profile(profiles[idx])
                config_ui.elements.clear()
                config_ui._build_ui()
        elif key == ord("r") and state.calibration_active:
            calibration.cancel_calibration()
            state.calibration_active = False
            state.mode = AppMode.MOUSE

        # Handle config UI keys
        if state.show_config:
            if config_ui.handle_key(key):
                continue

    # ── Cleanup ─────────────────────────────────────────
    mouse.stop_drag()
    tracker.release()
    cap.release()
    cv2.destroyAllWindows()
    print("[AirType Enhanced] Stopped.")


def _handle_mouse_mode(state, tracker, mouse, primary_hand, hands_data, norm_x, norm_y, dual_events):
    """Handle mouse mode gestures."""

    # Process dual-hand events first
    for event in dual_events:
        if event.gesture == "pinch_zoom":
            zoom_delta = mouse.update_pinch_zoom(event.data['zoom_delta'])
            mouse.apply_zoom(zoom_delta)
        elif event.gesture.startswith("two_hand_swipe"):
            direction = event.data.get('direction', '')
            if direction in ('left', 'right'):
                mouse.virtual_desktop_switch(direction)
            elif direction in ('up', 'down'):
                # Could map to workspace switch or other
                pass

    # Single hand gestures
    gesture = primary_hand.gesture
    handedness = primary_hand.handedness

    # Mode switch gesture (peace sign)
    if gesture == "peace":
        _handle_mode_switch_gesture(state, mouse, keyboard)
        return

    # Always move cursor
    mouse.move(norm_x, norm_y, handedness)

    # Pinch gestures
    if gesture == "left_click":
        if state.was_pinching:
            elapsed = time.time() - state.pinch_start_time
            if elapsed > 0.3:
                mouse.start_drag()
        else:
            state.pinch_start_time = time.time()
            mouse.left_click()

    elif gesture == "right_click":
        mouse.right_click()

    elif gesture == "middle_click":
        mouse.middle_click()

    elif gesture == "pinch_zoom":
        if not mouse._pinch_zoom_active:
            mouse.start_pinch_zoom(primary_hand.pinch_distances['thumb_pinky'])
        else:
            zoom_delta = mouse.update_pinch_zoom(primary_hand.pinch_distances['thumb_pinky'])
            mouse.apply_zoom(zoom_delta)

    elif gesture in ("scroll_up", "scroll_down"):
        delta = 1.0 if gesture == "scroll_up" else -1.0
        mouse.scroll(delta)

    # Swipe gestures
    elif gesture.startswith("swipe_"):
        direction = gesture.split("_")[1]
        _handle_swipe(state, mouse, direction)

    # Other gestures
    elif gesture == "fist":
        # Could trigger something
        pass

    elif gesture == "thumbs_up":
        mouse.show_desktop()

    elif gesture == "thumbs_down":
        mouse.task_view()

    elif gesture == "gun":
        mouse.screenshot()

    elif gesture == "call_me":
        mouse.app_switcher()

    elif gesture == "four_fingers":
        # Four fingers - could be mission control or similar
        pass

    # Drag handling
    is_pinching = gesture == "left_click"
    if is_pinching and not state.was_pinching:
        state.pinch_start_time = time.time()
    state.was_pinching = is_pinching

    # Stop drag if not pinching
    if not is_pinching and state.was_pinching:
        mouse.stop_drag()

    # Stop pinch zoom if not pinching
    if gesture != "pinch_zoom" and mouse._pinch_zoom_active:
        mouse.stop_pinch_zoom()


def _handle_keyboard_mode(state, tracker, keyboard, primary_hand, hands_data, ix, iy, frame):
    """Handle keyboard mode gestures."""

    gesture = primary_hand.gesture

    # Mode switch gesture
    if gesture == "peace":
        _handle_mode_switch_gesture(state, mouse=None, keyboard=keyboard)
        return

    # Hover detection
    hovered_key = keyboard.get_hovered_key(ix, iy)

    # Pinch to type
    if gesture == "left_click" and hovered_key:
        was_long = keyboard.end_press()
        if was_long and hovered_key.long_press_action:
            # Handle long press
            pass
        else:
            keyboard.type_key(hovered_key)
    elif gesture != "left_click":
        keyboard.start_press(hovered_key) if hovered_key else keyboard.end_press()

    # Swipe on keyboard - could switch layers or navigate
    if gesture.startswith("swipe_"):
        direction = gesture.split("_")[1]
        _handle_keyboard_swipe(keyboard, direction)

    # Gestures for layer switching
    if gesture == "three_fingers":
        keyboard.switch_layer(KeyboardLayer.FUNCTION)
    elif gesture == "four_fingers":
        keyboard.switch_layer(KeyboardLayer.MACROS)

    # Draw fingertip aiming circle
    cv2.circle(frame, (ix, iy), 8, cfg.COLOR_KEY_HOVER, 2)


def _handle_calibration_mode(state, calibration, primary_hand, norm_x, norm_y, frame):
    """Handle calibration mode."""
    target = calibration.get_current_target()
    if target:
        # Map target to frame coordinates
        tx = int(target[0] * frame.shape[1] / calibration.screen_w)
        ty = int(target[1] * frame.shape[0] / calibration.screen_h)

        # Draw target
        cv2.circle(frame, (tx, ty), 30, (0, 255, 100), 3)
        cv2.circle(frame, (tx, ty), 5, (0, 255, 100), -1)
        cv2.line(frame, (tx - 40, ty), (tx + 40, ty), (0, 255, 100), 2)
        cv2.line(frame, (tx, ty - 40), (tx, ty + 40), (0, 255, 100), 2)

        # Add sample
        calibration.add_sample(norm_x, norm_y)

    # Check if calibration complete
    if not calibration.is_calibrating:
        state.calibration_active = False
        state.mode = AppMode.MOUSE
        print("[Main] Calibration complete!")


def _handle_mode_switch_gesture(state, mouse, keyboard):
    """Handle mode switch gesture (peace sign held)."""
    if state.mode_switch_start == 0.0:
        state.mode_switch_start = time.time()
    hold = time.time() - state.mode_switch_start
    progress = min(hold / cfg.MODE_SWITCH_HOLD_S, 1.0)

    if hold >= cfg.MODE_SWITCH_HOLD_S:
        if state.mode == AppMode.MOUSE:
            state.mode = AppMode.KEYBOARD
            mouse.stop_drag()
            state.was_pinching = False
        elif state.mode == AppMode.KEYBOARD:
            state.mode = AppMode.MOUSE
            keyboard.clear_hover()
        state.mode_switch_start = 0.0
        print(f"[AirType] Switched to {state.mode.value} mode (gesture)")
    else:
        # Draw progress indicator (handled in HUD)
        pass


def _handle_swipe(state, mouse, direction):
    """Handle swipe gestures in mouse mode."""
    now = time.time()
    last = state.last_gesture_time.get('swipe', 0)

    if now - last < state.gesture_cooldown:
        return
    state.last_gesture_time['swipe'] = now

    if direction == "left":
        mouse.virtual_desktop_switch("right")  # Swipe left -> next desktop
    elif direction == "right":
        mouse.virtual_desktop_switch("left")
    elif direction == "up":
        mouse.task_view()
    elif direction == "down":
        mouse.show_desktop()


def _handle_keyboard_swipe(keyboard, direction):
    """Handle swipe gestures in keyboard mode."""
    if direction == "left":
        # Switch to previous layer
        layers = list(KeyboardLayer)
        idx = layers.index(keyboard.current_layer)
        keyboard.switch_layer(layers[(idx - 1) % len(layers)])
    elif direction == "right":
        # Switch to next layer
        layers = list(KeyboardLayer)
        idx = layers.index(keyboard.current_layer)
        keyboard.switch_layer(layers[(idx + 1) % len(layers)])
    elif direction == "up":
        # Could show suggestions or move cursor up
        pass
    elif direction == "down":
        # Could hide keyboard
        pass


def _toggle_mode(state, mouse, keyboard):
    """Toggle between mouse and keyboard mode via key press."""
    if state.mode == AppMode.MOUSE:
        state.mode = AppMode.KEYBOARD
        mouse.stop_drag()
        state.was_pinching = False
    elif state.mode == AppMode.KEYBOARD:
        state.mode = AppMode.MOUSE
        keyboard.clear_hover()
    print(f"[AirType] Switched to {state.mode.value} mode")


def _start_calibration(state, calibration):
    """Start calibration mode."""
    if not state.calibration_active:
        state.mode = AppMode.CALIBRATION
        state.calibration_active = True
        calibration.start_calibration()
        print("[AirType] Calibration started - look at each target point")


def _draw_hud(frame, state):
    """Draw heads-up display."""
    h, w = frame.shape[:2]
    color = cfg.COLOR_HUD_TEXT
    font = cv2.FONT_HERSHEY_SIMPLEX

    # Semi-transparent background bar at top
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 36), (0, 0, 0), cv2.FILLED)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    # Mode
    mode_colors = {
        AppMode.MOUSE: (0, 255, 100),
        AppMode.KEYBOARD: (0, 200, 255),
        AppMode.CALIBRATION: (255, 200, 0),
        AppMode.CONFIG: (255, 100, 255),
    }
    mode_color = mode_colors.get(state.mode, color)

    cv2.putText(frame, f"Mode: {state.mode.value}", (10, 25), font, 0.6, mode_color, 1)

    # Gesture
    gesture_color = (0, 255, 255) if state.gesture_label != "none" else (180, 180, 180)
    cv2.putText(frame, f"Gesture: {state.gesture_label}", (180, 25), font, 0.6, gesture_color, 1)

    # FPS
    cv2.putText(frame, f"FPS: {int(state.fps)}", (w - 100, 25), font, 0.6, color, 1)

    # Profile
    cv2.putText(frame, f"Profile: {cfg.CURRENT_PROFILE}", (w - 300, 25), font, 0.5, (180, 180, 180), 1)

    # Calibration status
    if state.calibration_active:
        cal = get_calibration_system(1920, 1080, 640, 480)
        progress = cal.get_progress()
        cv2.putText(frame, f"Calibrating: {int(progress * 100)}%", (10, 55), font, 0.5, (0, 255, 255), 1)

    # Precision mode indicator
    if hasattr(state, 'mouse') and state.mouse._precision_mode:
        cv2.putText(frame, "PRECISION", (w - 200, 50), font, 0.5, (0, 255, 255), 1)

    # Mode switch progress
    if state.mode_switch_start > 0.0:
        hold = time.time() - state.mode_switch_start
        progress = min(hold / cfg.MODE_SWITCH_HOLD_S, 1.0)
        _draw_mode_switch_progress(frame, progress, state.mode.value)

    # Help text
    help_text = "m:mode | c:config | h:quick | k:calib | p:precision | 1-6:profile | q:quit"
    cv2.putText(frame, help_text, (10, h - 5), font, 0.35, (180, 180, 180), 1)


def _draw_mode_switch_progress(frame, progress, current_mode):
    """Draw a circular progress indicator for the mode switch gesture."""
    h, w = frame.shape[:2]
    cx, cy = w // 2, h // 2 - 40
    radius = 45

    # Semi-transparent background
    overlay = frame.copy()
    cv2.circle(overlay, (cx, cy), radius + 15, (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    # Background ring
    cv2.circle(frame, (cx, cy), radius, (60, 60, 60), 4)
    # Progress arc
    angle = int(360 * progress)
    color = (0, 255, 100) if progress < 1.0 else (0, 255, 255)
    cv2.ellipse(frame, (cx, cy), (radius, radius), -90, 0, angle, color, 4)

    # Target mode label
    next_mode = "KEYBOARD" if current_mode == "MOUSE" else "MOUSE"
    font = cv2.FONT_HERSHEY_SIMPLEX
    label = f"-> {next_mode}"
    sz = cv2.getTextSize(label, font, 0.55, 1)[0]
    cv2.putText(frame, label, (cx - sz[0] // 2, cy + 6), font, 0.55, color, 1)

    hint = "Hold peace sign..."
    hsz = cv2.getTextSize(hint, font, 0.4, 1)[0]
    cv2.putText(frame, hint, (cx - hsz[0] // 2, cy + radius + 25), font, 0.4, (180, 180, 180), 1)


if __name__ == "__main__":
    main()