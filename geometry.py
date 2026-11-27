from typing import NamedTuple

EPS = 0.01


class Rect(NamedTuple):
    """Axis-aligned rectangle in global screen points, y pointing down."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def center(self):
        return (self.left + self.right) / 2, (self.top + self.bottom) / 2

    def overlaps(self, other):
        """Strict overlap: rectangles that only touch do not overlap."""
        return (
            self.left < other.right - EPS
            and other.left < self.right - EPS
            and self.top < other.bottom - EPS
            and other.top < self.bottom - EPS
        )

    def contains(self, other):
        return (
            self.left <= other.left
            and self.top <= other.top
            and self.right >= other.right
            and self.bottom >= other.bottom
        )
