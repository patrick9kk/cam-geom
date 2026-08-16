"""Estado do desenho livre e dos polígonos."""

from __future__ import annotations

from dataclasses import dataclass, field

from camgeom.geometry import (
    MIN_POLYGON_AREA_PX2,
    Point,
    distance,
    polygon_area,
    polygon_internal_angles,
)


@dataclass
class DrawingState:
    vertices: list[Point] = field(default_factory=list)
    strokes: list[list[Point]] = field(default_factory=list)
    closed: bool = False
    _drawing: bool = False

    def clear(self) -> None:
        self.vertices.clear()
        self.strokes.clear()
        self.closed = False
        self._drawing = False

    def add_vertex(self, point: Point, close_distance: float = 45.0) -> bool:
        """Adiciona um vértice; retorna True quando o polígono acaba de fechar."""
        if self.closed:
            return False
        if len(self.vertices) >= 3 and distance(point, self.vertices[0]) <= close_distance:
            self.closed = True
            return True
        self.vertices.append(point)
        return False

    def update_freehand(self, point: Point, pen_down: bool) -> None:
        if pen_down:
            if not self._drawing:
                self.strokes.append([])
                self._drawing = True
            self.strokes[-1].append(point)
        else:
            self._drawing = False

    @property
    def angles(self) -> list[float]:
        if not self.closed:
            return []
        if polygon_area(self.vertices) < MIN_POLYGON_AREA_PX2:
            return []
        return polygon_internal_angles(
            self.vertices, area_tolerance=MIN_POLYGON_AREA_PX2
        )
