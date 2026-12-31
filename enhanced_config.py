"""
AirType Enhanced — Extended Configuration Constants
All tunable parameters in one place with profiles and advanced settings.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional
import json
import os

# ── Camera ──────────────────────────────────────────────
CAM_INDEX = 0          # Change if you have multiple cameras
CAM_W = 1280           # Higher resolution for better tracking
CAM_H = 720
CAM_FPS = 30

# ── MediaPipe Hands ─────────────────────────────────────
MAX_HANDS = 2          # Support dual-hand gestures
MIN_DETECTION_CONF = 0.7
MIN_TRACKING_CONF = 0.7

# Note: MODEL_COMPLEXITY and USE_THREADING are not used with Tasks API (synchronous mode)

# ── Gesture Thresholds ──────────────────────────────────
PINCH_THRESHOLD = 0.045        # Normalised distance for pinch detection
PINCH_THRESHOLD_COARSE = 0.06  # For low-confidence fallback
SCROLL_THRESHOLD = 0.03        # Minimum vertical delta to trigger scroll
SCROLL_SENSITIVITY = 15        # Multiplier for scroll speed
ZOOM_THRESHOLD = 0.05          # Distance change for pinch-zoom
ZOOM_SENSITIVITY = 1.0         # Zoom speed multiplier
ROTATE_THRESHOLD = 0.02        # Angle change for rotation gesture
SWIPE_THRESHOLD = 0.15         # Horizontal swipe distance
SWIPE_VELOCITY_THRESHOLD = 0.5 # Minimum swipe speed

# ── Mouse Control ───────────────────────────────────────
SMOOTHING = 0.3                # Exponential smoothing (0 = no smoothing, 1 = raw)
SMOOTHING_PRECISE = 0.15       # Lower smoothing for precision mode
CLICK_DEBOUNCE_S = 0.4         # Seconds between clicks
DOUBLE_CLICK_WINDOW = 0.3      # Time window for double-click detection
DRAG_THRESHOLD = 10            # Pixels of movement before drag starts
EDGE_SCROLL_MARGIN = 50        # Pixels from edge to trigger edge scroll
EDGE_SCROLL_SPEED = 100        # Pixels per second when edge scrolling

# ── Keyboard ────────────────────────────────────────────
TYPE_DEBOUNCE_S = 0.5          # Seconds between key presses
TYPE_DEBOUNCE_FAST = 0.15      # Fast typing mode debounce
KEY_W = 55                     # Key width in pixels
KEY_H = 55                     # Key height in pixels
KEY_MARGIN = 6                 # Gap between keys
KB_BOTTOM_MARGIN = 30          # Margin from bottom of frame
KB_OPACITY = 0.8               # Keyboard overlay opacity
SHOW_KEY_PREVIEW = True        # Show enlarged key preview on hover

# ── Advanced Keyboard Layout ────────────────────────────
# Extended rows with symbols, numbers, and function keys
EXTENDED_ROWS = [
    [("Esc", 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1)],
    [("~`", 1), ("1!", 1), ("2@", 1), ("3#", 1), ("4$", 1), ("5%", 1), ("6^", 1), ("7&", 1), ("8*", 1), ("9(", 1), ("0)", 1), ("-_", 1), ("=+", 1), ("Bksp", 1.5)],
    [("Tab", 1.5), ("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1), ("Y", 1), ("U", 1), ("I", 1), ("O", 1), ("P", 1), ("[{", 1), ("]}", 1), ("\\|", 1.2)],
    [("Caps", 1.8), ("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1), ("H", 1), ("J", 1), ("K", 1), ("L", 1), (";:", 1), ("'\"", 1), ("Enter", 1.8)],
    [("Shift", 2.2), ("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1), ("N", 1), ("M", 1), (",<", 1), (".>", 1), ("/?", 1), ("Shift", 2.2)],
    [("Ctrl", 1.3), ("Win", 1.3), ("Alt", 1.3), ("Space", 6), ("Alt", 1.3), ("Menu", 1.3), ("Ctrl", 1.3)],
]

# Symbol layer (accessed via AltGr or long-press)
SYMBOL_ROWS = [
    [("Esc", 1), ("F1", 1), ("F2", 1), ("F3", 1), ("F4", 1), ("F5", 1), ("F6", 1), ("F7", 1), ("F8", 1), ("F9", 1), ("F10", 1), ("F11", 1), ("F12", 1)],
    [("`", 1), ("1", 1), ("2", 1), ("3", 1), ("4", 1), ("5", 1), ("6", 1), ("7", 1), ("8", 1), ("9", 1), ("0", 1), ("-", 1), ("=", 1), ("Bksp", 1.5)],
    [("Tab", 1.5), ("Q", 1), ("W", 1), ("E", 1), ("R", 1), ("T", 1), ("Y", 1), ("U", 1), ("I", 1), ("O", 1), ("P", 1), ("[", 1), ("]", 1), ("\\", 1.2)],
    [("Caps", 1.8), ("A", 1), ("S", 1), ("D", 1), ("F", 1), ("G", 1), ("H", 1), ("J", 1), ("K", 1), ("L", 1), (";", 1), ("'", 1), ("Enter", 1.8)],
    [("Shift", 2.2), ("Z", 1), ("X", 1), ("C", 1), ("V", 1), ("B", 1), ("N", 1), ("M", 1), (",", 1), (".", 1), ("/", 1), ("Shift", 2.2)],
    [("Ctrl", 1.3), ("Win", 1.3), ("Alt", 1.3), ("Space", 6), ("AltGr", 1.3), ("Menu", 1.3), ("Ctrl", 1.3)],
]

# Numpad layer
NUMPAD_ROWS = [
    [("NumLk", 1), ("/", 1), ("*", 1), ("-", 1)],
    [("7", 1), ("8", 1), ("9", 1), ("+", 1)],
    [("4", 1), ("5", 1), ("6", 1), ("+", 1)],
    [("1", 1), ("2", 1), ("3", 1), ("Enter", 1)],
    [("0", 2), (".", 1), ("Enter", 1)],
]

# ── Mode Switch ─────────────────────────────────────────
MODE_SWITCH_HOLD_S = 1.0       # Hold peace sign (✌️) this long to toggle mode
MODE_SWITCH_GESTURE = "peace"  # "peace", "fist", "open_palm", "three_fingers"

# ── Colours (BGR) ───────────────────────────────────────
COLOR_KEY_BG = (40, 40, 50)
COLOR_KEY_BORDER = (100, 100, 120)
COLOR_KEY_TEXT = (230, 230, 240)
COLOR_KEY_HOVER = (0, 200, 120)
COLOR_KEY_ACTIVE = (0, 150, 255)
COLOR_KEY_PREVIEW = (0, 255, 200)
COLOR_HUD_TEXT = (0, 255, 100)
COLOR_HUD_BG = (0, 0, 0)
COLOR_LANDMARK = (0, 255, 255)
COLOR_LANDMARK_SECONDARY = (255, 0, 255)
COLOR_GESTURE_TRAIL = (255, 100, 0)

# ── PyAutoGUI ───────────────────────────────────────────
PYAUTOGUI_FAILSAFE = False
PYAUTOGUI_PAUSE = 0.0

# ── Multi-Monitor ───────────────────────────────────────
MULTI_MONITOR_SUPPORT = True
MONITOR_EDGE_WRAP = True       # Wrap cursor to next monitor
MONITOR_CORNER_ACTION = "none" # "none", "show_desktop", "task_view", "app_switcher"

# ── Profiles ────────────────────────────────────────────
@dataclass
class SensitivityProfile:
    name: str
    pinch_threshold: float
    smoothing: float
    scroll_sensitivity: float
    zoom_sensitivity: float
    type_debounce: float
    description: str = ""

DEFAULT_PROFILES: Dict[str, SensitivityProfile] = {
    "precise": SensitivityProfile(
        name="Precise",
        pinch_threshold=0.035,
        smoothing=0.15,
        scroll_sensitivity=10,
        zoom_sensitivity=0.8,
        type_debounce=0.15,
        description="High precision, lower speed - best for detailed work"
    ),
    "balanced": SensitivityProfile(
        name="Balanced",
        pinch_threshold=0.045,
        smoothing=0.3,
        scroll_sensitivity=15,
        zoom_sensitivity=1.0,
        type_debounce=0.3,
        description="Good balance of speed and accuracy"
    ),
    "fast": SensitivityProfile(
        name="Fast",
        pinch_threshold=0.055,
        smoothing=0.5,
        scroll_sensitivity=25,
        zoom_sensitivity=1.3,
        type_debounce=0.5,
        description="High speed, lower precision - best for navigation"
    ),
    "gaming": SensitivityProfile(
        name="Gaming",
        pinch_threshold=0.04,
        smoothing=0.2,
        scroll_sensitivity=20,
        zoom_sensitivity=1.2,
        type_debounce=0.1,
        description="Low latency, responsive - optimized for games"
    ),
    "accessibility": SensitivityProfile(
        name="Accessibility",
        pinch_threshold=0.06,
        smoothing=0.4,
        scroll_sensitivity=8,
        zoom_sensitivity=0.7,
        type_debounce=0.8,
        description="Larger gestures, more forgiving - easier to use"
    ),
}

CURRENT_PROFILE = "balanced"

# ── Calibration ─────────────────────────────────────────
CALIBRATION_POINTS = 9          # 3x3 grid for calibration
CALIBRATION_SAMPLES_PER_POINT = 10
AUTO_CALIBRATE_ON_START = False

# ── Macros & Custom Gestures ────────────────────────────
ENABLE_MACROS = True
MACRO_RECORD_KEY = "f12"       # Key to start/stop macro recording
MAX_MACRO_LENGTH = 100         # Maximum actions in a macro

# ── Visual Feedback ─────────────────────────────────────
SHOW_GESTURE_TRAIL = True
TRAIL_LENGTH = 15              # Number of frames to show trail
SHOW_FINGERTIP_CURSOR = True
CURSOR_SIZE = 10
GESTURE_ANIMATION_DURATION = 0.3

# ── Configuration Persistence ───────────────────────────
CONFIG_FILE = "airtype_config.json"

def load_config():
    """Load configuration from file."""
    global CURRENT_PROFILE
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                data = json.load(f)
                CURRENT_PROFILE = data.get('profile', 'balanced')
        except:
            pass

def save_config():
    """Save configuration to file."""
    data = {
        'profile': CURRENT_PROFILE,
    }
    with open(CONFIG_FILE, 'w') as f:
        json.dump(data, f, indent=2)

def apply_profile(profile_name: str):
    """Apply a sensitivity profile."""
    global PINCH_THRESHOLD, SMOOTHING, SCROLL_SENSITIVITY, ZOOM_SENSITIVITY, TYPE_DEBOUNCE_S, CURRENT_PROFILE
    if profile_name in DEFAULT_PROFILES:
        profile = DEFAULT_PROFILES[profile_name]
        PINCH_THRESHOLD = profile.pinch_threshold
        SMOOTHING = profile.smoothing
        SCROLL_SENSITIVITY = profile.scroll_sensitivity
        ZOOM_SENSITIVITY = profile.zoom_sensitivity
        TYPE_DEBOUNCE_S = profile.type_debounce
        CURRENT_PROFILE = profile_name
        save_config()
        return True
    return False

# Load saved config on import
load_config()