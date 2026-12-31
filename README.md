# AirType

Contactless mouse + virtual keyboard using a webcam and MediaPipe hand tracking.

## What it does

- **Air Mouse**: move the OS cursor with your index finger, pinch to click/drag, scroll with open-hand movement.
- **Virtual Keyboard**: a QWERTY keyboard overlay on the webcam feed — hover to highlight keys, pinch to type.
- Supports **Space**, **Backspace**, **Enter**, **Shift** (one-shot) and **Caps Lock**.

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
python main.py
```

## Controls

| Action | How |
|---|---|
| Move cursor | Point with index finger (mouse mode) |
| Left click | Pinch thumb + index finger |
| Right click | Pinch thumb + middle finger |
| Drag | Hold pinch and move |
| Scroll | Open hand, move up/down |
| Type a key | Pinch over a key (keyboard mode) |
| Switch mode | Press `m` on physical keyboard |
| Quit | Press `q` or `ESC` |

## Project Structure

```
main.py              — Entry point and event loop
config.py            — All tunable constants
hand_tracker.py      — MediaPipe hand detection + gesture classification
air_mouse.py         — Cursor control, click, drag, scroll
virtual_keyboard.py  — On-screen keyboard rendering + typing
requirements.txt     — Python dependencies
```

## Tuning

Edit `config.py` to adjust:

- `PINCH_THRESHOLD` — sensitivity for pinch detection (lower = tighter pinch required)
- `SMOOTHING` — cursor smoothing factor (lower = smoother but laggier)
- `CLICK_DEBOUNCE_S` / `TYPE_DEBOUNCE_S` — minimum time between actions
- `CAM_INDEX` — camera index if you have multiple webcams

## Known Limitations

- Single-hand tracking only
- Keyboard types lowercase/uppercase letters and digits — no symbols row
- PyAutoGUI failsafe aborts if mouse reaches a screen corner (configurable in `config.py`)
