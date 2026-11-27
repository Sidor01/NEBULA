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

- Drag with the left mouse button to move NEBULA. Dropping it on top of a
  window makes it float in front of that window instead of bumping into it.
- Right-click the jellyfish and choose **Quit NEBULA** to close it.
- Right-click → **Swim around** (or press `S`) toggles autonomous swimming.
- Right-click → **Bump into windows** toggles collisions with other windows.
- Right-click → **High-contrast outline** (or press `C`) toggles a thin dark
  outline and bolder glyphs, which keep NEBULA readable over white/light
  windows. It is on by default.
- Press `Esc` or `Q` while the window has keyboard focus to quit.
<<<<<<< HEAD
=======

## Prototype notes

This is the first visual/animation prototype. It deliberately uses a transparent
window with no starfield or aquarium background. The jellyfish is drawn live from
text glyphs; it is not a pre-rendered image.

## Code layout

- `main.py`: the window, input, menu and frame loop
- `art.py`: the jellyfish drawing and high-contrast outline
- `swimmer.py`: swimming and collision physics (no Qt)
- `window_obstacles.py`: frames of other macOS windows via Quartz
- `geometry.py`: the `Rect` type shared by the above

Not implemented yet:
- interaction with the pointer beyond dragging
- menu-bar controls and launch-at-login
- persistence of position/settings
>>>>>>> 3a39848 (feat: add movement and bounce of obstacles)
