from camgeom.gestures import GestureLatch, is_open_palm, is_pinching


def _open_hand() -> list[tuple[float, float, float]]:
    points = [(0.5, 0.9, 0.0)] * 21
    values = {
        0: (0.5, 0.9, 0), 3: (0.30, 0.65, 0), 4: (0.15, 0.55, 0),
        5: (0.40, 0.65, 0), 6: (0.40, 0.50, 0), 8: (0.40, 0.20, 0),
        9: (0.50, 0.62, 0), 10: (0.50, 0.47, 0), 12: (0.50, 0.15, 0),
        13: (0.60, 0.65, 0), 14: (0.60, 0.50, 0), 16: (0.60, 0.22, 0),
        17: (0.70, 0.70, 0), 18: (0.70, 0.56, 0), 20: (0.70, 0.30, 0),
    }
    for index, point in values.items():
        points[index] = point
    return points


def test_detects_open_palm() -> None:
    assert is_open_palm(_open_hand())


def test_detects_normalized_pinch() -> None:
    hand = _open_hand()
    hand[4] = (0.405, 0.205, 0)
    assert is_pinching(hand)


def test_latch_only_triggers_on_rising_edge() -> None:
    latch = GestureLatch()
    assert latch.rising_edge(True)
    assert not latch.rising_edge(True)
    assert not latch.rising_edge(False)
    assert latch.rising_edge(True)
