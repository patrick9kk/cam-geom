"""Reconhecimento de gestos a partir dos 21 landmarks normalizados."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from camgeom.geometry import distance

Landmark = Sequence[float]

WRIST = 0
THUMB_IP, THUMB_TIP = 3, 4
INDEX_MCP, INDEX_PIP, INDEX_TIP = 5, 6, 8
MIDDLE_PIP, MIDDLE_TIP = 10, 12
RING_PIP, RING_TIP = 14, 16
PINKY_MCP, PINKY_PIP, PINKY_TIP = 17, 18, 20


def _validate(landmarks: Sequence[Landmark]) -> None:
    if len(landmarks) != 21:
        raise ValueError("São necessários os 21 landmarks da mão.")


def palm_size(landmarks: Sequence[Landmark]) -> float:
    _validate(landmarks)
    return max(distance(landmarks[INDEX_MCP][:2], landmarks[PINKY_MCP][:2]), 1e-6)


def pinch_ratio(landmarks: Sequence[Landmark]) -> float:
    """Distância pinça/largura da palma, estável em diferentes distâncias da câmera."""
    _validate(landmarks)
    return distance(landmarks[THUMB_TIP][:2], landmarks[INDEX_TIP][:2]) / palm_size(landmarks)


def is_pinching(landmarks: Sequence[Landmark], threshold: float = 0.42) -> bool:
    return pinch_ratio(landmarks) <= threshold


def _finger_extended(landmarks: Sequence[Landmark], pip: int, tip: int) -> bool:
    wrist = landmarks[WRIST][:2]
    return distance(landmarks[tip][:2], wrist) > distance(landmarks[pip][:2], wrist) * 1.12


def finger_states(landmarks: Sequence[Landmark]) -> tuple[bool, bool, bool, bool, bool]:
    _validate(landmarks)
    wrist = landmarks[WRIST][:2]
    thumb = distance(landmarks[THUMB_TIP][:2], wrist) > distance(
        landmarks[THUMB_IP][:2], wrist
    ) * 1.10
    return (
        thumb,
        _finger_extended(landmarks, INDEX_PIP, INDEX_TIP),
        _finger_extended(landmarks, MIDDLE_PIP, MIDDLE_TIP),
        _finger_extended(landmarks, RING_PIP, RING_TIP),
        _finger_extended(landmarks, PINKY_PIP, PINKY_TIP),
    )


def is_open_palm(landmarks: Sequence[Landmark]) -> bool:
    return all(finger_states(landmarks))


def is_l_gesture(landmarks: Sequence[Landmark]) -> bool:
    thumb, index, middle, ring, pinky = finger_states(landmarks)
    return thumb and index and not any((middle, ring, pinky))


@dataclass
class GestureLatch:
    """Converte um gesto contínuo em um único evento por ativação."""

    active: bool = False

    def rising_edge(self, current: bool) -> bool:
        triggered = current and not self.active
        self.active = current
        return triggered
