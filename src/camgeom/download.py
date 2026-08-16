"""Download com verificação de integridade por SHA-256.

Reaproveitado por model.py (modelo do MediaPipe) e voice_model.py (modelo do Vosk).
"""

from __future__ import annotations

import hashlib
import shutil
import urllib.request
from pathlib import Path


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_and_verify(
    url: str, expected_sha256: str, destination: Path, *, user_agent: str, timeout: int = 120
) -> None:
    """Baixa `url` para `destination`, validando o SHA-256 antes de mover o arquivo final.

    Deixa exceções de rede (OSError/URLError) propagarem sem tratamento — cada chamador
    decide sua própria mensagem de erro. Um SHA-256 divergente sempre levanta RuntimeError.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".download")
    try:
        request = urllib.request.Request(url, headers={"User-Agent": user_agent})
        with urllib.request.urlopen(request, timeout=timeout) as response, partial.open("wb") as output:
            shutil.copyfileobj(response, output)
        if sha256_of(partial) != expected_sha256:
            raise RuntimeError("O arquivo baixado não passou na verificação SHA-256.")
        partial.replace(destination)
    finally:
        partial.unlink(missing_ok=True)
