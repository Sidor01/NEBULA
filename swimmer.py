"""Swimming and window-collision physics for the jellyfish's bell.

Qt-free. Position is the pet window's top-left corner in global screen points;
obstacles are ``(window_id, Rect)`` pairs, front-to-back.
"""

import math
import random

from geometry import Rect

# Bell (dome) collision box, relative to the window. Tentacles are excluded so
# they can drape over other windows.
BELL_HALF_W = 188.0
BELL_TOP = 58.0
BELL_BOTTOM = 280.0

SINK_ACCEL = 18.0            # px/s²
DRAG = 0.9                   # velocity damping, 1/s
PULSE_SPEED = 90.0           # px/s
PULSE_LIFT = 10.0            # px/s
PULSE_INTERVAL = (2.2, 4.0)  # s
PULSE_DURATION = 0.7         # s, visible bell squeeze
DOWNWARD_PULSE = 0.4         # jellyfish sink to go down; pulses barely push down
TARGET_TIME = (10.0, 22.0)   # s spent heading for one wander target
TARGET_REACHED = 90.0        # px
TARGET_MARGIN = (218.0, 140.0, 180.0)  # px from screen edge: sides, top, bottom
BOUNCE = 0.45                # restitution: walls, window sides/bottoms
LAND_BOUNCE = 0.25           # restitution: landing on a window top
REST_SPEED = 25.0            # px/s; slower landings stop instead of bouncing
PUSH_LIMIT = 90.0            # deeper overlaps float in front instead of shoving
SHOVE_SPEED = 60.0           # px/s


class Swimmer:
    def __init__(self, x, y, window_width, now):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.half_window = window_width / 2
        self.grounded = False
        self.in_front_of = set()  # ids of windows the bell floats in front of
        self.target = None
        self.target_until = 0.0
        self.next_pulse = now + 1.0
        self.pulse_started = -math.inf

    def bell(self):
        cx = self.x + self.half_window
        return Rect(cx - BELL_HALF_W, self.y + BELL_TOP, cx + BELL_HALF_W, self.y + BELL_BOTTOM)

    def squeeze(self, now):
        """Bell contraction, 0..1, while a swim pulse is in progress."""
        age = now - self.pulse_started
        if not 0.0 <= age <= PULSE_DURATION:
            return 0.0
        return math.sin(math.pi * age / PULSE_DURATION)

    def place(self, x, y):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0

    def adopt_overlaps(self, obstacles):
        """Float in front of every window the bell overlaps right now, so a
        drop/startup/toggle never ejects the pet from a window it is on."""
        bell = self.bell()
        self.in_front_of = {wid for wid, rect in obstacles if bell.overlaps(rect)}

    def step(self, now, dt, obstacles, screen):
        self._resolve_intrusions(obstacles)
        self._swim(now, screen)

        self.vy += SINK_ACCEL * dt
        damping = math.exp(-DRAG * dt)
        self.vx *= damping
        self.vy *= damping

        solids = [rect for wid, rect in obstacles if wid not in self.in_front_of]
        self.grounded = False
        self._move(self.vx * dt, 0.0, solids)
        self._move(0.0, self.vy * dt, solids)
        self._keep_inside(screen)

    def _resolve_intrusions(self, obstacles):
        """Handle windows that moved or opened onto the bell.

        The bell never moves into a solid window itself, so any fresh overlap
        came from the window. Shallow: shove the bell out. Deep (a window
        opened on top of it): float in front of that window.
        """
        solids = [(wid, rect) for wid, rect in obstacles if wid not in self.in_front_of]
        overlapped = set()
        for wid, rect in obstacles:
            if not self.bell().overlaps(rect):
                continue
            if wid in self.in_front_of or not self._shove_out_of(wid, rect, solids):
                overlapped.add(wid)
        self.in_front_of = overlapped

    def _shove_out_of(self, wid, rect, solids):
        """Push the bell out of ``rect`` the shortest way; False if impossible."""
        bell = self.bell()
        depth, sx, sy = min(
            (bell.right - rect.left, -1, 0),
            (rect.right - bell.left, 1, 0),
            (bell.bottom - rect.top, 0, -1),
            (rect.bottom - bell.top, 0, 1),
        )
        if depth > PUSH_LIMIT:
            return False

        old = self.x, self.y
        self.x += sx * depth
        self.y += sy * depth
        bell = self.bell()
        if any(bell.overlaps(other) for oid, other in solids if oid != wid):
            self.x, self.y = old
            return False

        self.vx += sx * SHOVE_SPEED
        self.vy += sy * SHOVE_SPEED
        return True

    def _move(self, dx, dy, solids):
        """Move along one axis, stopping at solids the bell was not already in."""
        before = self.bell()
        self.x += dx
        self.y += dy
        for rect in solids:
            bell = self.bell()
            if before.overlaps(rect) or not bell.overlaps(rect):
                continue
            if dx > 0:
                self.x -= bell.right - rect.left
                self.vx = -abs(self.vx) * BOUNCE
            elif dx < 0:
                self.x += rect.right - bell.left
                self.vx = abs(self.vx) * BOUNCE
            elif dy > 0:
                self.y -= bell.bottom - rect.top
                self._land()
            else:
                self.y += rect.bottom - bell.top
                self.vy = abs(self.vy) * BOUNCE

    def _keep_inside(self, screen):
        bell = self.bell()
        if bell.left < screen.left:
            self.x += screen.left - bell.left
            self.vx = abs(self.vx) * BOUNCE
        elif bell.right > screen.right:
            self.x -= bell.right - screen.right
            self.vx = -abs(self.vx) * BOUNCE
        if bell.top < screen.top:
            self.y += screen.top - bell.top
            self.vy = abs(self.vy) * BOUNCE
        elif bell.bottom > screen.bottom:
            self.y -= bell.bottom - screen.bottom
            self._land()

    def _land(self):
        self.vy = -self.vy * LAND_BOUNCE if self.vy > REST_SPEED else 0.0
        self.grounded = True

    def _swim(self, now, screen):
        """Every few seconds, contract the bell and push toward the target."""
        if now < self.next_pulse:
            return

        cx, cy = self.bell().center
        if (
            self.target is None
            or now > self.target_until
            or math.hypot(self.target[0] - cx, self.target[1] - cy) < TARGET_REACHED
        ):
            self._pick_target(now, screen)

        dx, dy = self.target[0] - cx, self.target[1] - cy
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        if uy > 0:
            uy *= DOWNWARD_PULSE
        if self.grounded and dy > 0:
            # Resting on a window, target below: slide off sideways.
            ux, uy = (1.0 if dx >= 0 else -1.0), -0.35

        strength = PULSE_SPEED * random.uniform(0.75, 1.15)
        self.vx += ux * strength
        self.vy += uy * strength - PULSE_LIFT
        self.pulse_started = now
        self.next_pulse = now + random.uniform(*PULSE_INTERVAL)

    def _pick_target(self, now, screen):
        side, top, bottom = TARGET_MARGIN
        lo_x, hi_x = screen.left + side, screen.right - side
        lo_y, hi_y = screen.top + top, screen.bottom - bottom
        self.target = (
            random.uniform(lo_x, max(lo_x, hi_x)),
            random.uniform(lo_y, max(lo_y, hi_y)),
        )
        self.target_until = now + random.uniform(*TARGET_TIME)
