"""Swimming physics for the jellyfish's bell.

Qt-free. Position is the pet window's top-left corner in global screen points.
"""

import math
import random

from geometry import Rect

# Bell (dome) box, relative to the window; it is what bounces off screen edges.
BELL_HALF_W = 188.0
BELL_TOP = 58.0
BELL_BOTTOM = 280.0

SINK_ACCEL = 18.0            # px/s²
DRAG = 0.9                   # velocity damping, 1/s
FIRST_PULSE_DELAY = 1.0      # s
PULSE_SPEED = 90.0           # px/s
PULSE_JITTER = (0.75, 1.15)  # random factor on PULSE_SPEED
PULSE_LIFT = 10.0            # px/s
PULSE_INTERVAL = (2.2, 4.0)  # s
PULSE_DURATION = 0.7         # s, visible bell squeeze
DOWNWARD_PULSE = 0.4         # jellyfish sink to go down; pulses barely push down
TARGET_TIME = (10.0, 22.0)   # s spent heading for one wander target
TARGET_REACHED = 90.0        # px
TARGET_MARGIN = (218.0, 140.0, 180.0)  # px from screen edge: sides, top, bottom
BOUNCE = 0.45                # restitution: screen sides and top
LAND_BOUNCE = 0.25           # restitution: landing on the screen bottom
REST_SPEED = 25.0            # px/s; slower landings stop instead of bouncing
MAX_FLING = 1200.0           # px/s
STARTLE_SPEED = 220.0        # px/s jet away from a poke or a fast pointer
STARTLE_COOLDOWN = 1.2       # s
SHY_RADIUS = 120.0           # px around the bell where a fast pointer startles
SHY_POINTER_SPEED = 1500.0   # px/s; slower pointers can approach and grab


class Swimmer:
    def __init__(self, x, y, window_width, now):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.half_window = window_width / 2
        self.target = None
        self.target_until = 0.0
        self.next_pulse = now + FIRST_PULSE_DELAY
        self.pulse_started = -math.inf
        self.last_startle = -math.inf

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

    def fling(self, vx, vy):
        speed = math.hypot(vx, vy)
        scale = min(1.0, MAX_FLING / speed) if speed else 0.0
        self.vx, self.vy = vx * scale, vy * scale

    def startle(self, px, py, now):
        """Contract the bell and jet away from the point (px, py)."""
        if now - self.last_startle < STARTLE_COOLDOWN:
            return
        cx, cy = self.bell().center
        dx, dy = cx - px, cy - py
        dist = math.hypot(dx, dy)
        if dist < 1.0:
            dx, dy, dist = 0.0, -1.0, 1.0
        self.vx += dx / dist * STARTLE_SPEED
        self.vy += dy / dist * STARTLE_SPEED
        self.pulse_started = self.last_startle = now
        self.next_pulse = now + random.uniform(*PULSE_INTERVAL)

    def notice_pointer(self, px, py, speed, now):
        """Startle when the pointer moves fast close to the bell."""
        if speed >= SHY_POINTER_SPEED and self.bell().distance_to(px, py) <= SHY_RADIUS:
            self.startle(px, py, now)

    def step(self, now, dt, screen):
        self._swim(now, screen)

        self.vy += SINK_ACCEL * dt
        damping = math.exp(-DRAG * dt)
        self.vx *= damping
        self.vy *= damping

        self.x += self.vx * dt
        self.y += self.vy * dt
        self._keep_inside(screen)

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
            self.vy = -self.vy * LAND_BOUNCE if self.vy > REST_SPEED else 0.0

    def _swim(self, now, screen):
        """Every few seconds, contract the bell and push toward the target."""
        if now < self.next_pulse:
            return

        cx, cy = self.bell().center
        if self._needs_new_target(now, cx, cy):
            self._pick_target(now, screen)

        dx, dy = self.target[0] - cx, self.target[1] - cy
        dist = max(1.0, math.hypot(dx, dy))
        ux, uy = dx / dist, dy / dist
        if uy > 0:
            uy *= DOWNWARD_PULSE

        strength = PULSE_SPEED * random.uniform(*PULSE_JITTER)
        self.vx += ux * strength
        self.vy += uy * strength - PULSE_LIFT
        self.pulse_started = now
        self.next_pulse = now + random.uniform(*PULSE_INTERVAL)

    def _needs_new_target(self, now, cx, cy):
        return (
            self.target is None
            or now > self.target_until
            or math.hypot(self.target[0] - cx, self.target[1] - cy) < TARGET_REACHED
        )

    def _pick_target(self, now, screen):
        side, top, bottom = TARGET_MARGIN
        lo_x, hi_x = screen.left + side, screen.right - side
        lo_y, hi_y = screen.top + top, screen.bottom - bottom
        self.target = (
            random.uniform(lo_x, max(lo_x, hi_x)),
            random.uniform(lo_y, max(lo_y, hi_y)),
        )
        self.target_until = now + random.uniform(*TARGET_TIME)
