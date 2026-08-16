"""Estado e medições de polígonos formados pelas pontas dos dedos."""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import pairwise, product

from camgeom.geometry import (
    MIN_POLYGON_AREA_PX2,
    Point,
    angle_degrees,
    distance,
    frame_area_percentage,
    polygon_area,
    polygon_internal_angles,
)

LANDMARK_GRACE_SECONDS = 0.4

FINGER_LABELS = {4: "P", 8: "I", 12: "M", 16: "A", 20: "Mn"}


@dataclass(frozen=True)
class FingerVertex:
    hand_id: str
    hand_label: str
    landmark_index: int
    position: Point

    @property
    def finger_label(self) -> str:
        return FINGER_LABELS.get(self.landmark_index, str(self.landmark_index))

    @property
    def display_label(self) -> str:
        return f"{self.hand_label}-{self.finger_label}"


@dataclass(frozen=True)
class HandFingertips:
    hand_id: str
    hand_label: str
    wrist: Point
    palm_center: Point
    vertices: tuple[FingerVertex, ...]


@dataclass(frozen=True)
class FingerOpening:
    hand_label: str
    first_finger: str
    second_finger: str
    angle: float

    @property
    def label(self) -> str:
        return f"{self.hand_label} {self.first_finger}-{self.second_finger}"


@dataclass(frozen=True)
class FingertipMeasurement:
    vertices: tuple[FingerVertex, ...]
    internal_angles: tuple[float, ...]
    openings: tuple[FingerOpening, ...]
    area_px2: float
    area_percentage: float


def _cross(first: Point, second: Point, third: Point) -> float:
    return (second[0] - first[0]) * (third[1] - first[1]) - (
        second[1] - first[1]
    ) * (third[0] - first[0])


def _on_segment(first: Point, point: Point, second: Point, epsilon: float = 1e-9) -> bool:
    return (
        min(first[0], second[0]) - epsilon <= point[0] <= max(first[0], second[0]) + epsilon
        and min(first[1], second[1]) - epsilon
        <= point[1]
        <= max(first[1], second[1]) + epsilon
    )


def _segments_intersect(a: Point, b: Point, c: Point, d: Point) -> bool:
    epsilon = 1e-9
    abc = _cross(a, b, c)
    abd = _cross(a, b, d)
    cda = _cross(c, d, a)
    cdb = _cross(c, d, b)
    if ((abc > epsilon and abd < -epsilon) or (abc < -epsilon and abd > epsilon)) and (
        (cda > epsilon and cdb < -epsilon) or (cda < -epsilon and cdb > epsilon)
    ):
        return True
    return (
        (abs(abc) <= epsilon and _on_segment(a, c, b))
        or (abs(abd) <= epsilon and _on_segment(a, d, b))
        or (abs(cda) <= epsilon and _on_segment(c, a, d))
        or (abs(cdb) <= epsilon and _on_segment(c, b, d))
    )


def is_simple_polygon(vertices: Sequence[FingerVertex]) -> bool:
    """Rejeita pontos duplicados e interseções entre arestas não adjacentes."""
    points = [vertex.position for vertex in vertices]
    if len(points) < 3 or len(set(points)) != len(points):
        return False
    size = len(points)
    for first_edge in range(size):
        a, b = points[first_edge], points[(first_edge + 1) % size]
        for second_edge in range(first_edge + 1, size):
            if second_edge in (first_edge, (first_edge + 1) % size):
                continue
            if first_edge == 0 and second_edge == size - 1:
                continue
            c, d = points[second_edge], points[(second_edge + 1) % size]
            if _segments_intersect(a, b, c, d):
                return False
    return True


def _angular_order(hand: HandFingertips) -> tuple[FingerVertex, ...]:
    center_x, center_y = hand.palm_center
    return tuple(
        sorted(
            hand.vertices,
            key=lambda vertex: math.atan2(
                vertex.position[1] - center_y, vertex.position[0] - center_x
            ),
        )
    )


def _cyclic_orders(vertices: tuple[FingerVertex, ...]) -> list[tuple[FingerVertex, ...]]:
    if len(vertices) <= 1:
        return [vertices]
    orders: list[tuple[FingerVertex, ...]] = []
    for oriented in (vertices, tuple(reversed(vertices))):
        for offset in range(len(oriented)):
            candidate = oriented[offset:] + oriented[:offset]
            if candidate not in orders:
                orders.append(candidate)
    return orders


def _perimeter(vertices: Sequence[FingerVertex]) -> float:
    points = [vertex.position for vertex in vertices]
    return sum(
        distance(current, following)
        for current, following in zip(points, (*points[1:], points[0]), strict=True)
    )


def order_fingertip_vertices(hands: Sequence[HandFingertips]) -> tuple[FingerVertex, ...]:
    """Mantém dedos de cada mão juntos e escolhe o menor polígono simples."""
    active_hands = sorted(
        (hand for hand in hands if hand.vertices), key=lambda hand: hand.palm_center[0]
    )
    if not active_hands:
        return ()
    order_options = [_cyclic_orders(_angular_order(hand)) for hand in active_hands]
    valid: list[tuple[FingerVertex, ...]] = []
    for grouped_orders in product(*order_options):
        candidate = tuple(vertex for group in grouped_orders for vertex in group)
        if is_simple_polygon(candidate):
            valid.append(candidate)
    return min(valid, key=_perimeter) if valid else ()


def _finger_openings(hands: Iterable[HandFingertips]) -> tuple[FingerOpening, ...]:
    openings: list[FingerOpening] = []
    for hand in hands:
        anatomical = sorted(hand.vertices, key=lambda vertex: vertex.landmark_index)
        for first, second in pairwise(anatomical):
            try:
                angle = angle_degrees(first.position, hand.wrist, second.position)
            except ValueError:
                continue
            openings.append(
                FingerOpening(
                    hand_label=hand.hand_label,
                    first_finger=first.finger_label,
                    second_finger=second.finger_label,
                    angle=angle,
                )
            )
    return tuple(openings)


def build_measurement(
    hands: Sequence[HandFingertips], frame_width: int, frame_height: int
) -> FingertipMeasurement | None:
    vertices = order_fingertip_vertices(hands)
    if len(vertices) < 3:
        return None
    points = [vertex.position for vertex in vertices]
    area = polygon_area(points)
    if area < MIN_POLYGON_AREA_PX2:
        return None
    try:
        angles = polygon_internal_angles(points, area_tolerance=MIN_POLYGON_AREA_PX2)
        percentage = frame_area_percentage(area, frame_width, frame_height)
    except ValueError:
        return None
    return FingertipMeasurement(
        vertices=vertices,
        internal_angles=tuple(angles),
        openings=_finger_openings(hands),
        area_px2=area,
        area_percentage=percentage,
    )


class FingertipShapeState:
    def __init__(self, grace_seconds: float = LANDMARK_GRACE_SECONDS) -> None:
        if grace_seconds < 0:
            raise ValueError("A tolerância de landmarks não pode ser negativa.")
        self.grace_seconds = grace_seconds
        self.measurement: FingertipMeasurement | None = None
        self.last_valid_at: float | None = None
        self.frozen = False

    @property
    def status(self) -> str:
        if self.frozen:
            return "CONGELADO"
        if self.measurement is not None:
            return "AO VIVO"
        return "FORMA INSUFICIENTE"

    def update(
        self,
        hands: Sequence[HandFingertips],
        frame_width: int,
        frame_height: int,
        now: float,
    ) -> FingertipMeasurement | None:
        if self.frozen:
            return self.measurement
        current = build_measurement(hands, frame_width, frame_height)
        if current is not None:
            self.measurement = current
            self.last_valid_at = now
        elif self.last_valid_at is None or now - self.last_valid_at > self.grace_seconds:
            self.measurement = None
            self.last_valid_at = None
        return self.measurement

    def freeze(self) -> bool:
        """Congela a última forma válida; não faz nada se já congelado ou sem forma."""
        if self.frozen or self.measurement is None:
            return False
        self.frozen = True
        return True

    def unfreeze(self, now: float) -> bool:
        """Retoma a medição ao vivo; não faz nada se já estiver ao vivo."""
        if not self.frozen:
            return False
        self.frozen = False
        self.last_valid_at = now
        return True

    def toggle_freeze(self, now: float) -> bool:
        """Alterna congelamento; retorna False quando ainda não há forma para congelar."""
        if self.frozen:
            return self.unfreeze(now)
        return self.freeze()

    def clear(self) -> None:
        self.measurement = None
        self.last_valid_at = None
        self.frozen = False
