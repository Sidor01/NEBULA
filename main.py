"""NEBULA: a transparent ASCII jellyfish that swims around the macOS desktop."""

import sys
import time

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import window_obstacles
from art import JellyfishArt
from geometry import Rect
from swimmer import Swimmer

WINDOW_SIZE = (620, 760)
FRAME_MS = 33
MAX_DT = 0.1            # s; caps the physics step after stalls
OBSTACLE_REFRESH = 0.15  # s between window list queries


class Nebula(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEBULA")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.setToolTip("NEBULA — drag to move • right-click for options")
        self.resize(*WINDOW_SIZE)
        self._center_on_screen()

        self.art = JellyfishArt()
        self.swimming = True
        self.collide = window_obstacles.AVAILABLE
        self.obstacles = []
        self.drag_offset = None
        self.menu_open = False

        now = time.perf_counter()
        self.started = self.last_tick = now
        self.next_scan = now
        self.swimmer = Swimmer(self.x(), self.y(), self.width(), now)
        self._settle()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(FRAME_MS)

    def _center_on_screen(self):
        area = QApplication.primaryScreen().availableGeometry()
        self.move(
            area.x() + max(20, (area.width() - self.width()) // 2),
            area.y() + max(20, (area.height() - self.height()) // 2),
        )

    # --- motion ---

    def _tick(self):
        now = time.perf_counter()
        dt = min(MAX_DT, now - self.last_tick)
        self.last_tick = now
        if self.swimming and self.drag_offset is None and not self.menu_open:
            if now >= self.next_scan:
                self._scan_windows(now)
            self.swimmer.step(now, dt, self.obstacles, self._screen_rect())
            self.move(round(self.swimmer.x), round(self.swimmer.y))
        self.update()

    def _scan_windows(self, now):
        self.obstacles = window_obstacles.visible_windows() if self.collide else []
        self.next_scan = now + OBSTACLE_REFRESH

    def _settle(self):
        """Sync physics with the window after it was placed by hand."""
        self.swimmer.place(self.x(), self.y())
        self._scan_windows(time.perf_counter())
        self.swimmer.adopt_overlaps(self.obstacles)

    def _screen_rect(self):
        cx, cy = self.swimmer.bell().center
        screen = QApplication.screenAt(QPoint(round(cx), round(cy))) or self.screen()
        area = screen.availableGeometry()
        return Rect(area.x(), area.y(), area.x() + area.width(), area.y() + area.height())

    # --- toggles ---

    def toggle_swimming(self):
        self.swimming = not self.swimming
        self._settle()

    def toggle_collisions(self):
        self.collide = not self.collide
        self._settle()

    def toggle_outline(self):
        self.art.outlined = not self.art.outlined
        self.update()

    # --- Qt events ---

    def paintEvent(self, event):
        now = time.perf_counter()
        painter = QPainter(self)
        self.art.paint(painter, self.size(), now - self.started, self.swimmer.squeeze(now))
        painter.end()

    def mousePressEvent(self, event):
        pos = event.globalPosition().toPoint()
        if event.button() == Qt.MouseButton.RightButton:
            self._show_menu(pos)
        elif event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = pos - self.pos()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None:
            self.move(event.globalPosition().toPoint() - self.drag_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.drag_offset is not None:
            self.drag_offset = None
            self._settle()

    def keyPressEvent(self, event):
        handler = {
            Qt.Key.Key_Escape: QApplication.quit,
            Qt.Key.Key_Q: QApplication.quit,
            Qt.Key.Key_C: self.toggle_outline,
            Qt.Key.Key_S: self.toggle_swimming,
        }.get(event.key())
        if handler:
            handler()

    def _show_menu(self, pos):
        collide_label = "Bump into windows"
        if not window_obstacles.AVAILABLE:
            collide_label += " (needs pyobjc-framework-Quartz)"
        toggles = (
            ("Swim around", self.swimming, True, self.toggle_swimming),
            (collide_label, self.collide, window_obstacles.AVAILABLE, self.toggle_collisions),
            ("High-contrast outline", self.art.outlined, True, self.toggle_outline),
        )

        menu = QMenu(self)
        handlers = {}
        for label, checked, enabled, handler in toggles:
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(checked)
            action.setEnabled(enabled)
            handlers[action] = handler
        menu.addSeparator()
        handlers[menu.addAction("Quit NEBULA")] = QApplication.quit

        self.menu_open = True  # exec() runs a nested loop; the timer keeps ticking
        try:
            chosen = menu.exec(pos)
        finally:
            self.menu_open = False
        if chosen in handlers:
            handlers[chosen]()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("NEBULA")
    pet = Nebula()
    pet.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
