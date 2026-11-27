"""Frames of other on-screen macOS windows, used as obstacles for NEBULA.

Reads only bounds/PID/layer/alpha, so no Screen Recording permission is needed
(window titles would need it). Coordinates: global points, top-left origin of
the primary display, y down, same as Qt on macOS.
"""

import os

from geometry import Rect

try:
    import Quartz
except ImportError:
    Quartz = None

AVAILABLE = Quartz is not None

MIN_SIZE = 60  # skips tiny helper windows


def visible_windows():
    """Return ``[(window_id, Rect), ...]`` front-to-back.

    Normal (layer 0) windows of other processes on the current Space, minus
    windows fully covered by a single window in front of them.
    """
    if Quartz is None:
        return []

    own_pid = os.getpid()
    infos = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly
        | Quartz.kCGWindowListExcludeDesktopElements,
        Quartz.kCGNullWindowID,
    )
    windows = []
    for info in infos or []:
        if (
            info.get(Quartz.kCGWindowLayer, 0) != 0
            or info.get(Quartz.kCGWindowOwnerPID) == own_pid
            or info.get(Quartz.kCGWindowAlpha, 1.0) <= 0.01
        ):
            continue
        bounds = info.get(Quartz.kCGWindowBounds)
        if not bounds or bounds["Width"] < MIN_SIZE or bounds["Height"] < MIN_SIZE:
            continue
        x, y = bounds["X"], bounds["Y"]
        rect = Rect(x, y, x + bounds["Width"], y + bounds["Height"])
        if any(front.contains(rect) for _, front in windows):
            continue
        windows.append((int(info[Quartz.kCGWindowNumber]), rect))
    return windows


if __name__ == "__main__":
    for window_id, rect in visible_windows():
        print(window_id, tuple(round(v) for v in rect))
