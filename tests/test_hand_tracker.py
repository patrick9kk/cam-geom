import pytest

from camgeom.hand_tracker import LandmarkSmoother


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

    smoother.discard_missing(1)
    result = smoother.smooth(1, _hand(0.9))
    assert result[0] == pytest.approx((0.9, 0.9, 0.0))
