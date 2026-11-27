# NEBULA — ASCII Jellyfish Desktop Pet

A small macOS desktop pet rendered from live ASCII characters. 

## Requirements

- macOS
- Python 3.10 or newer
- `pip`

## Run

Open Terminal in this folder and run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Controls

- Drag with the left mouse button to move NEBULA.
- Release a drag while still moving to throw it; it glides and bounces off
  the screen edges.
- Click (without dragging) to poke it: the bell contracts and it jets away.
- Move the pointer quickly near the bell and it gets startled the same way;
  a slow approach doesn't scare it, so it can still be grabbed.
- On launch, the camera starts above the bell while the jellyfish grows from a
  seed, then spirals down to the side view. Right-click → **Replay intro**
  plays it again.
- Right-click the jellyfish and choose **Quit NEBULA** to close it.
- Right-click → **Swim around** (or press `S`) toggles autonomous swimming.
  Throwing, poking and startling need it on.
- Right-click → **Shy of the pointer** toggles startling at fast pointer moves.
- Right-click → **High-contrast outline** (or press `C`) toggles a thin dark
  outline and bolder glyphs, which keep NEBULA readable over white/light
  windows. It is on by default.
- Press `Esc` or `Q` while the window has keyboard focus to quit.
