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
FINGERTIP_LANDMARKS = (THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP)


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


def _finger_extended(
    landmarks: Sequence[Landmark], pip: int, tip: int, threshold: float = 1.12
) -> bool:
    wrist = landmarks[WRIST][:2]
    return distance(landmarks[tip][:2], wrist) > distance(landmarks[pip][:2], wrist) * threshold


def finger_states(landmarks: Sequence[Landmark]) -> tuple[bool, bool, bool, bool, bool]:
    _validate(landmarks)
    return (
        _finger_extended(landmarks, THUMB_IP, THUMB_TIP, threshold=1.10),
        _finger_extended(landmarks, INDEX_PIP, INDEX_TIP),
        _finger_extended(landmarks, MIDDLE_PIP, MIDDLE_TIP),
        _finger_extended(landmarks, RING_PIP, RING_TIP),
        _finger_extended(landmarks, PINKY_PIP, PINKY_TIP),
    )


def extended_fingertips(landmarks: Sequence[Landmark]) -> list[tuple[int, tuple[float, float]]]:
    """Retorna índice e posição 2D das pontas dos dedos estendidos."""
    states = finger_states(landmarks)
    return [
        (tip, (float(landmarks[tip][0]), float(landmarks[tip][1])))
        for tip, extended in zip(FINGERTIP_LANDMARKS, states, strict=True)
        if extended
    ]


def is_open_palm(landmarks: Sequence[Landmark]) -> bool:
    return all(finger_states(landmarks))


def is_closed_fist(landmarks: Sequence[Landmark]) -> bool:
    """Verdadeiro somente quando nenhum dos cinco dedos está estendido."""
    return not any(finger_states(landmarks))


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


@dataclass
class HoldTimer:
    """Dispara uma vez quando um gesto permanece ativo continuamente."""

    duration: float
    _started_at: float | None = None
    _triggered: bool = False

    def __post_init__(self) -> None:
        if self.duration <= 0:
            raise ValueError("A duração deve ser positiva.")

    def update(self, active: bool, now: float) -> bool:
        if not active:
            self.reset()
            return False
        if self._started_at is None or now < self._started_at:
            self._started_at = now
            self._triggered = False
            return False
        if not self._triggered and now - self._started_at >= self.duration - 1e-9:
            self._triggered = True
            return True
        return False

    def reset(self) -> None:
        self._started_at = None
        self._triggered = False
