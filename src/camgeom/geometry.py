"""Funções geométricas puras, independentes da câmera e da interface."""

from __future__ import annotations

import math
from collections.abc import Sequence

Point = tuple[float, float]

MIN_POLYGON_AREA_PX2 = 25.0
"""Área mínima, em px², abaixo da qual um polígono é tratado como degenerado."""


def distance(first: Sequence[float], second: Sequence[float]) -> float:
    """Retorna a distância euclidiana entre dois pontos de mesma dimensão."""
    if len(first) != len(second):
        raise ValueError("Os pontos devem ter a mesma dimensão.")
    return math.dist(first, second)


def angle_degrees(
    first: Sequence[float], vertex: Sequence[float], last: Sequence[float]
) -> float:
    """Calcula, em graus, o menor ângulo first-vertex-last (0 a 180)."""
    if not (len(first) == len(vertex) == len(last)):
        raise ValueError("Os pontos devem ter a mesma dimensão.")

    vector_a = tuple(a - b for a, b in zip(first, vertex, strict=True))
    vector_c = tuple(c - b for c, b in zip(last, vertex, strict=True))
    norm_a = math.sqrt(sum(value * value for value in vector_a))
    norm_c = math.sqrt(sum(value * value for value in vector_c))
    if math.isclose(norm_a, 0.0) or math.isclose(norm_c, 0.0):
        raise ValueError("Não é possível calcular um ângulo com raio nulo.")

    cosine = sum(a * c for a, c in zip(vector_a, vector_c, strict=True)) / (
        norm_a * norm_c
    )
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def polygon_signed_area(vertices: Sequence[Point]) -> float:
    """Retorna a área orientada; positiva para ordem anti-horária."""
    if len(vertices) < 3:
        return 0.0
    following = (*vertices[1:], vertices[0])
    doubled_area = sum(
        current[0] * next_point[1] - next_point[0] * current[1]
        for current, next_point in zip(vertices, following, strict=True)
    )
    return doubled_area / 2.0


def polygon_area(vertices: Sequence[Point]) -> float:
    """Retorna a área absoluta de um polígono."""
    return abs(polygon_signed_area(vertices))


def frame_area_percentage(area: float, width: int, height: int) -> float:
    """Converte uma área em pixels para percentual da área total do frame."""
    if area < 0:
        raise ValueError("A área não pode ser negativa.")
    if width <= 0 or height <= 0:
        raise ValueError("As dimensões do frame devem ser positivas.")
    return area / (width * height) * 100.0


def polygon_internal_angles(
    vertices: Sequence[Point], area_tolerance: float = 1e-9
) -> list[float]:
    """Calcula ângulos internos, incluindo valores acima de 180° em concavidades."""
    if len(vertices) < 3:
        return []
    if area_tolerance < 0:
        raise ValueError("A tolerância de área não pode ser negativa.")
    area = polygon_signed_area(vertices)
    if math.isclose(area, 0.0, abs_tol=area_tolerance):
        raise ValueError("O polígono precisa ter área diferente de zero.")
    orientation = 1.0 if area > 0 else -1.0
    angles: list[float] = []
    size = len(vertices)
    for index, current in enumerate(vertices):
        previous = vertices[index - 1]
        next_point = vertices[(index + 1) % size]
        incoming = (current[0] - previous[0], current[1] - previous[1])
        outgoing = (next_point[0] - current[0], next_point[1] - current[1])
        cross = incoming[0] * outgoing[1] - incoming[1] * outgoing[0]
        dot = incoming[0] * outgoing[0] + incoming[1] * outgoing[1]
        turn = math.degrees(math.atan2(cross, dot))
        angles.append((180.0 - orientation * turn) % 360.0)
    return angles
