"""Download e validação do modelo oficial do MediaPipe Hand Landmarker."""

from __future__ import annotations

import os
import urllib.error
from pathlib import Path

from camgeom.download import download_and_verify, sha256_of

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/hand_landmarker/"
    "hand_landmarker/float16/1/hand_landmarker.task"
)
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"


def default_model_path() -> Path:
    """Usa a pasta local de dados da plataforma, fora do repositório."""
    if local_app_data := os.environ.get("LOCALAPPDATA"):
        base = Path(local_app_data)
    else:
        base = Path.home() / ".cache"
    return base / "camgeom" / "models" / "hand_landmarker.task"


def ensure_hand_model(path: Path | None = None) -> Path:
    """Retorna modelo válido; baixa o artefato oficial apenas quando necessário."""
    if path is not None:
        if not path.is_file():
            raise RuntimeError(
                f"Arquivo de modelo não encontrado: {path}. "
                "Informe um --model existente ou omita a opção para baixar o padrão."
            )
        if sha256_of(path) != MODEL_SHA256:
            raise RuntimeError(f"O modelo informado é inválido: {path}")
        return path

    destination = default_model_path()
    if destination.is_file() and sha256_of(destination) == MODEL_SHA256:
        return destination

    try:
        download_and_verify(MODEL_URL, MODEL_SHA256, destination, user_agent="CamGeom/1.1")
    except (OSError, urllib.error.URLError) as error:
        raise RuntimeError(
            "Não foi possível obter o modelo oficial do MediaPipe. "
            "Verifique a internet ou informe um arquivo com --model."
        ) from error
    return destination
