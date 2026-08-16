"""Download e cache do modelo de reconhecimento de voz (Vosk, português)."""

from __future__ import annotations

import shutil
import tempfile
import urllib.error
import zipfile
from pathlib import Path

from camgeom.download import download_and_verify
from camgeom.model import default_model_path

MODEL_URL = "https://alphacephei.com/vosk/models/vosk-model-small-pt-0.3.zip"
MODEL_SHA256 = "6e1ce909032e1afa7a88e68a3d628ecafff302bdf195befab308826c395e93b7"
MODEL_DIR_NAME = "vosk-model-small-pt-0.3"
_VERIFIED_MARKER = ".sha256-verificado"


def default_voice_model_dir() -> Path:
    """Usa a mesma pasta local de dados do modelo do MediaPipe."""
    return default_model_path().parent / MODEL_DIR_NAME


def ensure_voice_model(path: Path | None = None) -> Path:
    """Retorna o diretório do modelo de voz; baixa e extrai o artefato oficial se preciso."""
    if path is not None:
        if not path.is_dir():
            raise RuntimeError(
                f"Diretório de modelo de voz não encontrado: {path}. "
                "Informe um --voice-model existente ou omita a opção para baixar o padrão."
            )
        return path

    destination = default_voice_model_dir()
    marker = destination / _VERIFIED_MARKER
    if destination.is_dir() and marker.is_file() and marker.read_text().strip() == MODEL_SHA256:
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=destination.parent.parent) as tmp_dir_name:
            tmp_dir = Path(tmp_dir_name)
            archive_path = tmp_dir / "vosk-model.zip"
            download_and_verify(MODEL_URL, MODEL_SHA256, archive_path, user_agent="CamGeom/1.1")
            with zipfile.ZipFile(archive_path) as archive:
                archive.extractall(tmp_dir)
            extracted = tmp_dir / MODEL_DIR_NAME
            if not extracted.is_dir():
                raise RuntimeError(
                    "O pacote do modelo de voz não tem a estrutura esperada."
                )
            if destination.exists():
                shutil.rmtree(destination)
            shutil.move(str(extracted), str(destination))
            (destination / _VERIFIED_MARKER).write_text(MODEL_SHA256)
    except (OSError, urllib.error.URLError, zipfile.BadZipFile) as error:
        raise RuntimeError(
            "Não foi possível obter o modelo de voz do Vosk. "
            "Verifique a internet ou desative --voice."
        ) from error
    return destination
