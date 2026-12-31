"""
AirType — Configuration Constants
All tunable parameters in one place.
"""

# ── Camera ──────────────────────────────────────────────
CAM_INDEX = 0          # Change if you have multiple cameras
CAM_W = 640
CAM_H = 480

# ── MediaPipe Hands ─────────────────────────────────────
MAX_HANDS = 1
MIN_DETECTION_CONF = 0.7
MIN_TRACKING_CONF = 0.7

# ── Gesture Thresholds ──────────────────────────────────
PINCH_THRESHOLD = 0.045        # Normalised distance for pinch detection
SCROLL_THRESHOLD = 0.03        # Minimum vertical delta to trigger scroll
SCROLL_SENSITIVITY = 15        # Multiplier for scroll speed

# ── Mouse Control ───────────────────────────────────────
SMOOTHING = 0.3                # Exponential smoothing (0 = no smoothing, 1 = raw)
CLICK_DEBOUNCE_S = 0.4         # Seconds between clicks
DRAG_THRESHOLD = 10            # Pixels of movement before drag starts

# ── Keyboard ────────────────────────────────────────────
TYPE_DEBOUNCE_S = 0.5          # Seconds between key presses
KEY_W = 50                     # Key width in pixels
KEY_H = 50                     # Key height in pixels
KEY_MARGIN = 5                 # Gap between keys
KB_BOTTOM_MARGIN = 20          # Margin from bottom of frame

# ── Mode Switch ─────────────────────────────────────────
MODE_SWITCH_HOLD_S = 1.0       # Hold peace sign (✌️) this long to toggle mode

# ── Colours (BGR) ───────────────────────────────────────
COLOR_KEY_BG = (50, 50, 50)
COLOR_KEY_BORDER = (120, 120, 120)
COLOR_KEY_TEXT = (220, 220, 220)
COLOR_KEY_HOVER = (0, 200, 100)
COLOR_KEY_ACTIVE = (0, 150, 255)
COLOR_HUD_TEXT = (0, 255, 0)
COLOR_LANDMARK = (0, 255, 255)

# ── PyAutoGUI ───────────────────────────────────────────
PYAUTOGUI_FAILSAFE = False     # False to prevent crashes when cursor reaches edges
PYAUTOGUI_PAUSE = 0.0          # Delay between pyautogui calls
