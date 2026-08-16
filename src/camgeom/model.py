"""Download e validação do modelo oficial do MediaPipe Hand Landmarker."""

from __future__ import annotations

import hashlib
import os
import shutil
import urllib.error
import urllib.request
from pathlib import Path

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


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ensure_hand_model(path: Path | None = None) -> Path:
    """Retorna modelo válido; baixa o artefato oficial apenas quando necessário."""
    if path is not None:
        if not path.is_file():
            raise RuntimeError(
                f"Arquivo de modelo não encontrado: {path}. "
                "Informe um --model existente ou omita a opção para baixar o padrão."
            )
        if _sha256(path) != MODEL_SHA256:
            raise RuntimeError(f"O modelo informado é inválido: {path}")
        return path

    destination = default_model_path()
    if destination.is_file() and _sha256(destination) == MODEL_SHA256:
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(".download")
    try:
        request = urllib.request.Request(MODEL_URL, headers={"User-Agent": "CamGeom/1.0"})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open("wb") as output:
            shutil.copyfileobj(response, output)
        if _sha256(partial) != MODEL_SHA256:
            raise RuntimeError("O modelo baixado não passou na verificação SHA-256.")
        partial.replace(destination)
    except (OSError, urllib.error.URLError) as error:
        raise RuntimeError(
            "Não foi possível obter o modelo oficial do MediaPipe. "
            "Verifique a internet ou informe um arquivo com --model."
        ) from error
    finally:
        partial.unlink(missing_ok=True)
    return destination
