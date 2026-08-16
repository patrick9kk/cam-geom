import pytest

from camgeom.shapes import DrawingState


def test_polygon_closes_near_first_vertex() -> None:
    state = DrawingState()
    assert not state.add_vertex((10, 10))
    assert not state.add_vertex((110, 10))
    assert not state.add_vertex((110, 110))
    assert state.add_vertex((12, 12), close_distance=10)
    assert state.closed
    assert len(state.vertices) == 3
    assert state.angles == pytest.approx([45, 90, 45])


def test_freehand_creates_separate_strokes() -> None:
    state = DrawingState()
    state.update_freehand((1, 1), True)
    state.update_freehand((2, 2), True)
    state.update_freehand((0, 0), False)
    state.update_freehand((3, 3), True)
    assert state.strokes == [[(1, 1), (2, 2)], [(3, 3)]]


def test_clear_resets_everything() -> None:
    state = DrawingState(vertices=[(1, 1)], strokes=[[(2, 2)]], closed=True)
    state.clear()
    assert state.vertices == []
    assert state.strokes == []
    assert not state.closed
