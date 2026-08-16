"""Integração com MediaPipe Hands e suavização dos landmarks."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
import time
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
    """Média móvel independente por mão para diminuir tremores."""

    def __init__(self, window_size: int = 4) -> None:
        if window_size < 1:
            raise ValueError("A janela de suavização deve ser positiva.")
        self._history: dict[int, deque[tuple[Point3D, ...]]] = {}
        self._window_size = window_size

    def smooth(self, hand_index: int, landmarks: tuple[Point3D, ...]) -> tuple[Point3D, ...]:
        history = self._history.setdefault(hand_index, deque(maxlen=self._window_size))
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

    def discard_missing(self, visible_count: int) -> None:
        for index in tuple(self._history):
            if index >= visible_count:
                del self._history[index]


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
        for index, raw_hand in enumerate(hand_landmarks):
            points = tuple((point.x, point.y, point.z) for point in raw_hand)
            points = self._smoother.smooth(index, points)
            classification = handedness[index][0] if index < len(handedness) else None
            tracked.append(
                TrackedHand(
                    landmarks=points,
                    handedness=classification.category_name if classification else "Unknown",
                    score=float(classification.score) if classification else 0.0,
                )
            )
        self._smoother.discard_missing(len(tracked))
        return tracked

    def close(self) -> None:
        self._landmarker.close()

    def __enter__(self) -> "HandTracker":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
