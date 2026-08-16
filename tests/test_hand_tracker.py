import pytest

from camgeom.hand_tracker import LandmarkSmoother, _tracking_ids


def _hand(x: float) -> tuple[tuple[float, float, float], ...]:
    return tuple((x, x, 0.0) for _ in range(21))


def test_smooth_averages_recent_frames() -> None:
    smoother = LandmarkSmoother(window_size=2)
    smoother.smooth(0, _hand(0.10))
    result = smoother.smooth(0, _hand(0.20))
    assert result[0] == pytest.approx((0.15, 0.15, 0.0))


def test_large_jump_resets_history_instead_of_blending_hands() -> None:
    smoother = LandmarkSmoother(window_size=4)
    for _ in range(4):
        smoother.smooth(0, _hand(0.10))

    # Um salto grande no mesmo índice é tratado como outra mão, não como
    # movimento real da mesma mão: o histórico antigo não deve "puxar" a média.
    result = smoother.smooth(0, _hand(0.90))
    assert result[0] == pytest.approx((0.90, 0.90, 0.0))


def test_discard_missing_drops_history_for_absent_hands() -> None:
    smoother = LandmarkSmoother()
    smoother.smooth(0, _hand(0.1))
    smoother.smooth(1, _hand(0.2))

    smoother.discard_missing({0})
    result = smoother.smooth(1, _hand(0.9))
    assert result[0] == pytest.approx((0.9, 0.9, 0.0))


def test_handedness_keeps_close_hands_separate_when_result_order_swaps() -> None:
    smoother = LandmarkSmoother(window_size=4)
    first_ids = _tracking_ids(["Left", "Right"])
    smoother.smooth(first_ids[0], _hand(0.40))
    smoother.smooth(first_ids[1], _hand(0.55))

    swapped_ids = _tracking_ids(["Right", "Left"])
    right = smoother.smooth(swapped_ids[0], _hand(0.55))
    left = smoother.smooth(swapped_ids[1], _hand(0.40))

    assert right[0] == pytest.approx((0.55, 0.55, 0.0))
    assert left[0] == pytest.approx((0.40, 0.40, 0.0))


def test_tracking_ids_fall_back_to_indices_for_ambiguous_labels() -> None:
    assert _tracking_ids(["Unknown", "Unknown"]) == [("Unknown", 0), ("Unknown", 1)]
    assert _tracking_ids(["Left", "Left"]) == [("Left", 0), ("Left", 1)]
