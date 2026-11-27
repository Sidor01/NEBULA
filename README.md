# NEBULA — ASCII Jellyfish Desktop Pet (prototype 0.1)

A small macOS desktop pet rendered from live ASCII characters. The window is frameless,
transparent and kept above normal windows. The jellyfish has an animated ASCII dome,
independently swaying tentacles, a cyan/violet/pink palette and a subtle glow.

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
- Right-click the jellyfish and choose **Quit NEBULA** to close it.
- Press `Esc` or `Q` while the window has keyboard focus to quit.

## Prototype notes

This is the first visual/animation prototype. It deliberately uses a transparent
window with no starfield or aquarium background. The jellyfish is drawn live from
text glyphs; it is not a pre-rendered image.

Not implemented yet:
- collision detection against other macOS windows
- interaction with the pointer beyond dragging
- menu-bar controls and launch-at-login
- persistence of position/settings

macOS window-management APIs have restrictions, so window collision support will
need a separate implementation and testing on the target macOS version.
