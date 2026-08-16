"""Renderização do vídeo, mãos, desenhos e informações da interface."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from camgeom.hand_tracker import HAND_CONNECTIONS, TrackedHand
from camgeom.shapes import DrawingState

Point = tuple[int, int]


def normalized_to_pixel(point: Sequence[float], width: int, height: int) -> Point:
    return (
        max(0, min(width - 1, int(point[0] * width))),
        max(0, min(height - 1, int(point[1] * height))),
    )


class Overlay:
    def __init__(self) -> None:
        import cv2

        self.cv2 = cv2
        self.white = (245, 245, 245)
        self.cyan = (255, 210, 40)
        self.green = (80, 220, 110)
        self.orange = (40, 160, 255)

    def draw_hands(self, frame: Any, hands: Sequence[TrackedHand]) -> None:
        height, width = frame.shape[:2]
        for hand in hands:
            points = [normalized_to_pixel(point, width, height) for point in hand.landmarks]
            for start, end in HAND_CONNECTIONS:
                self.cv2.line(frame, points[start], points[end], (90, 90, 90), 2)
            for point in points:
                self.cv2.circle(frame, point, 3, self.cyan, -1)
            self.cv2.circle(frame, points[8], 8, self.orange, 2)

    def draw_shapes(self, frame: Any, state: DrawingState) -> None:
        for stroke in state.strokes:
            integer_stroke = [(int(x), int(y)) for x, y in stroke]
            for start, end in zip(integer_stroke, integer_stroke[1:]):
                self.cv2.line(frame, start, end, self.cyan, 4, self.cv2.LINE_AA)

        vertices = [(int(x), int(y)) for x, y in state.vertices]
        for start, end in zip(vertices, vertices[1:]):
            self.cv2.line(frame, start, end, self.green, 3, self.cv2.LINE_AA)
        if state.closed and len(vertices) >= 3:
            self.cv2.line(frame, vertices[-1], vertices[0], self.green, 3, self.cv2.LINE_AA)
        for index, point in enumerate(vertices, start=1):
            self.cv2.circle(frame, point, 8, self.orange, -1)
            self.cv2.putText(
                frame, str(index), (point[0] + 10, point[1] - 10),
                self.cv2.FONT_HERSHEY_SIMPLEX, 0.55, self.white, 2, self.cv2.LINE_AA,
            )
        for point, angle in zip(vertices, state.angles):
            self.cv2.putText(
                frame, f"{angle:.1f} deg", (point[0] + 12, point[1] + 22),
                self.cv2.FONT_HERSHEY_SIMPLEX, 0.55, self.orange, 2, self.cv2.LINE_AA,
            )

    def draw_protractor(
        self, frame: Any, wrist: Point, thumb: Point, index: Point, angle: float
    ) -> None:
        self.cv2.line(frame, wrist, thumb, self.orange, 4, self.cv2.LINE_AA)
        self.cv2.line(frame, wrist, index, self.orange, 4, self.cv2.LINE_AA)
        self.cv2.circle(frame, wrist, 9, self.orange, -1)
        self.cv2.putText(
            frame, f"{angle:.1f} deg", (wrist[0] + 15, wrist[1] - 15),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.9, self.orange, 3, self.cv2.LINE_AA,
        )

    def draw_hud(self, frame: Any, mode: str, fps: float, message: str = "") -> None:
        height, width = frame.shape[:2]
        self.cv2.rectangle(frame, (0, 0), (width, 78), (20, 20, 20), -1)
        self.cv2.putText(
            frame, f"CAM GEOM | Modo: {mode.upper()}", (18, 31),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.72, self.white, 2, self.cv2.LINE_AA,
        )
        self.cv2.putText(
            frame, "M: modo  C: limpar  S: salvar  Q/ESC: sair", (18, 61),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.52, (190, 190, 190), 1, self.cv2.LINE_AA,
        )
        self.cv2.putText(
            frame, f"{fps:.0f} FPS", (max(10, width - 110), 31),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.6, self.green, 2, self.cv2.LINE_AA,
        )
        if message:
            self.cv2.putText(
                frame, message, (18, height - 22), self.cv2.FONT_HERSHEY_SIMPLEX,
                0.58, self.white, 2, self.cv2.LINE_AA,
            )
