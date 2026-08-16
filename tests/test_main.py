from camgeom.hand_tracker import TrackedHand
from camgeom.main import _fingertip_hands, _hand_label, build_parser


def _open_landmarks() -> tuple[tuple[float, float, float], ...]:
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
    return tuple(points)


def test_dedos_is_the_default_mode() -> None:
    assert build_parser().parse_args([]).mode == "dedos"


def test_hand_labels_are_stable_and_localized() -> None:
    assert _hand_label("Left", 0, mirrored=True) == "E"
    assert _hand_label("Right", 0, mirrored=True) == "D"
    assert _hand_label("Unknown", 1, mirrored=True) == "M2"


def test_hand_labels_swap_when_the_frame_is_not_mirrored() -> None:
    # O MediaPipe assume entrada espelhada (selfie); sem espelhar o frame antes
    # de rastrear (--no-mirror), o rótulo Left/Right sai invertido em relação
    # à mão real e precisa ser trocado na aplicação.
    assert _hand_label("Left", 0, mirrored=False) == "D"
    assert _hand_label("Right", 0, mirrored=False) == "E"
    assert _hand_label("Unknown", 1, mirrored=False) == "M2"


def test_converts_extended_landmarks_to_pixel_vertices() -> None:
    tracked = TrackedHand(_open_landmarks(), "Left", 0.99)
    groups = _fingertip_hands([tracked], 200, 100, mirrored=True)
    assert len(groups) == 1
    assert groups[0].hand_label == "E"
    assert [vertex.landmark_index for vertex in groups[0].vertices] == [4, 8, 12, 16, 20]
    assert groups[0].vertices[1].position == (80, 20)


def test_converts_extended_landmarks_when_not_mirrored() -> None:
    tracked = TrackedHand(_open_landmarks(), "Left", 0.99)
    groups = _fingertip_hands([tracked], 200, 100, mirrored=False)
    assert groups[0].hand_label == "D"
