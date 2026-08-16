import math
from itertools import pairwise

import pytest

from camgeom.fingertip_shape import (
    FingertipShapeState,
    FingerVertex,
    HandFingertips,
    build_measurement,
    is_simple_polygon,
    order_fingertip_vertices,
)


def _vertex(hand: str, label: str, index: int, x: float, y: float) -> FingerVertex:
    return FingerVertex(hand, label, index, (x, y))


def _hand(
    hand_id: str,
    label: str,
    wrist: tuple[float, float],
    center: tuple[float, float],
    points: list[tuple[int, float, float]],
) -> HandFingertips:
    return HandFingertips(
        hand_id=hand_id,
        hand_label=label,
        wrist=wrist,
        palm_center=center,
        vertices=tuple(_vertex(hand_id, label, index, x, y) for index, x, y in points),
    )


def test_builds_single_hand_measurement_with_area_angles_and_openings() -> None:
    hand = _hand(
        "left",
        "E",
        (100, 200),
        (100, 150),
        [(4, 50, 100), (8, 100, 50), (12, 150, 100)],
    )
    measurement = build_measurement([hand], 200, 200)
    assert measurement is not None
    assert measurement.area_px2 == pytest.approx(2_500)
    assert measurement.area_percentage == pytest.approx(6.25)
    assert len(measurement.internal_angles) == 3
    assert [opening.label for opening in measurement.openings] == ["E P-I", "E I-M"]


def test_opening_angles_use_the_wrist_and_known_rays() -> None:
    hand = _hand(
        "left",
        "E",
        (0, 0),
        (0, 0),
        [(4, 100, 0), (8, 0, 100), (12, -100, 0)],
    )
    measurement = build_measurement([hand], 400, 400)
    assert measurement is not None
    assert [opening.angle for opening in measurement.openings] == pytest.approx([90, 90])


def test_two_hands_remain_contiguous_and_form_a_simple_polygon() -> None:
    left = _hand(
        "left", "E", (100, 250), (100, 180),
        [(4, 40, 150), (8, 90, 80), (12, 140, 150)],
    )
    right = _hand(
        "right", "D", (300, 250), (300, 180),
        [(4, 260, 150), (8, 310, 80), (12, 360, 150)],
    )
    ordered = order_fingertip_vertices([right, left])
    assert len(ordered) == 6
    assert is_simple_polygon(ordered)
    hand_ids = [vertex.hand_id for vertex in ordered]
    transitions = sum(a != b for a, b in pairwise(hand_ids))
    assert transitions == 1
    measurement = build_measurement([left, right], 500, 300)
    assert measurement is not None
    assert [opening.hand_label for opening in measurement.openings] == ["E", "E", "D", "D"]


@pytest.mark.parametrize("count", range(3, 11))
def test_orders_every_supported_vertex_count(count: int) -> None:
    tip_indices = (4, 8, 12, 16, 20)

    def radial_points(center_x: float, amount: int) -> list[tuple[int, float, float]]:
        return [
            (
                tip_indices[index],
                center_x + 45 * math.cos(2 * math.pi * index / amount),
                120 + 45 * math.sin(2 * math.pi * index / amount),
            )
            for index in range(amount)
        ]

    first_count = min(5, count)
    hands = [_hand("left", "E", (100, 220), (100, 120), radial_points(100, first_count))]
    if count > 5:
        hands.append(
            _hand("right", "D", (260, 220), (260, 120), radial_points(260, count - 5))
        )
    ordered = order_fingertip_vertices(hands)
    assert len(ordered) == count
    assert is_simple_polygon(ordered)


def test_rejects_bow_tie_polygon() -> None:
    vertices = (
        _vertex("h", "E", 4, 0, 0),
        _vertex("h", "E", 8, 100, 100),
        _vertex("h", "E", 12, 0, 100),
        _vertex("h", "E", 16, 100, 0),
    )
    assert not is_simple_polygon(vertices)


def test_rejects_insufficient_and_almost_collinear_shapes() -> None:
    two_points = _hand("h", "E", (0, 0), (50, 50), [(4, 0, 0), (8, 100, 0)])
    assert build_measurement([two_points], 200, 200) is None
    flat = _hand(
        "h", "E", (0, 100), (100, 100),
        [(4, 0, 0), (8, 100, 0), (12, 200, 0.1)],
    )
    assert build_measurement([flat], 200, 200) is None


def test_state_preserves_last_shape_during_landmark_grace() -> None:
    hand = _hand(
        "h", "E", (50, 150), (50, 100),
        [(4, 0, 100), (8, 50, 0), (12, 100, 100)],
    )
    state = FingertipShapeState(grace_seconds=0.4)
    valid = state.update([hand], 200, 200, now=1.0)
    assert valid is not None
    assert state.update([], 200, 200, now=1.39) is valid
    assert state.update([], 200, 200, now=1.41) is None
    assert state.status == "FORMA INSUFICIENTE"


def test_freeze_persists_until_second_toggle() -> None:
    hand = _hand(
        "h", "E", (50, 150), (50, 100),
        [(4, 0, 100), (8, 50, 0), (12, 100, 100)],
    )
    state = FingertipShapeState()
    frozen = state.update([hand], 200, 200, now=1.0)
    assert state.toggle_freeze(now=1.1)
    assert state.status == "CONGELADO"
    assert state.update([], 200, 200, now=99.0) is frozen
    assert state.toggle_freeze(now=100.0)
    assert state.status == "AO VIVO"
    assert state.update([], 200, 200, now=100.41) is None


def test_cannot_freeze_without_a_valid_shape() -> None:
    state = FingertipShapeState()
    assert not state.toggle_freeze(now=1.0)


def test_explicit_freeze_and_unfreeze_are_idempotent() -> None:
    hand = _hand(
        "h", "E", (50, 150), (50, 100),
        [(4, 0, 100), (8, 50, 0), (12, 100, 100)],
    )
    state = FingertipShapeState()

    # comandos de voz: "congela" e "continua" não dependem do estado atual, ao
    # contrário do toggle usado pela pinça.
    assert not state.unfreeze(now=1.0)
    assert not state.freeze()  # ainda sem forma válida

    state.update([hand], 200, 200, now=1.0)
    assert state.freeze()
    assert state.status == "CONGELADO"
    assert not state.freeze()  # já congelado: no-op

    assert state.unfreeze(now=2.0)
    assert state.status == "AO VIVO"
    assert not state.unfreeze(now=2.1)  # já ao vivo: no-op
