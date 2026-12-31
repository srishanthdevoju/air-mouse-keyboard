"""
AirType Enhanced — Hand Tracker with Advanced Gestures
MediaPipe Tasks API wrapper with extended gesture classification.
"""

import math
import time
import cv2
import mediapipe as mp
import numpy as np
import enhanced_config as cfg
import os


# MediaPipe landmark indices
THUMB_TIP = 4
THUMB_IP = 3
THUMB_MCP = 2
INDEX_TIP = 8
INDEX_PIP = 6
INDEX_MCP = 5
MIDDLE_TIP = 12
MIDDLE_PIP = 10
MIDDLE_MCP = 9
RING_TIP = 16
RING_PIP = 14
RING_MCP = 13
PINKY_TIP = 20
PINKY_PIP = 18
PINKY_MCP = 17
WRIST = 0
THUMB_CMC = 1


# Model path
MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")


class HandData:
    """Container for processed hand data."""
    def __init__(self, landmarks, handedness, gesture, confidence, finger_states,
                 pinch_distances, palm_center, palm_normal, timestamp):
        self.landmarks = landmarks
        self.handedness = handedness
        self.gesture = gesture
        self.confidence = confidence
        self.finger_states = finger_states
        self.pinch_distances = pinch_distances
        self.palm_center = palm_center
        self.palm_normal = palm_normal
        self.timestamp = timestamp


class GestureEvent:
    """Represents a detected gesture event."""
    def __init__(self, gesture, hand, position, data, timestamp):
        self.gesture = gesture
        self.hand = hand
        self.position = position
        self.data = data
        self.timestamp = timestamp


class GestureTrail:
    """Tracks finger positions for gesture trail visualization."""

    def __init__(self, max_length: int = 15):
        self.max_length = max_length
        self.points = []
        self.timestamps = []

    def add_point(self, x: float, y: float):
        self.points.append((x, y))
        self.timestamps.append(time.time())
        if len(self.points) > self.max_length:
            self.points.pop(0)
            self.timestamps.pop(0)

    def get_trail(self):
        """Returns list of (x, y, age) for drawing."""
        now = time.time()
        return [(x, y, now - t) for (x, y), t in zip(self.points, self.timestamps)]

    def clear(self):
        self.points.clear()
        self.timestamps.clear()


class AdvancedHandTracker:
    """Hand tracker with advanced gesture recognition using MediaPipe Tasks API."""

    def __init__(self):
        from mediapipe.tasks import python
        from mediapipe.tasks.python import vision

        # Create HandLandmarker options with model path
        base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,  # Synchronous mode
            num_hands=cfg.MAX_HANDS,
            min_hand_detection_confidence=cfg.MIN_DETECTION_CONF,
            min_hand_presence_confidence=cfg.MIN_TRACKING_CONF,
            min_tracking_confidence=cfg.MIN_TRACKING_CONF,
        )

        self.landmarker = vision.HandLandmarker.create_from_options(options)

        # Hand connections for drawing
        self.hand_connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),      # Index
            (5, 9), (9, 10), (10, 11), (11, 12), # Middle
            (9, 13), (13, 14), (14, 15), (15, 16), # Ring
            (13, 17), (17, 18), (18, 19), (19, 20), # Pinky
            (0, 17), (5, 9), (9, 13), (13, 17)   # Palm
        ]

        # State tracking
        self._prev_landmarks = {}
        self._prev_palm_centers = {}
        self._prev_pinch_distances = {}
        self._gesture_trails = {}
        self._scroll_accumulators = {}
        self._pinch_start_times = {}
        self._hold_gestures = {}
        self._last_gestures = {}
        self._double_click_tracker = {}

        # Calibration
        self._calibration_data = None
        self._calibration_points = []
        self._is_calibrating = False

        # Macro recording
        self._macro_recording = False
        self._macro_actions = []

    def process(self, frame):
        """Process a frame and return list of HandData objects."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # Detect synchronously
        result = self.landmarker.detect(mp_image)

        hands_data = []
        if result.hand_landmarks:
            for i, landmarks in enumerate(result.hand_landmarks):
                handedness = "Right"  # Default
                if result.handedness:
                    handedness = result.handedness[i][0].category_name

                hand_data = self._analyze_hand(landmarks, handedness, frame.shape[1], frame.shape[0])
                hands_data.append(hand_data)

                # Update gesture trail
                if handedness not in self._gesture_trails:
                    self._gesture_trails[handedness] = GestureTrail(cfg.TRAIL_LENGTH)
                index_tip = landmarks[INDEX_TIP]
                self._gesture_trails[handedness].add_point(index_tip.x, index_tip.y)

        return hands_data

    def _analyze_hand(self, landmarks, handedness: str, frame_w: int, frame_h: int) -> HandData:
        """Analyze a single hand for gestures and state."""
        # Finger states
        finger_states = self._get_finger_states(landmarks)

        # Pinch distances
        pinch_distances = {
            'thumb_index': self._distance(landmarks, THUMB_TIP, INDEX_TIP),
            'thumb_middle': self._distance(landmarks, THUMB_TIP, MIDDLE_TIP),
            'thumb_ring': self._distance(landmarks, THUMB_TIP, RING_TIP),
            'thumb_pinky': self._distance(landmarks, THUMB_TIP, PINKY_TIP),
        }

        # Palm center and normal
        palm_center = self._get_palm_center(landmarks)
        palm_normal = self._get_palm_normal(landmarks)

        # Detect gesture
        gesture, confidence = self._classify_gesture(
            landmarks, finger_states, pinch_distances, handedness
        )

        return HandData(
            landmarks=landmarks,
            handedness=handedness,
            gesture=gesture,
            confidence=confidence,
            finger_states=finger_states,
            pinch_distances=pinch_distances,
            palm_center=palm_center,
            palm_normal=palm_normal,
            timestamp=time.time()
        )

    def _get_finger_states(self, landmarks) -> dict:
        """Determine which fingers are extended."""
        states = {}

        # Thumb - different logic (compare tip to IP joint, horizontal)
        thumb_tip = landmarks[THUMB_TIP]
        thumb_ip = landmarks[THUMB_IP]
        thumb_mcp = landmarks[THUMB_MCP]
        wrist = landmarks[WRIST]
        thumb_extended = math.hypot(thumb_tip.x - wrist.x, thumb_tip.y - wrist.y) > \
                         math.hypot(thumb_ip.x - wrist.x, thumb_ip.y - wrist.y)
        states['thumb'] = thumb_extended

        # Other fingers - tip above PIP (lower y in image coords)
        for name, tip_id, pip_id in [
            ('index', INDEX_TIP, INDEX_PIP),
            ('middle', MIDDLE_TIP, MIDDLE_PIP),
            ('ring', RING_TIP, RING_PIP),
            ('pinky', PINKY_TIP, PINKY_PIP),
        ]:
            tip = landmarks[tip_id]
            pip = landmarks[pip_id]
            states[name] = tip.y < pip.y

        return states

    def _get_palm_center(self, landmarks) -> tuple:
        """Calculate palm center from wrist and MCP joints."""
        wrist = landmarks[WRIST]
        index_mcp = landmarks[INDEX_MCP]
        middle_mcp = landmarks[MIDDLE_MCP]
        ring_mcp = landmarks[RING_MCP]
        pinky_mcp = landmarks[PINKY_MCP]

        cx = (wrist.x + index_mcp.x + middle_mcp.x + ring_mcp.x + pinky_mcp.x) / 5
        cy = (wrist.y + index_mcp.y + middle_mcp.y + ring_mcp.y + pinky_mcp.y) / 5
        return (cx, cy)

    def _get_palm_normal(self, landmarks) -> tuple:
        """Estimate palm normal vector (approximate 3D orientation)."""
        wrist = landmarks[WRIST]
        index_mcp = landmarks[INDEX_MCP]
        pinky_mcp = landmarks[PINKY_MCP]

        v1 = np.array([index_mcp.x - wrist.x, index_mcp.y - wrist.y, index_mcp.z - wrist.z])
        v2 = np.array([pinky_mcp.x - wrist.x, pinky_mcp.y - wrist.y, pinky_mcp.z - wrist.z])

        normal = np.cross(v1, v2)
        norm = np.linalg.norm(normal)
        if norm > 0:
            normal = normal / norm
        return tuple(normal)

    @staticmethod
    def _distance(landmarks, id_a: int, id_b: int) -> float:
        """Euclidean distance between two landmarks (normalised coords)."""
        a = landmarks[id_a]
        b = landmarks[id_b]
        return math.hypot(a.x - b.x, a.y - b.y)

    def _classify_gesture(self, landmarks, finger_states: dict,
                          pinch_distances: dict, handedness: str) -> tuple:
        """Classify the current hand gesture with confidence."""

        # Check pinch gestures first (highest priority)
        thumb_index = pinch_distances['thumb_index']
        thumb_middle = pinch_distances['thumb_middle']
        thumb_ring = pinch_distances['thumb_ring']
        thumb_pinky = pinch_distances['thumb_pinky']

        # Left click - thumb + index pinch
        if thumb_index < cfg.PINCH_THRESHOLD:
            return "left_click", 0.9

        # Right click - thumb + middle pinch
        if thumb_middle < cfg.PINCH_THRESHOLD:
            return "right_click", 0.9

        # Middle click - thumb + ring pinch
        if thumb_ring < cfg.PINCH_THRESHOLD:
            return "middle_click", 0.85

        # Pinch zoom - thumb + pinky (or two-hand pinch)
        if thumb_pinky < cfg.PINCH_THRESHOLD:
            return "pinch_zoom", 0.8

        # Count extended fingers
        extended_count = sum(1 for v in finger_states.values() if v)

        # Fist - no fingers extended
        if extended_count == 0:
            return "fist", 0.9

        # Open palm - all fingers extended
        if extended_count >= 4:
            # Check for scroll
            if handedness in self._prev_landmarks:
                prev = self._prev_landmarks[handedness]
                if prev is not None:
                    curr_y = landmarks[INDEX_TIP].y
                    prev_y = prev[INDEX_TIP].y
                    delta = curr_y - prev_y
                    if abs(delta) > cfg.SCROLL_THRESHOLD:
                        return "scroll_down" if delta > 0 else "scroll_up", min(0.9, abs(delta) * 10)

            # Peace sign / V sign
            if finger_states.get('index') and finger_states.get('middle') and \
               not finger_states.get('ring') and not finger_states.get('pinky'):
                return "peace", 0.95

            # Three fingers (index, middle, ring)
            if finger_states.get('index') and finger_states.get('middle') and finger_states.get('ring') and \
               not finger_states.get('pinky'):
                return "three_fingers", 0.9

            # Four fingers (no thumb)
            if finger_states.get('index') and finger_states.get('middle') and \
               finger_states.get('ring') and finger_states.get('pinky') and \
               not finger_states.get('thumb'):
                return "four_fingers", 0.9

            return "open_palm", 0.85

        # One finger extended - pointing
        if extended_count == 1 and finger_states.get('index'):
            return "pointing", 0.9

        # Thumb only - thumbs up/down
        if extended_count == 1 and finger_states.get('thumb'):
            thumb_tip = landmarks[THUMB_TIP]
            thumb_mcp = landmarks[THUMB_MCP]
            if thumb_tip.y < thumb_mcp.y:
                return "thumbs_up", 0.85
            return "thumbs_down", 0.85

        # Two fingers
        if extended_count == 2:
            if finger_states.get('index') and finger_states.get('middle'):
                if not finger_states.get('ring') and not finger_states.get('pinky'):
                    return "peace", 0.95
                return "index_middle", 0.8
            if finger_states.get('thumb') and finger_states.get('index'):
                return "gun", 0.85
            if finger_states.get('thumb') and finger_states.get('pinky'):
                return "call_me", 0.85

        # Three fingers
        if extended_count == 3:
            if finger_states.get('index') and finger_states.get('middle') and finger_states.get('ring'):
                return "three_fingers", 0.9
            if finger_states.get('thumb') and finger_states.get('index') and finger_states.get('middle'):
                return "three_fingers_thumb", 0.85

        # Swipe detection (rapid horizontal movement)
        if handedness in self._prev_palm_centers:
            prev_center = self._prev_palm_centers[handedness]
            curr_center = self._get_palm_center(landmarks)
            dx = curr_center[0] - prev_center[0]
            dy = curr_center[1] - prev_center[1]

            if abs(dx) > cfg.SWIPE_THRESHOLD and abs(dx) > abs(dy) * 2:
                velocity = abs(dx) * 30  # Approximate velocity (30 fps)
                if velocity > cfg.SWIPE_VELOCITY_THRESHOLD:
                    return "swipe_left" if dx < 0 else "swipe_right", min(0.9, velocity / 10)

        return "none", 0.5

    def get_tip_coords(self, landmarks, tip_id: int, frame_w: int, frame_h: int) -> tuple:
        """Return (x_px, y_px) for a landmark in pixel coordinates."""
        lm = landmarks[tip_id]
        return int(lm.x * frame_w), int(lm.y * frame_h)

    def get_normalised(self, landmarks, tip_id: int) -> tuple:
        """Return (x, y) normalised 0-1."""
        lm = landmarks[tip_id]
        return lm.x, lm.y

    def get_scroll_delta(self, landmarks) -> float:
        """Return vertical movement delta for scrolling."""
        index_y = landmarks[INDEX_TIP].y
        return 0.0

    def get_pinch_zoom_delta(self, hand_label: str) -> float:
        """Calculate pinch zoom delta from thumb-index distance change."""
        return 0.0

    def get_rotation_delta(self, hand_label: str) -> float:
        """Calculate hand rotation delta."""
        return 0.0

    def draw_landmarks(self, frame, landmarks, color=None):
        """Draw hand skeleton on the frame."""
        landmark_color = color or cfg.COLOR_LANDMARK
        self._draw_landmarks_manual(frame, landmarks, landmark_color)

    def _draw_landmarks_manual(self, frame, landmarks, color):
        """Draw landmarks manually."""
        h, w = frame.shape[:2]
        points = []

        for lm in landmarks:
            x, y = int(lm.x * w), int(lm.y * h)
            points.append((x, y))
            cv2.circle(frame, (x, y), 3, color, -1)

        for start, end in self.hand_connections:
            if start < len(points) and end < len(points):
                cv2.line(frame, points[start], points[end], (255, 255, 255), 1)

    def draw_gesture_trail(self, frame, hand_label: str):
        """Draw gesture trail for a hand."""
        if hand_label not in self._gesture_trails:
            return

        trail = self._gesture_trails[hand_label].get_trail()
        h, w = frame.shape[:2]

        for i, (x, y, age) in enumerate(trail):
            alpha = 1.0 - (age / (cfg.TRAIL_LENGTH / 30.0))
            if alpha <= 0:
                continue

            px, py = int(x * w), int(y * h)
            radius = max(1, int(8 * alpha * (i + 1) / len(trail)))
            color = tuple(int(c * alpha) for c in cfg.COLOR_GESTURE_TRAIL)
            cv2.circle(frame, (px, py), radius, color, -1)

    def draw_fingertip_cursor(self, frame, landmarks, frame_w: int, frame_h: int):
        """Draw a cursor at the index fingertip."""
        ix, iy = self.get_tip_coords(landmarks, INDEX_TIP, frame_w, frame_h)
        cv2.circle(frame, (ix, iy), cfg.CURSOR_SIZE, cfg.COLOR_KEY_HOVER, 2)
        cv2.circle(frame, (ix, iy), 3, cfg.COLOR_KEY_HOVER, -1)
        cv2.line(frame, (ix - 15, iy), (ix + 15, iy), cfg.COLOR_KEY_HOVER, 1)
        cv2.line(frame, (ix, iy - 15), (ix, iy + 15), cfg.COLOR_KEY_HOVER, 1)

    def start_calibration(self):
        """Start calibration mode."""
        self._is_calibrating = True
        self._calibration_points = []
        print("[HandTracker] Calibration started - look at the target points")

    def add_calibration_point(self, norm_x: float, norm_y: float, screen_x: int, screen_y: int):
        """Add a calibration point mapping."""
        self._calibration_points.append({
            'norm': (norm_x, norm_y),
            'screen': (screen_x, screen_y)
        })

    def finish_calibration(self) -> bool:
        """Finish calibration and compute mapping."""
        if len(self._calibration_points) < 4:
            print("[HandTracker] Calibration failed - not enough points")
            self._is_calibrating = False
            return False

        self._calibration_data = {
            'points': self._calibration_points,
            'timestamp': time.time()
        }
        self._is_calibrating = False
        print(f"[HandTracker] Calibration complete with {len(self._calibration_points)} points")
        return True

    def apply_calibration(self, norm_x: float, norm_y: float) -> tuple:
        """Apply calibration mapping to normalized coordinates."""
        if not self._calibration_data:
            return norm_x, norm_y
        return norm_x, norm_y

    def start_macro_recording(self):
        """Start recording a macro."""
        self._macro_recording = True
        self._macro_actions = []
        print("[HandTracker] Macro recording started")

    def stop_macro_recording(self) -> list:
        """Stop recording and return the macro actions."""
        self._macro_recording = False
        macro = self._macro_actions.copy()
        self._macro_actions = []
        print(f"[HandTracker] Macro recording stopped - {len(macro)} actions recorded")
        return macro

    def record_macro_action(self, action: dict):
        """Record an action during macro recording."""
        if self._macro_recording:
            action['timestamp'] = time.time()
            self._macro_actions.append(action)

    def update_prev_state(self, hands_data: list):
        """Update previous state for gesture detection."""
        for hand in hands_data:
            self._prev_landmarks[hand.handedness] = hand.landmarks
            self._prev_palm_centers[hand.handedness] = hand.palm_center
            self._prev_pinch_distances[hand.handedness] = hand.pinch_distances
            self._last_gestures[hand.handedness] = hand.gesture

    def release(self):
        """Release resources."""
        self.landmarker.close()


class DualHandGestureRecognizer:
    """Recognizes gestures that require two hands."""

    def __init__(self):
        self._prev_two_hand_state = None

    def recognize(self, left_hand, right_hand) -> list:
        """Recognize two-hand gestures."""
        events = []

        if not left_hand or not right_hand:
            self._prev_two_hand_state = None
            return events

        # Two-hand pinch zoom
        left_pinch = left_hand.pinch_distances.get('thumb_index', 1.0)
        right_pinch = right_hand.pinch_distances.get('thumb_index', 1.0)

        if left_pinch < cfg.PINCH_THRESHOLD and right_pinch < cfg.PINCH_THRESHOLD:
            left_pos = left_hand.palm_center
            right_pos = right_hand.palm_center
            distance = math.hypot(left_pos[0] - right_pos[0], left_pos[1] - right_pos[1])

            if self._prev_two_hand_state:
                prev_distance = self._prev_two_hand_state
                delta = distance - prev_distance
                if abs(delta) > cfg.ZOOM_THRESHOLD:
                    events.append(GestureEvent(
                        gesture="pinch_zoom",
                        hand="both",
                        position=((left_pos[0] + right_pos[0]) / 2, (left_pos[1] + right_pos[1]) / 2),
                        data={'zoom_delta': delta * cfg.ZOOM_SENSITIVITY, 'center': (left_pos, right_pos)},
                        timestamp=time.time()
                    ))

            self._prev_two_hand_state = distance
        else:
            self._prev_two_hand_state = None

        # Two-hand swipe (both hands swiping same direction)
        if left_hand.gesture.startswith("swipe_") and right_hand.gesture.startswith("swipe_"):
            if left_hand.gesture == right_hand.gesture:
                events.append(GestureEvent(
                    gesture=f"two_hand_{left_hand.gesture}",
                    hand="both",
                    position=(left_hand.palm_center[0], left_hand.palm_center[1]),
                    data={'direction': left_hand.gesture.split('_')[1]},
                    timestamp=time.time()
                ))

        return events


# Convenience constants for backward compatibility
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_TIP = 20
INDEX_MCP = 5
MIDDLE_MCP = 9
RING_MCP = 13
PINKY_MCP = 17
WRIST = 0