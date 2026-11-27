"""The jellyfish, drawn live from text glyphs with QPainter."""

import math

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

CELL_W, CELL_H = 8.0, 14.0  # monospace glyph cell at Menlo 10

# Layout in window coordinates (y down), shared with the 3D intro.
DOME_TOP = 72.0
DOME_RX, DOME_RY = 190.0, 205.0
RIM_DEPTH = 0.96  # rim height as a fraction of DOME_RY
TENTACLE_ATTACH_Y = 265.0
TENTACLE_STEP = 11.0
CORE_TOP = 235.0
CORE_ROW_H = 17.0

DOME_GLYPHS = "01|/\\~:;+=*%#@"
CORE_LINES = (
    "  .:;+=*#%#*+=;:.  ",
    " .+%@@&&%%&&@@%+. ",
    "  =#%&@&&&&@&%#=  ",
    "   :+*##%%##*+:   ",
)
# (x offset from center, length, phase)
TENTACLES = (
    (-142, 390, 0.3), (-112, 475, 1.2), (-82, 420, 2.1),
    (-53, 545, 0.7), (-25, 485, 2.8), (5, 565, 1.7),
    (35, 465, 0.2), (64, 535, 2.4), (94, 440, 1.0),
    (124, 500, 3.0), (151, 385, 1.5),
)
# Vertical palette: (fraction of GRADIENT_HEIGHT, rgb).
GRADIENT = (
    (0.00, (80, 225, 245)),
    (0.38, (93, 120, 255)),
    (0.66, (222, 91, 207)),
    (1.00, (105, 215, 235)),
)
GRADIENT_HEIGHT = 610.0
RIM_COLOR = QColor(84, 220, 244, 145)

# Glyph alpha: every glyph is lifted toward opaque by GLYPH_LIFT/255 so faint
# ones stay visible; outlined mode adds OUTLINED_BOOST on top.
GLYPH_LIFT = 55
OUTLINED_BOOST = 45

# Outline keeps the pastel glyphs readable on light windows. It is a darkened
# copy of the glyphs themselves, so each keeps its hue.
OUTLINE_DARKEN = QColor(0, 0, 0, 175)  # alpha = darkening strength
OUTLINE_OPACITY = 0.85
# In device pixels: the outline stays 1px thin on Retina.
OUTLINE_OFFSETS = (
    (-1, 0), (1, 0), (0, -1), (0, 1),
    (-1, -1), (1, -1), (-1, 1), (1, 1),
)


def gradient_color(y, alpha):
    f = min(1.0, max(0.0, y / GRADIENT_HEIGHT))
    for (f0, rgb0), (f1, rgb1) in zip(GRADIENT, GRADIENT[1:]):
        if f <= f1:
            k = (f - f0) / (f1 - f0)
            return QColor(*(round(a + (b - a) * k) for a, b in zip(rgb0, rgb1)), alpha)


def dome_half_width(depth, rx):
    """Dome cross-section radius; ``depth`` is 0 at the apex, 1 at the rim."""
    half_width = rx * math.sqrt(max(0.0, 1.0 - (1.0 - depth) ** 2))
    if depth > 0.98:
        half_width *= max(0.0, (1.0 - depth) * 45)  # taper the lowest row
    return half_width


def tentacle_sway(i, phase, u, t):
    """Sideways offset of tentacle ``i`` at ``u`` (0 at the bell, 1 at the tip)."""
    return (
        math.sin(t * (1.0 + i * 0.035) + phase + u * 5.2) * (9 + 32 * u)
        + math.sin(t * 0.63 + phase * 2 + u * 8) * 8 * u
    )


def dome_glyph(row, col, edge, left_side, t):
    """Glyph for a dome cell; ``edge`` is 0 at the center line, 1 at the rim."""
    if edge > 0.94:
        return "/" if left_side else "\\"
    if edge > 0.78:
        index = row + col * 3
    else:
        wave = math.sin(col * 0.71 + row * 0.39 + t * 1.3)
        noise = math.sin(col * 1.7 - row * 0.83 + t * 0.7)
        index = int(abs(wave * 4 + noise * 3) + row * 2 + col)
    return DOME_GLYPHS[index % len(DOME_GLYPHS)]


class JellyfishArt:
    def __init__(self):
        self.outlined = True
        self.font = QFont("Menlo", 10)
        self.font.setStyleHint(QFont.StyleHint.Monospace)
        self.font.setFixedPitch(True)
        self.bold_font = QFont(self.font)
        self.bold_font.setBold(True)
        self._layers = None
        self._layers_key = None

    def paint(self, painter, size, t, squeeze):
        """Draw onto ``painter``; ``size`` is the target's logical size."""
        if self.outlined:
            self._paint_outlined(painter, size, t, squeeze)
        else:
            self._paint_scene(painter, size, t, squeeze)

    def _paint_outlined(self, painter, size, t, squeeze):
        """Render offscreen, stamp a darkened copy at 1px offsets, colors on top."""
        dpr = painter.device().devicePixelRatioF()
        layer, outline = self._offscreen_layers(size, dpr)

        layer.fill(Qt.GlobalColor.transparent)
        layer_painter = QPainter(layer)
        self._paint_scene(layer_painter, size, t, squeeze)
        layer_painter.end()

        outline.fill(Qt.GlobalColor.transparent)
        outline_painter = QPainter(outline)
        outline_painter.drawImage(0, 0, layer)
        outline_painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        outline_painter.fillRect(outline.rect(), OUTLINE_DARKEN)
        outline_painter.end()

        pixel = 1.0 / dpr
        painter.setOpacity(OUTLINE_OPACITY)
        for dx, dy in OUTLINE_OFFSETS:
            painter.drawImage(QPointF(dx * pixel, dy * pixel), outline)
        painter.setOpacity(1.0)
        painter.drawImage(0, 0, layer)

    def _offscreen_layers(self, size, dpr):
        key = (round(size.width() * dpr), round(size.height() * dpr), dpr)
        if key != self._layers_key:
            self._layers = tuple(self._new_image(*key) for _ in range(2))
            self._layers_key = key
        return self._layers

    @staticmethod
    def _new_image(width, height, dpr):
        image = QImage(width, height, QImage.Format.Format_ARGB32_Premultiplied)
        image.setDevicePixelRatio(dpr)
        return image

    def _paint_scene(self, p, size, t, squeeze):
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(self.bold_font if self.outlined else self.font)
        p.translate(math.sin(t * 0.55) * 5, math.sin(t * 0.8) * 3)  # breathing drift
        self._draw_jellyfish(p, size, t, squeeze)

    def _draw_jellyfish(self, p, size, t, squeeze):
        cx = size.width() / 2
        self._draw_dome(p, cx, t, squeeze)
        self._draw_tentacles(p, cx, t)
        self._draw_core(p, cx, t)

    def _draw_glyph(self, p, x, y, char, color):
        """Draw one glyph; adjusts ``color``'s alpha in place."""
        alpha = color.alpha()
        if self.outlined:
            alpha = min(255, alpha + OUTLINED_BOOST)
        color.setAlpha(alpha + (255 - alpha) * GLYPH_LIFT // 255)
        p.setPen(color)
        p.drawText(QPoint(round(x), round(y)), char)

    def _draw_dome(self, p, cx, t, squeeze):
        rx = DOME_RX * (1.0 + 0.018 * math.sin(t * 2.0) - 0.07 * squeeze)
        ry = DOME_RY * (1.0 + 0.012 * math.sin(t * 1.6 + 0.8) + 0.03 * squeeze)

        rows = int((ry + 5) / CELL_H)
        cols = int((2 * rx + 10) / CELL_W)
        for row in range(rows):
            y = DOME_TOP + row * CELL_H
            half_width = dome_half_width(row * CELL_H / ry, rx)
            for col in range(cols):
                dx = (col - cols / 2) * CELL_W
                if abs(dx) > half_width:
                    continue
                char = dome_glyph(row, col, abs(dx) / max(1.0, half_width), dx < 0, t)
                shimmer = 0.78 + 0.22 * math.sin(t * 2.8 + row * 0.16 + col * 0.22)
                self._draw_glyph(p, cx + dx, y, char, gradient_color(y, int(190 * shimmer)))

        rim_y = DOME_TOP + ry * RIM_DEPTH
        p.setPen(RIM_COLOR)
        for i in range(-23, 24):
            y = rim_y + math.sin(i * 0.32 + t * 2.2) * 3
            p.drawText(QPoint(round(cx + i * CELL_W), round(y)), "~" if i % 3 == 0 else "-")

    def _draw_tentacles(self, p, cx, t):
        for i, (offset, length, phase) in enumerate(TENTACLES):
            steps = int(length / TENTACLE_STEP)
            prev_x = None
            for step in range(steps):
                u = step / max(1, steps - 1)  # 0 at the bell, 1 at the tip
                y = TENTACLE_ATTACH_Y + u * length
                x = cx + offset + tentacle_sway(i, phase, u, t)
                if prev_x is not None:
                    dx = x - prev_x
                    char = "\\" if dx < -1.5 else "/" if dx > 1.5 else "|"
                    if step % 6 == 3:
                        char = "~"
                    color = gradient_color(y, int(205 * (1 - 0.35 * u)))
                    self._draw_glyph(p, x, y, char, color)
                prev_x = x

    def _draw_core(self, p, cx, t):
        for row, line in enumerate(CORE_LINES):
            y = CORE_TOP + row * CORE_ROW_H + math.sin(t * 2 + row) * 2
            left = cx - len(line) * CELL_W / 2
            for col, char in enumerate(line):
                if char != " ":
                    color = QColor(255, 139 + int(35 * math.sin(t + col)), 220, 205)
                    self._draw_glyph(p, left + col * CELL_W, y, char, color)
