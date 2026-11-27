import math
from typing import NamedTuple


class Rect(NamedTuple):
    """Axis-aligned rectangle in global screen points, y pointing down."""

    left: float
    top: float
    right: float
    bottom: float

    @property
    def center(self):
        return (self.left + self.right) / 2, (self.top + self.bottom) / 2

    def distance_to(self, x, y):
        """Distance from a point to the rectangle; 0 inside."""
        dx = max(self.left - x, 0.0, x - self.right)
        dy = max(self.top - y, 0.0, y - self.bottom)
        return math.hypot(dx, dy)
