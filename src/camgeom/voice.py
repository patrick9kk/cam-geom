"""Comandos de voz para pausar/retomar a medição sem precisar de gesto.

A pinça usada para congelar a figura no modo `dedos` mexe justamente nos dedos que
formam a figura, então o próprio gesto de congelar pode distorcer o desenho no
instante em que ele é capturado. Comandos de voz evitam esse problema.

As palavras foram escolhidas testando o modelo pt pequeno do Vosk com síntese de
voz real: "pausar" (infinitivo) é reconhecido de forma pouco confiável por esse
modelo (sai como "usar"/"para usar"), então a palavra priorizada é "congela"
(também já usada nas mensagens da interface). A lista de sinônimos foi mantida
curta de propósito — palavras muito comuns no dia a dia (como "para"/"parar")
foram descartadas mesmo reconhecendo bem, porque o microfone escuta o tempo
todo e uma palavra comum demais dispara o comando por engano em conversas
próximas que não têm nada a ver com o app.
"""

from __future__ import annotations

import json
import queue
from pathlib import Path
from typing import Any

from camgeom.voice_model import ensure_voice_model

SAMPLE_RATE = 16000
BLOCK_SIZE = 4000

_PAUSE_WORDS = frozenset({"congela", "congelar", "pausa"})
_RESUME_WORDS = frozenset({"continua", "continuar", "retoma", "retomar"})
_UNKNOWN_TOKEN = "[unk]"
_GRAMMAR = json.dumps([*sorted(_PAUSE_WORDS | _RESUME_WORDS), _UNKNOWN_TOKEN])
"""Restringe o vocabulário do reconhecedor às nossas palavras (+ um coletor "[unk]"
para todo o resto). Sem isso, o Vosk tenta encaixar qualquer fala próxima em alguma
palavra do vocabulário completo, o que piora tanto a taxa de acerto das palavras de
comando quanto o risco de falso positivo em conversas que não têm nada a ver."""


def match_command(text: str) -> str | None:
    """Retorna "pausar", "continuar" ou None a partir do texto reconhecido pelo Vosk."""
    words = text.lower().split()
    for word in words:
        if word in _PAUSE_WORDS:
            return "pausar"
        if word in _RESUME_WORDS:
            return "continuar"
    return None


class VoiceCommandListener:
    """Escuta o microfone em segundo plano e disponibiliza comandos reconhecidos."""

    def __init__(self, model_path: Path | None = None, device: int | str | None = None) -> None:
        try:
            import sounddevice as sd
            from vosk import KaldiRecognizer, Model, SetLogLevel
        except ImportError as error:
            raise RuntimeError(
                "Reconhecimento de voz requer as dependências opcionais: instale com "
                '`pip install -e ".[voice]"`.'
            ) from error

        SetLogLevel(-1)
        model_dir = ensure_voice_model(model_path)
        self._recognizer = KaldiRecognizer(Model(str(model_dir)), SAMPLE_RATE, _GRAMMAR)
        self._commands: queue.Queue[str] = queue.Queue()
        self._last_fired_command: str | None = None
        try:
            self._stream = sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                blocksize=BLOCK_SIZE,
                dtype="int16",
                channels=1,
                device=device,
                callback=self._on_audio,
            )
            self._stream.start()
        except Exception as error:  # sounddevice levanta tipos variados (PortAudioError etc.)
            raise RuntimeError(
                "Não foi possível abrir o microfone para o reconhecimento de voz."
            ) from error

    def _on_audio(self, indata: Any, frames: int, time_info: Any, status: Any) -> None:
        # Usa o resultado parcial (antes do reconhecedor detectar silêncio no fim
        # da fala) para reagir assim que a palavra de comando aparece, em vez de
        # esperar a frase inteira terminar — é o que fazia parecer que o app
        # "não entendia" da primeira vez.
        is_final = self._recognizer.AcceptWaveform(bytes(indata))
        if is_final:
            text = json.loads(self._recognizer.Result()).get("text", "")
        else:
            text = json.loads(self._recognizer.PartialResult()).get("partial", "")

        command = match_command(text)
        if command is not None and command != self._last_fired_command:
            self._commands.put(command)
            self._last_fired_command = command
        if is_final:
            # frase terminou: a próxima pode repetir o mesmo comando normalmente.
            self._last_fired_command = None

    def poll(self) -> str | None:
        """Retorna o comando mais recente reconhecido desde a última chamada, ou None."""
        command: str | None = None
        while True:
            try:
                command = self._commands.get_nowait()
            except queue.Empty:
                return command

    def close(self) -> None:
        self._stream.stop()
        self._stream.close()

    def __enter__(self) -> VoiceCommandListener:  # noqa: PYI034 - Python 3.10
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
