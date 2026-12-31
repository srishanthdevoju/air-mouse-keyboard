# AirType Enhanced

**Contactless mouse + virtual keyboard using a webcam and MediaPipe hand tracking — with advanced gestures, multi-threading, calibration, and runtime configuration.**

## What's New (Enhanced Version)

### 🎯 Advanced Gestures
- **Pinch Zoom**: Two-hand pinch to zoom in/out (Ctrl+Scroll)
- **Rotation**: Two-hand rotation for timeline scrubbing
- **Swipe Navigation**: 4-direction swipes for virtual desktop switching, task view, show desktop
- **Multi-hand Gestures**: Simultaneous two-hand gestures for system controls
- **Extended Click Types**: Left, right, middle click, drag, double-click
- **Special Gestures**: Thumbs up (show desktop), thumbs down (task view), gun (screenshot), call me (app switcher)

### ⌨️ Extended Virtual Keyboard
- **Multiple Layers**: Main, Symbols, Numpad, Function keys, Macros, Emoji
- **Full QWERTY with symbols**: Numbers row, punctuation, brackets, modifiers
- **Function Keys**: F1-F12, media controls, brightness, volume, window management
- **Macro System**: Record, save, load, and play custom macro sequences
- **Key Preview**: Enlarged key preview on hover
- **Long-press Actions**: Secondary functions on long press
- **Layer Switching**: Swipe left/right on keyboard to switch layers

### 🎮 Mouse Enhancements
- **Multi-Monitor Support**: Automatic detection and edge wrapping
- **Precision Mode**: Toggle for pixel-perfect control
- **Edge Scrolling**: Scroll when cursor hits screen edge
- **Adjustable Smoothing**: Separate smoothing for normal/precision modes
- **Calibration System**: 9-point hand-eye calibration for accurate mapping
- **Polynomial Mapping**: Higher-order correction for better accuracy

### ⚙️ Runtime Configuration UI
- **Live Adjustment**: Change settings without restarting
- **Sensitivity Profiles**: Precise, Balanced, Fast, Gaming, Accessibility
- **Quick Settings Panel**: Compact overlay for frequent adjustments
- **Profile Persistence**: Settings saved to JSON

### 🔧 Technical Improvements
- **Multi-threaded Hand Tracking**: Background processing for higher FPS
- **Dual Hand Tracking**: Support for two simultaneous hands
- **Gesture Trails**: Visual feedback for gesture paths
- **Fingertip Cursor**: Precise aiming indicator
- **Configuration Persistence**: All settings saved automatically

---

## Requirements
- Python 3.10+
- Webcam
- Windows (uses PyAutoGUI for OS input)

## Install
```bash
pip install -r requirements.txt
```

## Run
```bash
# Original version
python main.py

# Enhanced version
python enhanced_main.py
```

---

## Controls

### Global
| Key | Action |
|-----|--------|
| `m` | Toggle MOUSE/KEYBOARD mode |
| `c` | Open/close Configuration UI |
| `h` | Toggle Quick Settings panel |
| `k` | Start Calibration mode |
| `p` | Toggle Precision mode |
| `1-6` | Switch sensitivity profile (1=Precise, 2=Balanced, 3=Fast, 4=Gaming, 5=Accessibility) |
| `r` | Cancel calibration (in calibration mode) |
| `q` / `ESC` | Quit |

### Mouse Mode Gestures
| Gesture | Action |
|---------|--------|
| Point (index finger) | Move cursor |
| Pinch (thumb+index) | Left click / hold to drag |
| Pinch (thumb+middle) | Right click |
| Pinch (thumb+ring) | Middle click |
| Pinch (thumb+pinky) | Pinch zoom (with other hand) |
| Open hand + move up/down | Scroll |
| Peace sign (✌️) hold 1s | Switch to Keyboard mode |
| Swipe left/right | Switch virtual desktop |
| Swipe up | Task View |
| Swipe down | Show Desktop |
| Fist | (reserved) |
| Thumbs up | Show Desktop |
| Thumbs down | Task View |
| Gun (👉👈) | Screenshot |
| Call me (🤙) | App Switcher |

### Keyboard Mode Gestures
| Gesture | Action |
|---------|--------|
| Pinch over key | Type key |
| Peace sign (✌️) hold 1s | Switch to Mouse mode |
| Swipe left/right | Switch keyboard layer |
| Three fingers (☝️✌️🤟) | Function layer |
| Four fingers | Macros layer |
| Long press key | Secondary action (if defined) |

### Calibration Mode
1. Press `k` to start
2. Look at each target point as it appears
3. System collects samples automatically
4. Press `r` to cancel anytime
5. Calibration saves automatically on completion

---

## Configuration

### Sensitivity Profiles
| Profile | Pinch Threshold | Smoothing | Scroll Sens | Best For |
|---------|----------------|-----------|-------------|----------|
| Precise | 0.035 | 0.15 | 10 | Detailed work, design |
| Balanced | 0.045 | 0.30 | 15 | General use |
| Fast | 0.055 | 0.50 | 25 | Navigation, presentations |
| Gaming | 0.040 | 0.20 | 20 | Low latency, games |
| Accessibility | 0.060 | 0.40 | 8 | Easier gestures, motor impairments |

### Configuration Files
- `airtype_config.json` — Sensitivity profile and settings
- `airtype_calibration.json` — Hand-eye calibration data
- `airtype_macros.json` — Recorded macro sequences

---

## Architecture

```
enhanced_main.py          — Entry point, main loop, mode management
enhanced_config.py        — All tunable constants, profiles, persistence
enhanced_hand_tracker.py  — Multi-threaded MediaPipe wrapper, advanced gestures
enhanced_air_mouse.py     — Mouse control, multi-monitor, gestures, macros
enhanced_virtual_keyboard.py — Multi-layer keyboard, macros, customization
calibration.py            — Hand-eye calibration system
config_ui.py              — Runtime configuration overlay UI
```

### Key Classes
- `AdvancedHandTracker` — Threaded hand detection with gesture classification
- `DualHandGestureRecognizer` — Two-hand gesture recognition
- `EnhancedAirMouse` — Mouse control with multi-monitor, precision, edge scroll
- `EnhancedVirtualKeyboard` — Multi-layer keyboard with macros
- `CalibrationSystem` — 9-point calibration with homography/polynomial mapping
- `ConfigUI` — Full-screen configuration panel
- `QuickSettingsPanel` — Compact settings overlay

---

## Calibration

The calibration system maps your hand positions in the camera frame to screen coordinates.

### Automatic Calibration
1. Press `k` to start
2. A 3×3 grid of targets appears
3. Look at each target — system auto-collects samples
4. Progress bar shows completion
5. Results saved to `airtype_calibration.json`

### Calibration Methods
- **Homography** (perspective transform) — Best for planar mapping
- **Polynomial (degree 2/3)** — Better for lens distortion correction

### Accuracy
Typical accuracy: **< 10 pixels** average error after 9-point calibration.

---

## Macros

### Recording a Macro
1. Switch to Macros layer (four fingers gesture or keyboard layer switch)
2. Press `●Rec` key
3. Perform actions (clicks, keys, drags, scrolls)
4. Press `■Stop` to finish
5. Press `💾` to save with a name

### Playing a Macro
- Press the macro key (M1-M16) on the Macros layer
- Or assign to a gesture in configuration

### Macro Actions Supported
- Mouse move, click, drag
- Keyboard keys and hotkeys
- Scroll, zoom
- Delays between actions

---

## Multi-Monitor Support

Automatically detects all connected monitors on Windows.
- Cursor wraps between monitors at edges
- Edge scrolling works across monitor boundaries
- `Win+Arrow` window snapping respects monitor boundaries
- Virtual desktop switching works per-monitor

---

## Troubleshooting

### Low FPS
- Enable threading in Config UI (`USE_THREADING = True`)
- Lower camera resolution (640×480 default)
- Reduce `MAX_HANDS` to 1 if not using two-hand gestures

### Inaccurate Cursor
- Run calibration (`k` key)
- Adjust `PINCH_THRESHOLD` in Config UI
- Try Precision mode (`p` key)

### Gestures Not Recognized
- Ensure good lighting
- Keep hand within camera frame
- Adjust `MIN_DETECTION_CONF` / `MIN_TRACKING_CONF` in config
- Check MediaPipe version compatibility

### Camera Issues
- Change `CAM_INDEX` in config.py if multiple cameras
- Ensure no other app is using the camera
- Try different resolution in Config UI

---

## Extending

### Adding Custom Gestures
1. Add gesture classification in `enhanced_hand_tracker.py` → `_classify_gesture()`
2. Handle in `enhanced_main.py` → `_handle_mouse_mode()` or `_handle_keyboard_mode()`

### Adding Keyboard Layers
1. Define layout in `enhanced_virtual_keyboard.py` → `ALL_LAYOUTS`
2. Add to `KeyboardLayer` enum
3. Handle layer switching in gesture handlers

### Adding Macros
- Use `keyboard.start_macro_recording(name)` and `keyboard.stop_macro_recording()`
- Macros stored in `airtype_macros.json`

---

## Performance Tips

| Setting | Impact | Recommendation |
|---------|--------|----------------|
| `CAM_W` / `CAM_H` | Higher = better tracking, lower FPS | 640×480 or 1280×720 |
| `MODEL_COMPLEXITY` | 0=fast, 1=balanced, 2=accurate | 1 for most cases |
| `USE_THREADING` | Enables background processing | Keep ON |
| `MAX_HANDS` | 1 or 2 | 1 unless using two-hand gestures |
| `SMOOTHING` | Lower = responsive, higher = stable | 0.15-0.5 depending on use case |

---

## License
MIT License — feel free to modify and distribute.

---

## Credits
- **MediaPipe** — Google's hand tracking solution
- **OpenCV** — Computer vision library
- **PyAutoGUI** — Cross-platform GUI automation
- **NumPy** — Numerical computing