import math
import random
import sys
import time

from PySide6.QtCore import Qt, QTimer, QPoint
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget, QMenu


class Nebula(QWidget):
    """Transparent, always-on-top ASCII jellyfish desktop pet."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEBULA")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.resize(620, 760)

        screen = QApplication.primaryScreen().availableGeometry()
        self.move(
            screen.x() + max(20, (screen.width() - self.width()) // 2),
            screen.y() + max(20, (screen.height() - self.height()) // 2),
        )

        self.started = time.perf_counter()
        self.drag_offset = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update)
        self.timer.start(33)  # about 30 FPS

        self.font = QFont("Menlo", 10)
        self.font.setStyleHint(QFont.StyleHint.Monospace)
        self.font.setFixedPitch(True)

        self.glyphs = "01|/\\~:;+=*%#@"
        self.tentacle_glyphs = "|/\\~"
        self.setToolTip("NEBULA — drag to move • right-click to quit")

    def elapsed(self):
        return time.perf_counter() - self.started

    def color_at(self, x, y, alpha=230):
        t = max(0.0, min(1.0, y / 610.0))
        stops = [
            (0.00, (80, 225, 245)),
            (0.38, (93, 120, 255)),
            (0.66, (222, 91, 207)),
            (1.00, (105, 215, 235)),
        ]
        for i in range(len(stops) - 1):
            if stops[i][0] <= t <= stops[i + 1][0]:
                a, ca = stops[i]
                b, cb = stops[i + 1]
                f = (t - a) / (b - a)
                rgb = tuple(round(ca[k] + (cb[k] - ca[k]) * f) for k in range(3))
                return QColor(*rgb, alpha)
        return QColor(105, 215, 235, alpha)

    def paint_glyph(self, p, x, y, char, color, glow=True):
        if glow:
            glow_color = QColor(color)
            glow_color.setAlpha(55)
            p.setPen(QPen(glow_color, 3))
            p.drawText(QPoint(round(x), round(y)), char)
        p.setPen(color)
        p.drawText(QPoint(round(x), round(y)), char)

    def draw_dome(self, p, t):
        cell_w, cell_h = 8.0, 14.0
        cx = self.width() * 0.5
        top = 72.0
        rx = 190.0 * (1.0 + 0.018 * math.sin(t * 2.0))
        ry = 205.0 * (1.0 + 0.012 * math.sin(t * 1.6 + 0.8))

        rows = int((ry + 5) / cell_h)
        cols = int((2 * rx + 10) / cell_w)
        for row in range(rows):
            y = row * cell_h
            yn = y / ry
            half = rx * math.sqrt(max(0.0, 1.0 - (1.0 - yn) ** 2))
            if yn > 0.98:
                half *= max(0.0, (1.0 - yn) * 45)
            for col in range(cols):
                xoff = (col - cols / 2) * cell_w
                if abs(xoff) > half:
                    continue

                edge = abs(xoff) / max(1.0, half)
                # The dome starts at a rounded point and widens toward the lower rim.
                wave = math.sin(col * 0.71 + row * 0.39 + t * 1.3)
                noise = math.sin(col * 1.7 - row * 0.83 + t * 0.7)
                if edge > 0.94:
                    char = "/" if xoff < 0 else "\\"
                elif edge > 0.78:
                    char = self.glyphs[(row + col * 3) % len(self.glyphs)]
                else:
                    idx = int(abs(wave * 4 + noise * 3) + row * 2 + col) % len(self.glyphs)
                    char = self.glyphs[idx]

                px = cx + xoff
                py = top + y
                shimmer = 0.78 + 0.22 * math.sin(t * 2.8 + row * 0.16 + col * 0.22)
                color = self.color_at(px, py, int(190 * shimmer))
                self.paint_glyph(p, px, py, char, color)

        # A thin, uneven rim gives the bell a readable silhouette.
        rim_y = top + ry * 0.96
        p.setPen(QPen(QColor(84, 220, 244, 145), 1))
        for i in range(-23, 24):
            x = cx + i * 8
            y = rim_y + math.sin(i * 0.32 + t * 2.2) * 3
            p.drawText(QPoint(round(x), round(y)), "-" if i % 3 else "~")

    def draw_tentacles(self, p, t):
        cx = self.width() * 0.5
        attach_y = 265.0
        # Each strand has its own phase, length, sway and character rhythm.
        strands = [
            (-142, 390, 0.3), (-112, 475, 1.2), (-82, 420, 2.1),
            (-53, 545, 0.7), (-25, 485, 2.8), (5, 565, 1.7),
            (35, 465, 0.2), (64, 535, 2.4), (94, 440, 1.0),
            (124, 500, 3.0), (151, 385, 1.5),
        ]
        for idx, (start_x, length, phase) in enumerate(strands):
            steps = int(length / 11)
            prev = None
            for j in range(steps):
                u = j / max(1, steps - 1)
                y = attach_y + u * length
                sway = (
                    math.sin(t * (1.0 + idx * 0.035) + phase + u * 5.2) * (9 + 32 * u)
                    + math.sin(t * 0.63 + phase * 2 + u * 8) * 8 * u
                )
                x = cx + start_x + sway
                if prev is not None:
                    # sparse character trail makes the tentacles feel filament-like
                    dx = x - prev[0]
                    dy = y - prev[1]
                    ch = "\\" if dx < -1.5 else "/" if dx > 1.5 else "|"
                    if j % 3 == 0:
                        ch = "~" if j % 2 else ch
                    color = self.color_at(x, y, int(205 * (1 - 0.35 * u)))
                    self.paint_glyph(p, x, y, ch, color, glow=True)
                prev = (x, y)

    def draw_core(self, p, t):
        cx = self.width() * 0.5
        # A brighter central current, still made entirely from text characters.
        lines = [
            "  .:;+=*#%#*+=;:.  ",
            " .+%@@&&%%&&@@%+. ",
            "  =#%&@&&&&@&%#=  ",
            "   :+*##%%##*+:   ",
        ]
        for row, line in enumerate(lines):
            y = 235 + row * 17 + math.sin(t * 2 + row) * 2
            start = cx - len(line) * 4
            for col, ch in enumerate(line):
                if ch == " ":
                    continue
                x = start + col * 8
                color = QColor(255, 139 + int(35 * math.sin(t + col)), 220, 205)
                self.paint_glyph(p, x, y, ch, color, glow=True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.setFont(self.font)
        t = self.elapsed()

        # Subtle breathing drift; the window itself remains easy to drag.
        p.save()
        p.translate(math.sin(t * 0.55) * 5, math.sin(t * 0.8) * 3)
        self.draw_dome(p, t)
        self.draw_tentacles(p, t)
        self.draw_core(p, t)
        p.restore()
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.RightButton:
            menu = QMenu(self)
            quit_action = menu.addAction("Quit NEBULA")
            chosen = menu.exec(event.globalPosition().toPoint())
            if chosen == quit_action:
                QApplication.quit()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_offset = None

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Escape, Qt.Key.Key_Q):
            QApplication.quit()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("NEBULA")
    pet = Nebula()
    pet.show()
    sys.exit(app.exec())
