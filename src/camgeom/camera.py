"""Captura segura de frames da webcam."""

from __future__ import annotations

from typing import Any


class CameraError(RuntimeError):
    """Erro ao abrir ou ler a webcam."""


class Camera:
    def __init__(self, index: int = 0, width: int = 1280, height: int = 720) -> None:
        import cv2

        self._capture: Any = cv2.VideoCapture(index)
        self._capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        if not self._capture.isOpened():
            self._capture.release()
            raise CameraError(
                f"Não foi possível abrir a câmera {index}. Tente outro valor em --camera."
            )

    def read(self) -> Any:
        success, frame = self._capture.read()
        if not success or frame is None:
            raise CameraError("A webcam parou de fornecer imagens.")
        return frame

    def close(self) -> None:
        self._capture.release()

    def __enter__(self) -> Camera:  # noqa: PYI034 - compatível com Python 3.10
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
