"""Opening shot: the camera starts above the bell, the jellyfish grows from a
seed and the camera spirals down to the side view the pet then lives in.

The jellyfish is rebuilt as a 3D glyph cloud (the dome as a surface of
revolution, tentacles hanging in a ring) and projected through an orbiting
camera. The shot ends exactly in the side view and cross-fades into the
regular 2D drawing.
"""

import math

from PySide6.QtGui import QColor, QFont

from art import (
    CELL_H,
    CELL_W,
    CORE_LINES,
    CORE_ROW_H,
    CORE_TOP,
    DOME_RX,
    DOME_RY,
    DOME_TOP,
    RIM_COLOR,
    RIM_DEPTH,
    TENTACLE_ATTACH_Y,
    TENTACLE_STEP,
    TENTACLES,
    JellyfishArt,
    dome_glyph,
    dome_half_width,
    gradient_color,
    tentacle_sway,
)

SECONDS = 5.0
TURNS = 1.25             # camera revolutions during the descent
GROW_END = 0.55          # share of the intro spent growing
SPIRAL = (0.08, 0.88)    # share of the intro the camera descends in
FADE_START = 0.88        # cross-fade into the 2D drawing from here on
FADE_IN_END = 0.1        # the seed fades in over this share
PERSPECTIVE = 1100.0     # px; camera distance while looking down
PIVOT_Y = 175.0          # window y the camera orbits around (bell center)
TENTACLE_RING = 155.0    # px; radius tentacles hang from
DOME_SPACING = 10.0      # px between glyphs along a dome ring
MIN_FONT_SCALE = 0.35


def _clamp01(v):
    return min(1.0, max(0.0, v))


def _smoothstep(v):
    return v * v * (3 - 2 * v)


def _ease_out_back(v, overshoot=1.6):
    v -= 1
    return 1 + v * v * ((overshoot + 1) * v + overshoot)


def _stroke_glyph(dx, dy):
    """Glyph for a line segment going (dx, dy) on screen."""
    if abs(dx) < 1.5 and abs(dy) < 1.5:
        return "."  # seen end-on
    if abs(dy) >= 2 * abs(dx):
        return "|"
    if abs(dx) >= 2 * abs(dy):
        return "-"
    return "\\" if dx * dy > 0 else "/"


class Camera:
    """Orbits the bell; ``pitch`` is 90° looking straight down, 0° side-on."""

    def __init__(self, yaw, pitch, scale, anchor_x, anchor_y):
        self.cos_yaw, self.sin_yaw = math.cos(yaw), math.sin(yaw)
        self.cos_pitch, self.sin_pitch = math.cos(pitch), math.sin(pitch)
        self.scale = scale
        self.anchor_x, self.anchor_y = anchor_x, anchor_y
        self.perspective = self.sin_pitch / PERSPECTIVE  # flat at the side view

    def toward(self, x, h, z):
        """Component of a world vector pointing at the camera."""
        return h * self.sin_pitch + (z * self.cos_yaw - x * self.sin_yaw) * self.cos_pitch

    def project(self, x, h, z):
        """World point -> (screen x, screen y, depth toward the camera).

        ``x`` right, ``h`` up from the pivot, ``z`` toward the side-view camera.
        """
        x1 = x * self.cos_yaw + z * self.sin_yaw
        z1 = z * self.cos_yaw - x * self.sin_yaw
        up = h * self.cos_pitch - z1 * self.sin_pitch
        depth = self.toward(x, h, z)
        f = self.scale / (1.0 - depth * self.scale * self.perspective)
        return self.anchor_x + x1 * f, self.anchor_y - up * f, depth


def camera_at(progress, width, height):
    grow = _ease_out_back(_clamp01(progress / GROW_END))
    start, end = SPIRAL
    turn = _smoothstep(_clamp01((progress - start) / (end - start)))
    pitch = (1 - turn) * math.pi / 2
    return Camera(
        yaw=(1 - turn) * TURNS * 2 * math.pi,
        pitch=pitch,
        scale=max(0.02, grow),
        anchor_x=width / 2,
        anchor_y=PIVOT_Y + (height / 2 - PIVOT_Y) * math.sin(pitch),
    )


class IntroArt(JellyfishArt):
    def __init__(self):
        super().__init__()
        self.progress = None  # 0..1 while the intro plays, None afterwards

    def _draw_jellyfish(self, p, size, t, squeeze):
        if self.progress is None:
            super()._draw_jellyfish(p, size, t, squeeze)
            return

        fade = _clamp01((self.progress - FADE_START) / (1 - FADE_START))
        if fade < 1:
            p.save()
            p.setOpacity((1 - fade) * _clamp01(self.progress / FADE_IN_END))
            self._draw_3d(p, camera_at(self.progress, size.width(), size.height()), t)
            p.restore()
        if fade > 0:
            p.save()
            p.setOpacity(fade)
            super()._draw_jellyfish(p, size, t, squeeze)
            p.restore()

    def _draw_3d(self, p, camera, t):
        font = QFont(p.font())
        font.setPointSizeF(font.pointSizeF() * max(MIN_FONT_SCALE, min(1.0, camera.scale)))
        p.setFont(font)

        glyphs = []  # (depth, x, y, char, color)
        _add_dome(glyphs, camera, t)
        _add_rim(glyphs, camera, t)
        _add_core(glyphs, camera, t)
        _add_tentacles(glyphs, camera, t)

        glyphs.sort(key=lambda g: g[0])  # far to near
        for depth, x, y, char, color in glyphs:
            color.setAlpha(int(color.alpha() * _depth_shade(depth)))
            self._draw_glyph(p, x, y, char, color)


def _depth_shade(depth):
    return min(1.0, max(0.35, 0.7 + depth / 600))


def _faces_camera(camera, x, h, z):
    """Whether the dome surface at (x, h, z) faces the camera (ellipsoid normal)."""
    center_h = PIVOT_Y - (DOME_TOP + DOME_RY)
    return camera.toward(x / DOME_RX**2, (h - center_h) / DOME_RY**2, z / DOME_RX**2) >= 0


def _add_dome(glyphs, camera, t):
    rows = int((DOME_RY + 5) / CELL_H)
    for row in range(rows):
        y = DOME_TOP + row * CELL_H
        radius = dome_half_width(row * CELL_H / DOME_RY, DOME_RX)
        count = max(1, round(2 * math.pi * radius / DOME_SPACING))
        for k in range(count):
            angle = 2 * math.pi * k / count + row * 0.37
            x, h, z = radius * math.cos(angle), PIVOT_Y - y, radius * math.sin(angle)
            if not _faces_camera(camera, x, h, z):
                continue
            point = camera.project(x, h, z)
            shimmer = 0.78 + 0.22 * math.sin(t * 2.8 + row * 0.16 + k * 0.22)
            char = dome_glyph(row, k, 0.0, False, t)
            glyphs.append((point[2], point[0], point[1], char, gradient_color(y, int(190 * shimmer))))


def _add_rim(glyphs, camera, t):
    y = DOME_TOP + DOME_RY * RIM_DEPTH
    count = round(2 * math.pi * DOME_RX / CELL_W)
    for k in range(count):
        angle = 2 * math.pi * k / count
        x, z = DOME_RX * math.cos(angle), DOME_RX * math.sin(angle)
        if not _faces_camera(camera, x, PIVOT_Y - y, z):
            continue
        h = PIVOT_Y - y - math.sin(k * 0.32 + t * 2.2) * 3
        point = camera.project(x, h, z)
        glyphs.append((point[2], point[0], point[1], "~" if k % 3 == 0 else "-", QColor(RIM_COLOR)))


def _add_core(glyphs, camera, t):
    for row, line in enumerate(CORE_LINES):
        chars = line.strip()
        y = CORE_TOP + row * CORE_ROW_H + math.sin(t * 2 + row) * 2
        radius = len(chars) * CELL_W / 2
        count = len(chars) * 2
        for k in range(count):
            angle = 2 * math.pi * k / count
            point = camera.project(radius * math.cos(angle), PIVOT_Y - y, radius * math.sin(angle))
            color = QColor(255, 139 + int(35 * math.sin(t + k)), 220, 205)
            glyphs.append((point[2], point[0], point[1], chars[k % len(chars)], color))


def _add_tentacles(glyphs, camera, t):
    for i, (offset, length, phase) in enumerate(TENTACLES):
        # Same x as the 2D side view; alternate strands hang in front / behind.
        z0 = math.sqrt(max(0.0, TENTACLE_RING**2 - offset**2)) * (1 if i % 2 else -1)
        steps = int(length / TENTACLE_STEP)
        prev = None
        for step in range(steps):
            u = step / max(1, steps - 1)
            y = TENTACLE_ATTACH_Y + u * length
            drift = math.sin(t * 0.8 + phase * 1.7 + u * 4) * (6 + 20 * u)
            point = camera.project(offset + tentacle_sway(i, phase, u, t), PIVOT_Y - y, z0 + drift)
            if prev is not None:
                char = "~" if step % 6 == 3 else _stroke_glyph(point[0] - prev[0], point[1] - prev[1])
                color = gradient_color(y, int(205 * (1 - 0.35 * u)))
                glyphs.append((point[2], point[0], point[1], char, color))
            prev = point
