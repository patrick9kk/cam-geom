import math

import pytest

from camgeom.geometry import (
    angle_degrees,
    distance,
    frame_area_percentage,
    polygon_area,
    polygon_internal_angles,
)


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


def test_polygon_area_is_absolute_in_both_orientations() -> None:
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    assert polygon_area(square) == 100
    assert polygon_area(list(reversed(square))) == 100


def test_frame_area_percentage() -> None:
    assert frame_area_percentage(5_000, 200, 100) == pytest.approx(25)


@pytest.mark.parametrize(("width", "height"), [(0, 100), (100, 0), (-1, 100)])
def test_frame_area_percentage_rejects_invalid_dimensions(width: int, height: int) -> None:
    with pytest.raises(ValueError, match="positivas"):
        frame_area_percentage(10, width, height)


def test_internal_angles_use_explicit_area_tolerance() -> None:
    almost_collinear = [(0, 0), (100, 0), (200, 0.1)]
    with pytest.raises(ValueError, match="área diferente de zero"):
        polygon_internal_angles(almost_collinear, area_tolerance=25)
