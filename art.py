"""The jellyfish, drawn live from text glyphs with QPainter."""

import math

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter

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


def dome_glyph(row, col, edge, left_side, t):
    """Glyph for a dome cell; ``edge`` is 0 at the center line, 1 at the rim."""
    if edge > 0.94:
        return "/" if left_side else "\\"
    if edge > 0.78:
        return DOME_GLYPHS[(row + col * 3) % len(DOME_GLYPHS)]
    wave = math.sin(col * 0.71 + row * 0.39 + t * 1.3)
    noise = math.sin(col * 1.7 - row * 0.83 + t * 0.7)
    return DOME_GLYPHS[int(abs(wave * 4 + noise * 3) + row * 2 + col) % len(DOME_GLYPHS)]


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
        if not self.outlined:
            self._paint_scene(painter, size.width(), t, squeeze)
            return

        dpr = painter.device().devicePixelRatioF()
        layer, outline = self._offscreen_layers(size, dpr)

        layer.fill(Qt.GlobalColor.transparent)
        lp = QPainter(layer)
        self._paint_scene(lp, size.width(), t, squeeze)
        lp.end()

        outline.fill(Qt.GlobalColor.transparent)
        op = QPainter(outline)
        op.drawImage(0, 0, layer)
        op.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
        op.fillRect(outline.rect(), OUTLINE_DARKEN)
        op.end()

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

    def _paint_scene(self, p, width, t, squeeze):
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(self.bold_font if self.outlined else self.font)
        p.translate(math.sin(t * 0.55) * 5, math.sin(t * 0.8) * 3)  # breathing drift
        cx = width / 2
        self._draw_dome(p, cx, t, squeeze)
        self._draw_tentacles(p, cx, t)
        self._draw_core(p, cx, t)

    def _glyph(self, p, x, y, char, color):
        alpha = color.alpha()
        if self.outlined:
            alpha = min(255, alpha + OUTLINED_BOOST)
        color.setAlpha(alpha + (255 - alpha) * GLYPH_LIFT // 255)
        p.setPen(color)
        p.drawText(QPoint(round(x), round(y)), char)

    def _draw_dome(self, p, cx, t, squeeze):
        cell_w, cell_h = 8.0, 14.0
        top = 72.0
        rx = 190.0 * (1.0 + 0.018 * math.sin(t * 2.0) - 0.07 * squeeze)
        ry = 205.0 * (1.0 + 0.012 * math.sin(t * 1.6 + 0.8) + 0.03 * squeeze)

        rows = int((ry + 5) / cell_h)
        cols = int((2 * rx + 10) / cell_w)
        for row in range(rows):
            y = row * cell_h
            yn = y / ry
            half = rx * math.sqrt(max(0.0, 1.0 - (1.0 - yn) ** 2))
            if yn > 0.98:
                half *= max(0.0, (1.0 - yn) * 45)  # taper the lowest row
            for col in range(cols):
                xoff = (col - cols / 2) * cell_w
                if abs(xoff) > half:
                    continue
                char = dome_glyph(row, col, abs(xoff) / max(1.0, half), xoff < 0, t)
                shimmer = 0.78 + 0.22 * math.sin(t * 2.8 + row * 0.16 + col * 0.22)
                color = gradient_color(top + y, int(190 * shimmer))
                self._glyph(p, cx + xoff, top + y, char, color)

        rim_y = top + ry * 0.96
        p.setPen(RIM_COLOR)
        for i in range(-23, 24):
            y = rim_y + math.sin(i * 0.32 + t * 2.2) * 3
            p.drawText(QPoint(round(cx + i * 8), round(y)), "~" if i % 3 == 0 else "-")

    def _draw_tentacles(self, p, cx, t):
        attach_y = 265.0
        for idx, (offset, length, phase) in enumerate(TENTACLES):
            steps = int(length / 11)
            prev_x = None
            for j in range(steps):
                u = j / max(1, steps - 1)
                y = attach_y + u * length
                sway = (
                    math.sin(t * (1.0 + idx * 0.035) + phase + u * 5.2) * (9 + 32 * u)
                    + math.sin(t * 0.63 + phase * 2 + u * 8) * 8 * u
                )
                x = cx + offset + sway
                if prev_x is not None:
                    dx = x - prev_x
                    char = "\\" if dx < -1.5 else "/" if dx > 1.5 else "|"
                    if j % 6 == 3:
                        char = "~"
                    self._glyph(p, x, y, char, gradient_color(y, int(205 * (1 - 0.35 * u))))
                prev_x = x

    def _draw_core(self, p, cx, t):
        for row, line in enumerate(CORE_LINES):
            y = 235 + row * 17 + math.sin(t * 2 + row) * 2
            left = cx - len(line) * 4
            for col, char in enumerate(line):
                if char != " ":
                    color = QColor(255, 139 + int(35 * math.sin(t + col)), 220, 205)
                    self._glyph(p, left + col * 8, y, char, color)
