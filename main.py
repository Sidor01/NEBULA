"""NEBULA: a transparent ASCII jellyfish that swims around the macOS desktop."""

import math
import sys
import time
from dataclasses import dataclass, field

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QCursor, QPainter
from PySide6.QtWidgets import QApplication, QMenu, QWidget

import intro
from geometry import Rect
from swimmer import Swimmer

WINDOW_SIZE = (620, 760)
FRAME_MS = 33
MAX_DT = 0.1         # s; caps the physics step after stalls
POKE_MAX_MOVE = 4    # px; a click that moves less is a poke, not a drag
POKE_MAX_TIME = 0.3  # s
FLING_WINDOW = 0.08  # s of drag history used for the release velocity


@dataclass
class Drag:
    offset: QPoint  # grab point relative to the window's top-left
    start_pos: QPoint
    start_time: float
    trail: list = field(default_factory=list)  # [(time, global pos)]

    def is_poke(self, pos, now):
        moved = (pos - self.start_pos).manhattanLength()
        return moved <= POKE_MAX_MOVE and now - self.start_time <= POKE_MAX_TIME

    def release_velocity(self, pos, now):
        """Pointer velocity over the last FLING_WINDOW seconds of the drag."""
        t0, p0 = next(((t, p) for t, p in self.trail if now - t <= FLING_WINDOW), (now, pos))
        span = now - t0
        if span < 0.01:
            return 0.0, 0.0
        return (pos.x() - p0.x()) / span, (pos.y() - p0.y()) / span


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

        self.art = intro.IntroArt()
        self.swimming = True
        self.shy = True
        self.drag = None
        self.menu_open = False
        self.last_cursor = QCursor.pos()

        now = time.perf_counter()
        self.started = self.last_tick = self.intro_started = now
        self.swimmer = Swimmer(self.x(), self.y(), self.width(), now)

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
        cursor, cursor_speed = self._track_cursor(dt)

        self.art.progress = self._intro_progress(now)
        if self._free_to_swim and self.art.progress is None:
            if self.shy:
                self.swimmer.notice_pointer(cursor.x(), cursor.y(), cursor_speed, now)
            self.swimmer.step(now, dt, self._screen_rect())
            self.move(round(self.swimmer.x), round(self.swimmer.y))
        self.update()

    @property
    def _free_to_swim(self):
        return self.swimming and self.drag is None and not self.menu_open

    def _intro_progress(self, now):
        """0..1 while the intro plays, None once it is over."""
        progress = (now - self.intro_started) / intro.SECONDS
        return progress if progress < 1 else None

    def _track_cursor(self, dt):
        cursor = QCursor.pos()
        moved = cursor - self.last_cursor
        self.last_cursor = cursor
        speed = math.hypot(moved.x(), moved.y()) / dt if dt > 0 else 0.0
        return cursor, speed

    def _settle(self):
        """Sync physics with the window after it was placed by hand."""
        self.swimmer.place(self.x(), self.y())

    def _screen_rect(self):
        cx, cy = self.swimmer.bell().center
        screen = QApplication.screenAt(QPoint(round(cx), round(cy))) or self.screen()
        area = screen.availableGeometry()
        return Rect(area.x(), area.y(), area.x() + area.width(), area.y() + area.height())

    # --- toggles ---

    def toggle_swimming(self):
        self.swimming = not self.swimming
        self._settle()

    def toggle_shy(self):
        self.shy = not self.shy

    def replay_intro(self):
        self.intro_started = time.perf_counter()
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
            now = time.perf_counter()
            self.drag = Drag(offset=pos - self.pos(), start_pos=pos, start_time=now)
            self.drag.trail.append((now, pos))

    def mouseMoveEvent(self, event):
        if self.drag is not None:
            pos = event.globalPosition().toPoint()
            self.move(pos - self.drag.offset)
            self.drag.trail.append((time.perf_counter(), pos))

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton or self.drag is None:
            return
        drag, self.drag = self.drag, None
        now = time.perf_counter()
        pos = event.globalPosition().toPoint()
        self._settle()
        if drag.is_poke(pos, now):
            self.swimmer.startle(pos.x(), pos.y(), now)
        else:
            self.swimmer.fling(*drag.release_velocity(pos, now))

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
        toggles = (
            ("Swim around", self.swimming, self.toggle_swimming),
            ("Shy of the pointer", self.shy, self.toggle_shy),
            ("High-contrast outline", self.art.outlined, self.toggle_outline),
        )

        menu = QMenu(self)
        handlers = {}
        for label, checked, handler in toggles:
            action = menu.addAction(label)
            action.setCheckable(True)
            action.setChecked(checked)
            handlers[action] = handler
        menu.addSeparator()
        handlers[menu.addAction("Replay intro")] = self.replay_intro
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
