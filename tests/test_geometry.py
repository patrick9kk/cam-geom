import math

import pytest

from camgeom.geometry import angle_degrees, distance, polygon_internal_angles


def test_distance_in_two_and_three_dimensions() -> None:
    assert distance((0, 0), (3, 4)) == 5
    assert distance((0, 0, 0), (1, 2, 2)) == 3


@pytest.mark.parametrize(
    ("first", "vertex", "last", "expected"),
    [
        ((1, 0), (0, 0), (0, 1), 90),
        ((1, 0), (0, 0), (-1, 0), 180),
        ((1, 0), (0, 0), (2, 0), 0),
        ((1, 0), (0, 0), (1, 1), 45),
    ],
)
def test_known_angles(
    first: tuple[int, int], vertex: tuple[int, int], last: tuple[int, int], expected: int
) -> None:
    assert angle_degrees(first, vertex, last) == pytest.approx(expected)


def test_angle_rejects_zero_length_ray() -> None:
    with pytest.raises(ValueError, match="raio nulo"):
        angle_degrees((0, 0), (0, 0), (1, 0))


def test_square_internal_angles_in_both_orientations() -> None:
    square = [(0, 0), (1, 0), (1, 1), (0, 1)]
    assert polygon_internal_angles(square) == pytest.approx([90] * 4)
    assert polygon_internal_angles(list(reversed(square))) == pytest.approx([90] * 4)
    assert math.isclose(sum(polygon_internal_angles(square)), 360)


def test_concave_polygon_has_reflex_angle() -> None:
    arrow = [(0, 0), (2, 0), (1, 1), (2, 2), (0, 2)]
    angles = polygon_internal_angles(arrow)
    assert max(angles) > 180
    assert sum(angles) == pytest.approx(540)
