"""CLI e loop principal do Cam Geom."""

from __future__ import annotations

import argparse
import contextlib
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from camgeom.camera import Camera, CameraError
from camgeom.fingertip_shape import (
    FingertipShapeState,
    FingerVertex,
    HandFingertips,
)
from camgeom.geometry import angle_degrees
from camgeom.gestures import (
    GestureLatch,
    HoldTimer,
    extended_fingertips,
    is_closed_fist,
    is_l_gesture,
    is_open_palm,
    is_pinching,
)
from camgeom.hand_tracker import HandTracker, TrackedHand
from camgeom.overlay import Overlay, normalized_to_pixel
from camgeom.shapes import DrawingState
from camgeom.voice import VoiceCommandListener

MODES = ("dedos", "figura", "livre", "angulo")
PALM_LANDMARKS = (0, 5, 9, 13, 17)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="camgeom", description="Desenhe formas e meça ângulos usando a webcam."
    )
    parser.add_argument("--camera", type=int, default=0, help="índice da webcam (padrão: 0)")
    parser.add_argument("--width", type=int, default=1280, help="largura solicitada")
    parser.add_argument("--height", type=int, default=720, help="altura solicitada")
    parser.add_argument("--max-hands", type=int, choices=(1, 2), default=2)
    parser.add_argument(
        "--mode", choices=MODES, default="dedos", help="modo inicial (padrão: dedos)"
    )
    parser.add_argument("--no-mirror", action="store_true", help="não espelhar a imagem")
    parser.add_argument("--model", type=Path, help="arquivo .task alternativo do Hand Landmarker")
    parser.add_argument("--output-dir", type=Path, default=Path("captures"))
    parser.add_argument(
        "--voice",
        action="store_true",
        help="ativa comandos de voz para congelar/retomar no modo dedos (diga "
        "'congela' ou 'continua'); evita que o gesto de pinça mexa na figura",
    )
    parser.add_argument(
        "--voice-model", type=Path, help="diretório alternativo do modelo de voz do Vosk"
    )
    return parser


def _next_mode(current: str) -> str:
    return MODES[(MODES.index(current) + 1) % len(MODES)]


def _save_frame(frame: Any, output_dir: Path, cv2: Any) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    destination = output_dir / f"camgeom-{datetime.now().astimezone():%Y%m%d-%H%M%S}.png"
    if not cv2.imwrite(str(destination), frame):
        raise OSError(f"Não foi possível salvar {destination}.")
    return destination


def _hand_label(handedness: str, index: int, mirrored: bool) -> str:
    """Rotula o lado da mão a partir da classificação de handedness do MediaPipe.

    O MediaPipe assume que a imagem de entrada está espelhada (visão selfie);
    quando o frame passado ao rastreador não é espelhado, a documentação
    orienta a trocar o rótulo Left/Right na aplicação, senão o lado exibido
    fica invertido em relação à mão real do usuário.
    """
    labels = {"Left": "E", "Right": "D"} if mirrored else {"Left": "D", "Right": "E"}
    return labels.get(handedness, f"M{index + 1}")


def _fingertip_hands(
    hands: list[TrackedHand], width: int, height: int, mirrored: bool
) -> list[HandFingertips]:
    groups: list[HandFingertips] = []
    for index, hand in enumerate(hands):
        hand_label = _hand_label(hand.handedness, index, mirrored)
        hand_id = f"{hand.handedness}:{index}"
        palm_points = [
            normalized_to_pixel(hand.landmarks[landmark], width, height)
            for landmark in PALM_LANDMARKS
        ]
        palm_center = (
            sum(point[0] for point in palm_points) / len(palm_points),
            sum(point[1] for point in palm_points) / len(palm_points),
        )
        vertices = tuple(
            FingerVertex(
                hand_id=hand_id,
                hand_label=hand_label,
                landmark_index=landmark,
                position=normalized_to_pixel(position, width, height),
            )
            for landmark, position in extended_fingertips(hand.landmarks)
        )
        groups.append(
            HandFingertips(
                hand_id=hand_id,
                hand_label=hand_label,
                wrist=normalized_to_pixel(hand.landmarks[0], width, height),
                palm_center=palm_center,
                vertices=vertices,
            )
        )
    return groups


def run(args: argparse.Namespace) -> int:
    import cv2

    state = DrawingState()
    fingertip_state = FingertipShapeState()
    overlay = Overlay()
    pinch_latch = GestureLatch()
    clear_latch = GestureLatch()
    fist_timer = HoldTimer(0.8)
    mode = args.mode
    previous_time = time.perf_counter()
    fps = 0.0
    message = "Mostre uma mão para a câmera"

    try:
        voice_context = (
            VoiceCommandListener(model_path=args.voice_model)
            if args.voice
            else contextlib.nullcontext()
        )
        with Camera(args.camera, args.width, args.height) as camera, HandTracker(
            max_hands=args.max_hands, model_path=args.model
        ) as tracker, voice_context as voice_listener:
            while True:
                frame = camera.read()
                if not args.no_mirror:
                    frame = cv2.flip(frame, 1)
                hands = tracker.process(frame)
                height, width = frame.shape[:2]
                primary = hands[0] if hands else None
                frame_time = time.perf_counter()
                any_pinching = any(is_pinching(hand.landmarks) for hand in hands)

                if mode == "dedos":
                    closed_fist = bool(hands) and any(
                        is_closed_fist(hand.landmarks) for hand in hands
                    )
                    # O punho fechado tem prioridade sobre a pinça: com duas mãos, os
                    # dois gestos podem completar no mesmo frame, e uma prioridade
                    # implícita (ordem de execução) deixaria a mensagem de uma delas
                    # sumir sem aviso quando isso acontecesse.
                    fist_completed = fist_timer.update(
                        closed_fist and not any_pinching, frame_time
                    )
                    pinch_started = pinch_latch.rising_edge(any_pinching)
                    voice_command = voice_listener.poll() if voice_listener is not None else None
                    if fist_completed:
                        fingertip_state.clear()
                        message = "Medição limpa"
                    elif pinch_started and fingertip_state.toggle_freeze(frame_time):
                        message = (
                            "Medição congelada"
                            if fingertip_state.frozen
                            else "Medição ao vivo"
                        )
                    elif voice_command == "pausar" and fingertip_state.freeze():
                        message = "Medição congelada (voz)"
                    elif voice_command == "continuar" and fingertip_state.unfreeze(frame_time):
                        message = "Medição ao vivo (voz)"
                    fingertip_state.update(
                        _fingertip_hands(hands, width, height, not args.no_mirror),
                        width,
                        height,
                        frame_time,
                    )
                    if not fist_completed and not any_pinching and voice_command is None:
                        pause_hint = "diga 'congela'" if voice_listener is not None else "pinça: congelar"
                        resume_hint = "diga 'continua'" if voice_listener is not None else "pinça: voltar ao vivo"
                        message = {
                            "AO VIVO": f"Estenda 3 ou mais dedos | {pause_hint}",
                            "CONGELADO": f"{resume_hint} | punho: limpar",
                            "FORMA INSUFICIENTE": "Estenda pelo menos 3 dedos",
                        }[fingertip_state.status]
                    clear_latch.rising_edge(False)
                elif primary:
                    fist_timer.reset()
                    pinching = is_pinching(primary.landmarks)
                    open_palm = is_open_palm(primary.landmarks)
                    if clear_latch.rising_edge(open_palm):
                        state.clear()
                        message = "Canvas limpo"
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
                    fist_timer.reset()
                    state.update_freehand((0, 0), False)
                    message = "Mostre uma mão para a câmera"

                current_time = time.perf_counter()
                elapsed = max(current_time - previous_time, 1e-6)
                instantaneous_fps = 1.0 / elapsed
                fps = instantaneous_fps if fps == 0 else fps * 0.9 + instantaneous_fps * 0.1
                previous_time = current_time

                if mode == "dedos":
                    overlay.draw_fingertip_shape(frame, fingertip_state)
                else:
                    overlay.draw_shapes(frame, state)
                overlay.draw_hands(frame, hands)
                overlay.draw_hud(frame, mode, fps, message)
                cv2.imshow("Cam Geom", frame)
                key = cv2.waitKey(1) & 0xFF
                if key in (27, ord("q")):
                    break
                if key == ord("c"):
                    state.clear()
                    fingertip_state.clear()
                    message = "Canvas limpo"
                elif key == ord("m"):
                    mode = _next_mode(mode)
                    pinch_latch.rising_edge(False)
                    clear_latch.rising_edge(False)
                    fist_timer.reset()
                    state.update_freehand((0, 0), False)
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
