"""Integração com MediaPipe Hands e suavização dos landmarks."""

from __future__ import annotations

import math
import time
from collections import deque
from collections.abc import Hashable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from camgeom.model import ensure_hand_model

Point3D = tuple[float, float, float]

HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
)


@dataclass(frozen=True)
class TrackedHand:
    landmarks: tuple[Point3D, ...]
    handedness: str
    score: float


class LandmarkSmoother:
    """Média móvel independente por mão para diminuir tremores.

    O índice de mão do MediaPipe reflete a posição no resultado do frame atual,
    não uma identidade estável entre frames: quando uma mão some ou aparece, a
    mão que ocupa um índice pode mudar de um frame para o outro. Um salto grande
    na posição do punho é tratado como troca de mão e reinicia o histórico
    daquele índice, em vez de misturar médias de mãos diferentes.
    """

    def __init__(self, window_size: int = 4, jump_reset_distance: float = 0.2) -> None:
        if window_size < 1:
            raise ValueError("A janela de suavização deve ser positiva.")
        self._history: dict[Hashable, deque[tuple[Point3D, ...]]] = {}
        self._window_size = window_size
        self._jump_reset_distance = jump_reset_distance

    def smooth(self, hand_id: Hashable, landmarks: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
        history = self._history.setdefault(hand_id, deque(maxlen=self._window_size))
        if history and self._looks_like_different_hand(history[-1], landmarks):
            history.clear()
        history.append(landmarks)
        averaged = []
        for index in range(len(landmarks)):
            averaged.append(
                tuple(
                    sum(frame[index][axis] for frame in history) / len(history)
                    for axis in range(3)
                )
            )
        return tuple(averaged)  # type: ignore[return-value]

    def _looks_like_different_hand(
        self, previous: tuple[Point3D, ...], current: tuple[Point3D, ...]
    ) -> bool:
        wrist_jump = math.dist(previous[0][:2], current[0][:2])
        return wrist_jump > self._jump_reset_distance

    def discard_missing(self, visible_ids: set[Hashable]) -> None:
        for hand_id in tuple(self._history):
            if hand_id not in visible_ids:
                del self._history[hand_id]


def _tracking_ids(handedness: list[str]) -> list[Hashable]:
    """Usa handedness estável; recorre ao índice apenas para rótulos ambíguos."""
    counts = {label: handedness.count(label) for label in set(handedness)}
    return [
        label if label != "Unknown" and counts[label] == 1 else (label, index)
        for index, label in enumerate(handedness)
    ]


class HandTracker:
    def __init__(
        self,
        max_hands: int = 2,
        detection_confidence: float = 0.6,
        tracking_confidence: float = 0.6,
        smoothing_window: int = 4,
        model_path: Path | None = None,
    ) -> None:
        import mediapipe as mp

        model = ensure_hand_model(model_path)
        options = mp.tasks.vision.HandLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(model)),
            running_mode=mp.tasks.vision.RunningMode.VIDEO,
            num_hands=max_hands,
            min_hand_detection_confidence=detection_confidence,
            min_hand_presence_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )
        self._landmarker: Any = mp.tasks.vision.HandLandmarker.create_from_options(options)
        self._mp = mp
        self._last_timestamp_ms = -1
        self._smoother = LandmarkSmoother(smoothing_window)

    def process(self, frame: Any) -> list[TrackedHand]:
        import cv2

        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = self._mp.Image(image_format=self._mp.ImageFormat.SRGB, data=rgb_frame)
        timestamp_ms = max(time.monotonic_ns() // 1_000_000, self._last_timestamp_ms + 1)
        self._last_timestamp_ms = timestamp_ms
        result = self._landmarker.detect_for_video(image, timestamp_ms)
        tracked: list[TrackedHand] = []
        hand_landmarks = result.hand_landmarks or []
        handedness = result.handedness or []
        classifications = [
            labels[0] if labels else None for labels in handedness[: len(hand_landmarks)]
        ]
        classifications.extend([None] * (len(hand_landmarks) - len(classifications)))
        hand_labels = [
            classification.category_name if classification else "Unknown"
            for classification in classifications
        ]
        tracking_ids = _tracking_ids(hand_labels)
        for index, raw_hand in enumerate(hand_landmarks):
            points = tuple((point.x, point.y, point.z) for point in raw_hand)
            points = self._smoother.smooth(tracking_ids[index], points)
            classification = classifications[index]
            tracked.append(
                TrackedHand(
                    landmarks=points,
                    handedness=classification.category_name if classification else "Unknown",
                    score=float(classification.score) if classification else 0.0,
                )
            )
        self._smoother.discard_missing(set(tracking_ids))
        return tracked

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> HandTracker:  # noqa: PYI034 - compatível com Python 3.10
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
