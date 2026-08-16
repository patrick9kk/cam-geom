"""Renderização do vídeo, mãos, desenhos e informações da interface."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise
from typing import Any

from camgeom.fingertip_shape import FingertipShapeState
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
            for start, end in pairwise(integer_stroke):
                self.cv2.line(frame, start, end, self.cyan, 4, self.cv2.LINE_AA)

        vertices = [(int(x), int(y)) for x, y in state.vertices]
        for start, end in pairwise(vertices):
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

    def draw_fingertip_shape(self, frame: Any, state: FingertipShapeState) -> None:
        """Desenha polígono dinâmico, ângulos e painel de medições."""
        import numpy as np

        measurement = state.measurement
        if measurement is not None:
            _, width = frame.shape[:2]
            panel_left = width - min(300, max(160, int(width * 0.28))) - 6
            occupied_labels: list[tuple[int, int, int, int]] = []
            points = np.asarray(
                [vertex.position for vertex in measurement.vertices], dtype=np.int32
            ).reshape((-1, 1, 2))
            translucent = frame.copy()
            self.cv2.fillPoly(translucent, [points], self.green, self.cv2.LINE_AA)
            self.cv2.addWeighted(translucent, 0.22, frame, 0.78, 0, frame)
            self.cv2.polylines(frame, [points], True, self.green, 3, self.cv2.LINE_AA)
            for vertex, angle in zip(
                measurement.vertices, measurement.internal_angles, strict=True
            ):
                point = (int(vertex.position[0]), int(vertex.position[1]))
                self.cv2.circle(frame, point, 8, self.orange, -1)
                self._draw_collision_aware_label(
                    frame=frame,
                    text=f"{vertex.display_label} {angle:.1f} deg",
                    point=point,
                    occupied=occupied_labels,
                    right_limit=panel_left,
                )
        self._draw_fingertip_panel(frame, state)

    def _draw_collision_aware_label(
        self,
        frame: Any,
        text: str,
        point: Point,
        occupied: list[tuple[int, int, int, int]],
        right_limit: int,
    ) -> None:
        """Posiciona rótulos próximos sem sobreposição sempre que houver espaço."""
        font = self.cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.48
        thickness = 2
        (text_width, text_height), baseline = self.cv2.getTextSize(
            text, font, scale, thickness
        )
        frame_height, frame_width = frame.shape[:2]
        usable_right = max(20, min(right_limit, frame_width - 5))
        raw_candidates = [
            (point[0] + 10, point[1] - 10),
            (point[0] + 10, point[1] + text_height + 18),
            (point[0] - text_width - 10, point[1] - 10),
            (point[0] - text_width - 10, point[1] + text_height + 18),
        ]
        for offset in (22, 44, 66):
            raw_candidates.extend(
                [
                    (point[0] + 10, point[1] - 10 - offset),
                    (point[0] - text_width - 10, point[1] - 10 - offset),
                ]
            )

        selected: tuple[int, int, int, int] | None = None
        selected_origin = (5, max(85 + text_height, point[1] - 10))
        seen: set[tuple[int, int]] = set()
        for raw_x, raw_y in raw_candidates:
            x = max(5, min(raw_x, usable_right - text_width))
            y = max(85 + text_height, min(raw_y, frame_height - baseline - 5))
            if (x, y) in seen:
                continue
            seen.add((x, y))
            rectangle = (
                x - 3,
                y - text_height - 3,
                x + text_width + 3,
                y + baseline + 3,
            )
            overlaps = any(
                rectangle[0] < other[2]
                and rectangle[2] > other[0]
                and rectangle[1] < other[3]
                and rectangle[3] > other[1]
                for other in occupied
            )
            if not overlaps:
                selected = rectangle
                selected_origin = (x, y)
                break
        if selected is None:
            x, y = selected_origin
            selected = (x - 3, y - text_height - 3, x + text_width + 3, y + baseline + 3)
        occupied.append(selected)
        self.cv2.putText(
            frame,
            text,
            selected_origin,
            font,
            scale,
            self.white,
            thickness,
            self.cv2.LINE_AA,
        )

    def _draw_fingertip_panel(self, frame: Any, state: FingertipShapeState) -> None:
        height, width = frame.shape[:2]
        panel_width = min(300, max(160, int(width * 0.28)))
        left = width - panel_width
        top = 88
        measurement = state.measurement
        opening_count = len(measurement.openings) if measurement else 0
        first_opening_y = top + 120
        available_lines = max(0, (height - 18 - first_opening_y) // 22 + 1)
        visible_openings = min(opening_count, available_lines)
        bottom = min(height - 10, top + 118 + visible_openings * 22)
        translucent = frame.copy()
        self.cv2.rectangle(translucent, (left, top), (width - 8, bottom), (20, 20, 20), -1)
        self.cv2.addWeighted(translucent, 0.82, frame, 0.18, 0, frame)
        status_color = self.orange if state.frozen else self.green
        if measurement is None:
            status_color = (150, 150, 150)
        self.cv2.putText(
            frame, "MEDIDAS DOS DEDOS", (left + 10, top + 24),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, self.white, 1, self.cv2.LINE_AA,
        )
        self.cv2.putText(
            frame, state.status, (left + 10, top + 48),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, status_color, 2, self.cv2.LINE_AA,
        )
        if measurement is None:
            self.cv2.putText(
                frame, "Area: --", (left + 10, top + 78),
                self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, self.white, 1, self.cv2.LINE_AA,
            )
            return
        self.cv2.putText(
            frame, f"Area: {measurement.area_px2:.0f} px2", (left + 10, top + 76),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, self.white, 1, self.cv2.LINE_AA,
        )
        self.cv2.putText(
            frame, f"Quadro: {measurement.area_percentage:.1f}%", (left + 10, top + 98),
            self.cv2.FONT_HERSHEY_SIMPLEX, 0.48, self.white, 1, self.cv2.LINE_AA,
        )
        openings_to_draw = list(measurement.openings[:visible_openings])
        hidden_count = opening_count - visible_openings
        if hidden_count > 0 and visible_openings > 0:
            openings_to_draw = openings_to_draw[:-1]
        for index, opening in enumerate(openings_to_draw):
            self.cv2.putText(
                frame,
                f"{opening.label}: {opening.angle:.1f} deg",
                (left + 10, top + 120 + index * 22),
                self.cv2.FONT_HERSHEY_SIMPLEX,
                0.44,
                self.cyan,
                1,
                self.cv2.LINE_AA,
            )
        if hidden_count > 0 and visible_openings > 0:
            self.cv2.putText(
                frame,
                f"+{hidden_count + 1} aberturas",
                (left + 10, first_opening_y + (visible_openings - 1) * 22),
                self.cv2.FONT_HERSHEY_SIMPLEX,
                0.44,
                self.cyan,
                1,
                self.cv2.LINE_AA,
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
