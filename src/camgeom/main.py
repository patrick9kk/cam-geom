"""CLI e loop principal do Cam Geom."""

from __future__ import annotations

import argparse
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from camgeom.camera import Camera, CameraError
from camgeom.geometry import angle_degrees
from camgeom.gestures import GestureLatch, is_l_gesture, is_open_palm, is_pinching
from camgeom.hand_tracker import HandTracker
from camgeom.overlay import Overlay, normalized_to_pixel
from camgeom.shapes import DrawingState

MODES = ("figura", "livre", "angulo")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="camgeom", description="Desenhe formas e meça ângulos usando a webcam."
    )
    parser.add_argument("--camera", type=int, default=0, help="índice da webcam (padrão: 0)")
    parser.add_argument("--width", type=int, default=1280, help="largura solicitada")
    parser.add_argument("--height", type=int, default=720, help="altura solicitada")
    parser.add_argument("--max-hands", type=int, choices=(1, 2), default=2)
    parser.add_argument("--mode", choices=MODES, default="figura", help="modo inicial")
    parser.add_argument("--no-mirror", action="store_true", help="não espelhar a imagem")
    parser.add_argument("--model", type=Path, help="arquivo .task alternativo do Hand Landmarker")
    parser.add_argument("--output-dir", type=Path, default=Path("captures"))
    return parser


def _next_mode(current: str) -> str:
    return MODES[(MODES.index(current) + 1) % len(MODES)]


def _save_frame(frame: Any, output_dir: Path, cv2: Any) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"camgeom-{datetime.now():%Y%m%d-%H%M%S}.png"
    if not cv2.imwrite(str(destination), frame):
        raise OSError(f"Não foi possível salvar {destination}.")
    return destination


def run(args: argparse.Namespace) -> int:
    import cv2

    state = DrawingState()
    overlay = Overlay()
    pinch_latch = GestureLatch()
    clear_latch = GestureLatch()
    mode = args.mode
    previous_time = time.perf_counter()
    fps = 0.0
    message = "Mostre uma mão para a câmera"

    try:
        with Camera(args.camera, args.width, args.height) as camera, HandTracker(
            max_hands=args.max_hands, model_path=args.model
        ) as tracker:
            while True:
                frame = camera.read()
                if not args.no_mirror:
                    frame = cv2.flip(frame, 1)
                hands = tracker.process(frame)
                height, width = frame.shape[:2]
                primary = hands[0] if hands else None

                pinching = bool(primary and is_pinching(primary.landmarks))
                open_palm = bool(primary and is_open_palm(primary.landmarks))
                if clear_latch.rising_edge(open_palm):
                    state.clear()
                    message = "Canvas limpo"

                if primary:
                    cursor = normalized_to_pixel(primary.landmarks[8], width, height)
                    if mode == "figura" and pinch_latch.rising_edge(pinching):
                        closed = state.add_vertex(cursor)
                        message = "Polígono fechado" if closed else "Vértice registrado"
                    elif mode == "livre":
                        state.update_freehand(cursor, pinching)
                        pinch_latch.rising_edge(pinching)
                        message = "Pinça: desenhar | palma aberta: limpar"
                    elif mode == "angulo":
                        pinch_latch.rising_edge(pinching)
                        if is_l_gesture(primary.landmarks):
                            wrist = normalized_to_pixel(primary.landmarks[0], width, height)
                            thumb = normalized_to_pixel(primary.landmarks[4], width, height)
                            index = normalized_to_pixel(primary.landmarks[8], width, height)
                            angle = angle_degrees(thumb, wrist, index)
                            overlay.draw_protractor(frame, wrist, thumb, index, angle)
                            message = "Transferidor virtual ativo"
                        else:
                            message = "Estenda polegar e indicador em forma de L"
                else:
                    pinch_latch.rising_edge(False)
                    clear_latch.rising_edge(False)
                    state.update_freehand((0, 0), False)
                    message = "Mostre uma mão para a câmera"

                current_time = time.perf_counter()
                elapsed = max(current_time - previous_time, 1e-6)
                instantaneous_fps = 1.0 / elapsed
                fps = instantaneous_fps if fps == 0 else fps * 0.9 + instantaneous_fps * 0.1
                previous_time = current_time

                overlay.draw_hands(frame, hands)
                overlay.draw_shapes(frame, state)
                overlay.draw_hud(frame, mode, fps, message)
                cv2.imshow("Cam Geom", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("c"):
                    state.clear()
                    message = "Canvas limpo"
                elif key == ord("m"):
                    mode = _next_mode(mode)
                    pinch_latch.rising_edge(False)
                    message = f"Modo alterado para {mode}"
                elif key == ord("s"):
                    saved = _save_frame(frame, args.output_dir, cv2)
                    message = f"Imagem salva: {saved.name}"
    finally:
        cv2.destroyAllWindows()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except (CameraError, RuntimeError, OSError) as error:
        print(f"Erro: {error}")
        return 1
