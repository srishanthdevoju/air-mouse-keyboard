"""
AirType — Hand Tracker
Wraps MediaPipe Hands (Tasks API) to detect landmarks and classify gestures.
"""

import math
import cv2
import mediapipe as mp
import config as cfg
import os


# MediaPipe landmark indices (same as before)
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


# Model path - download if not present
MODEL_PATH = os.path.join(os.path.dirname(__file__), "hand_landmarker.task")


class HandTracker:
    """Detects one hand and classifies gestures using MediaPipe Tasks API."""

    def __init__(self):
        # Import the new Tasks API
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

        # For drawing connections, define manually (solutions not available in 0.10.x)
        self.hand_connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),      # Index
            (5, 9), (9, 10), (10, 11), (11, 12), # Middle
            (9, 13), (13, 14), (14, 15), (15, 16), # Ring
            (13, 17), (17, 18), (18, 19), (19, 20), # Pinky
            (0, 17), (5, 9), (9, 13), (13, 17)   # Palm
        ]

        self._prev_index_y = None

    def process(self, frame):
        """Run hand detection on a BGR frame.

        Returns the first hand's landmark list (compatible with old API), or None.
        """
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Create MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        # Detect synchronously
        result = self.landmarker.detect(mp_image)

        if result.hand_landmarks:
            # Convert to old API format for compatibility
            return self._convert_landmarks(result.hand_landmarks[0])

        self._prev_index_y = None
        return None

    def _convert_landmarks(self, landmarks):
        """Convert new API landmarks to old API format."""
        # Create a simple object with .landmark attribute
        class LandmarkList:
            def __init__(self, landmarks):
                self.landmark = landmarks

        # Convert NormalizedLandmark to old format (has x, y, z)
        class OldLandmark:
            def __init__(self, x, y, z):
                self.x = x
                self.y = y
                self.z = z

        old_landmarks = [OldLandmark(lm.x, lm.y, lm.z) for lm in landmarks]
        return LandmarkList(old_landmarks)

    # ── Landmark helpers ────────────────────────────────

    @staticmethod
    def get_tip_coords(landmarks, tip_id, frame_w, frame_h):
        """Return (x_px, y_px) for a landmark in pixel coordinates."""
        lm = landmarks.landmark[tip_id]
        return int(lm.x * frame_w), int(lm.y * frame_h)

    @staticmethod
    def get_normalised(landmarks, tip_id):
        """Return (x, y) normalised 0-1."""
        lm = landmarks.landmark[tip_id]
        return lm.x, lm.y

    @staticmethod
    def _distance(landmarks, id_a, id_b):
        """Euclidean distance between two landmarks (normalised coords)."""
        a = landmarks.landmark[id_a]
        b = landmarks.landmark[id_b]
        return math.hypot(a.x - b.x, a.y - b.y)

    # ── Finger state helpers ────────────────────────────

    @staticmethod
    def _is_finger_extended(landmarks, tip_id, mcp_id):
        """Check if a finger is extended (tip is above its MCP joint)."""
        tip = landmarks.landmark[tip_id]
        mcp = landmarks.landmark[mcp_id]
        return tip.y < mcp.y  # In image coords, lower y = higher on screen

    def _all_fingers_extended(self, landmarks):
        """Check if all four fingers (index–pinky) are extended."""
        return all(
            self._is_finger_extended(landmarks, tip, mcp)
            for tip, mcp in [
                (INDEX_TIP, INDEX_MCP),
                (MIDDLE_TIP, MIDDLE_MCP),
                (RING_TIP, RING_MCP),
                (PINKY_TIP, PINKY_MCP),
            ]
        )

    def _is_peace_sign(self, landmarks):
        """Check if hand shows peace / V sign (index + middle up, ring + pinky down)."""
        index_ext = self._is_finger_extended(landmarks, INDEX_TIP, INDEX_MCP)
        middle_ext = self._is_finger_extended(landmarks, MIDDLE_TIP, MIDDLE_MCP)
        ring_ext = self._is_finger_extended(landmarks, RING_TIP, RING_MCP)
        pinky_ext = self._is_finger_extended(landmarks, PINKY_TIP, PINKY_MCP)
        return index_ext and middle_ext and not ring_ext and not pinky_ext

    # ── Gesture detection ────────────────────────────────

    def detect_gesture(self, landmarks):
        """Classify the current hand gesture.

        Returns one of: 'left_click', 'right_click', 'scroll_up',
        'scroll_down', 'mode_switch', 'none'.
        """
        thumb_index = self._distance(landmarks, THUMB_TIP, INDEX_TIP)
        thumb_middle = self._distance(landmarks, THUMB_TIP, MIDDLE_TIP)

        # Pinch gestures
        if thumb_index < cfg.PINCH_THRESHOLD:
            return "left_click"
        if thumb_middle < cfg.PINCH_THRESHOLD:
            return "right_click"

        # Scroll — all fingers extended + vertical hand movement
        if self._all_fingers_extended(landmarks):
            index_y = landmarks.landmark[INDEX_TIP].y
            if self._prev_index_y is not None:
                delta = index_y - self._prev_index_y
                if abs(delta) > cfg.SCROLL_THRESHOLD:
                    self._prev_index_y = index_y
                    return "scroll_down" if delta > 0 else "scroll_up"
            self._prev_index_y = index_y

        # Peace sign ✌️ — mode switch gesture
        if self._is_peace_sign(landmarks):
            return "mode_switch"

        return "none"

    def get_scroll_delta(self, landmarks):
        """Return vertical movement delta for scrolling."""
        index_y = landmarks.landmark[INDEX_TIP].y
        if self._prev_index_y is not None:
            return index_y - self._prev_index_y
        return 0.0

    # ── Drawing ──────────────────────────────────────────

    def draw_landmarks(self, frame, landmarks):
        """Draw hand skeleton on the frame."""
        self._draw_landmarks_manual(frame, landmarks)

    def _draw_landmarks_manual(self, frame, landmarks):
        """Draw landmarks manually without drawing_utils."""
        h, w = frame.shape[:2]
        points = []

        for lm in landmarks.landmark:
            x, y = int(lm.x * w), int(lm.y * h)
            points.append((x, y))
            cv2.circle(frame, (x, y), 3, cfg.COLOR_LANDMARK, -1)

        # Draw connections
        for start, end in self.hand_connections:
            if start < len(points) and end < len(points):
                cv2.line(frame, points[start], points[end], (255, 255, 255), 1)

    def release(self):
        """Release MediaPipe resources."""
        self.landmarker.close()


# Backward compatibility constants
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