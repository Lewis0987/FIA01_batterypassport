"""Rectangles in millimetres (origin top-left, y down)."""

from dataclasses import dataclass

EPS = 1e-6


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def inside(self, other: "Box", tol: float = EPS) -> bool:
        return (self.x >= other.x - tol and self.y >= other.y - tol
                and self.right <= other.right + tol and self.bottom <= other.bottom + tol)

    def overlaps(self, other: "Box") -> bool:
        """True if the interiors intersect (touching edges do not count)."""
        return (self.x < other.right - EPS and other.x < self.right - EPS
                and self.y < other.bottom - EPS and other.y < self.bottom - EPS)

    def rounded(self, nd: int = 4) -> "Box":
        return Box(round(self.x, nd), round(self.y, nd), round(self.w, nd), round(self.h, nd))
