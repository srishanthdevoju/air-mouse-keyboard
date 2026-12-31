"""
AirType — Main Entry Point
Contactless mouse + virtual keyboard using MediaPipe hand tracking.

Controls:
    m     — Toggle between MOUSE and KEYBOARD mode
    q/ESC — Quit
"""

import time
import cv2
import config as cfg
from hand_tracker import HandTracker, THUMB_TIP, INDEX_TIP, MIDDLE_TIP
from air_mouse import AirMouse
from virtual_keyboard import VirtualKeyboard


# ── Modes ───────────────────────────────────────────────
MODE_MOUSE = "MOUSE"
MODE_KEYBOARD = "KEYBOARD"


def main():
    # ── Initialise components ───────────────────────────
    cap = cv2.VideoCapture(cfg.CAM_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.CAM_H)

    if not cap.isOpened():
        print("[ERROR] Cannot open webcam. Check CAM_INDEX in config.py.")
        return

    # Give the camera a moment to warm up (Windows may need a few frames)
    for attempt in range(10):
        ret, _ = cap.read()
        if ret:
            break
        time.sleep(0.1)
    else:
        print("[ERROR] Camera not delivering frames. Is it in use by another app?")
        cap.release()
        return

    tracker = HandTracker()
    mouse = AirMouse()
    keyboard = VirtualKeyboard(cfg.CAM_W, cfg.CAM_H)

    mode = MODE_MOUSE
    gesture_label = "none"
    fps = 0
    prev_time = time.time()

    # Track pinch state for drag (mouse mode)
    was_pinching = False
    pinch_start_time = 0.0

    # Track mode switch gesture hold time
    mode_switch_start = 0.0

    print("[AirType] Running... Press 'q' or ESC to quit, 'm' to switch mode.")
    print("[AirType] Or hold a peace sign for 1s to switch mode.")

    cv2.namedWindow("AirType", cv2.WINDOW_NORMAL)
    cv2.resizeWindow("AirType", cfg.CAM_W, cfg.CAM_H)
    cv2.setWindowProperty("AirType", cv2.WND_PROP_TOPMOST, 1)

    # ── Main loop ───────────────────────────────────────
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Failed to read frame.")
            break

        # Mirror the frame so hand movement feels natural
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        # ── Hand tracking ───────────────────────────────
        landmarks = tracker.process(frame)

        if landmarks:
            # Draw hand skeleton
            tracker.draw_landmarks(frame, landmarks)

            # Get gesture
            gesture_label = tracker.detect_gesture(landmarks)

            # ── Mode switch via gesture (peace sign held) ──
            if gesture_label == "mode_switch":
                if mode_switch_start == 0.0:
                    mode_switch_start = time.time()
                hold = time.time() - mode_switch_start
                progress = min(hold / cfg.MODE_SWITCH_HOLD_S, 1.0)
                _draw_mode_switch_progress(frame, progress, mode)
                if hold >= cfg.MODE_SWITCH_HOLD_S:
                    mode = MODE_KEYBOARD if mode == MODE_MOUSE else MODE_MOUSE
                    mouse.stop_drag()
                    was_pinching = False
                    mode_switch_start = 0.0
                    print(f"[AirType] Switched to {mode} mode (gesture)")
            else:
                mode_switch_start = 0.0

            # Get index finger tip position (pixel coords for overlay)
            ix, iy = tracker.get_tip_coords(landmarks, INDEX_TIP, w, h)
            # Normalised coords for mouse mapping
            inx, iny = tracker.get_normalised(landmarks, INDEX_TIP)

            if mode == MODE_MOUSE:
                _handle_mouse_mode(
                    tracker, mouse, landmarks, gesture_label,
                    inx, iny, was_pinching, pinch_start_time,
                )
                # Update drag state
                is_pinching = gesture_label == "left_click"
                if is_pinching and not was_pinching:
                    pinch_start_time = time.time()
                was_pinching = is_pinching

            elif mode == MODE_KEYBOARD:
                _handle_keyboard_mode(
                    tracker, keyboard, landmarks, gesture_label,
                    ix, iy, frame,
                )
        else:
            gesture_label = "none"
            mode_switch_start = 0.0  # Reset mode switch timer
            # Stop drag if hand is lost
            if was_pinching:
                mouse.stop_drag()
                was_pinching = False

        # ── Draw keyboard overlay in keyboard mode ──────
        if mode == MODE_KEYBOARD:
            keyboard.draw(frame)
        else:
            keyboard.clear_hover()

        # ── HUD ─────────────────────────────────────────
        now = time.time()
        fps = 1.0 / (now - prev_time) if (now - prev_time) > 0 else 0
        prev_time = now

        _draw_hud(frame, mode, gesture_label, fps)

        # ── Display ─────────────────────────────────────
        cv2.imshow("AirType", frame)

        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):  # q or ESC
            break
        elif key == ord("m"):
            mode = MODE_KEYBOARD if mode == MODE_MOUSE else MODE_MOUSE
            mouse.stop_drag()
            was_pinching = False
            print(f"[AirType] Switched to {mode} mode")

    # ── Cleanup ─────────────────────────────────────────
    mouse.stop_drag()
    tracker.release()
    cap.release()
    cv2.destroyAllWindows()
    print("[AirType] Stopped.")


# ── Mode handlers ───────────────────────────────────────

def _handle_mouse_mode(tracker, mouse, landmarks, gesture, norm_x, norm_y,
                        was_pinching, pinch_start_time):
    """Process gestures in mouse mode."""
    # Always move the cursor to follow the index finger
    mouse.move(norm_x, norm_y)

    if gesture == "left_click":
        elapsed = time.time() - pinch_start_time if was_pinching else 0
        if was_pinching and elapsed > 0.3:
            # Held pinch → drag
            mouse.start_drag()
        elif not was_pinching:
            # New pinch → click
            mouse.left_click()

    elif gesture == "right_click":
        mouse.right_click()

    elif gesture in ("scroll_up", "scroll_down"):
        delta = tracker.get_scroll_delta(landmarks)
        mouse.scroll(delta)

    else:
        # No pinch — stop drag if we were dragging
        if was_pinching:
            mouse.stop_drag()


def _handle_keyboard_mode(tracker, keyboard, landmarks, gesture, ix, iy, frame):
    """Process gestures in keyboard mode."""
    hovered = keyboard.get_hovered_key(ix, iy)

    if gesture == "left_click" and hovered:
        typed = keyboard.type_key(hovered)
        if typed:
            # Brief visual feedback — flash the key
            pass  # The hover highlight already provides feedback

    # Draw a small circle at the fingertip for aiming
    cv2.circle(frame, (ix, iy), 8, cfg.COLOR_KEY_HOVER, 2)


# ── HUD ─────────────────────────────────────────────────

def _draw_hud(frame, mode, gesture, fps):
    """Draw heads-up display: mode, gesture, FPS."""
    h, w = frame.shape[:2]
    color = cfg.COLOR_HUD_TEXT
    font = cv2.FONT_HERSHEY_SIMPLEX

    # Semi-transparent background bar at top
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, 36), (0, 0, 0), cv2.FILLED)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    cv2.putText(frame, f"Mode: {mode}", (10, 25), font, 0.6, color, 1)
    cv2.putText(frame, f"Gesture: {gesture}", (200, 25), font, 0.6, color, 1)
    cv2.putText(frame, f"FPS: {int(fps)}", (w - 100, 25), font, 0.6, color, 1)

    # Mode switch hint
    cv2.putText(frame, "Press 'm' or hold peace sign to switch | 'q' to quit",
                (10, h - 5), font, 0.4, (180, 180, 180), 1)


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
    cv2.putText(frame, label, (cx - sz[0] // 2, cy + 6),
                font, 0.55, color, 1)

    # Hint below
    hint = "Hold peace sign..."
    hsz = cv2.getTextSize(hint, font, 0.4, 1)[0]
    cv2.putText(frame, hint, (cx - hsz[0] // 2, cy + radius + 25),
                font, 0.4, (180, 180, 180), 1)


if __name__ == "__main__":
    main()
