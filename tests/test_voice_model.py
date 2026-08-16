from pathlib import Path

import pytest

from camgeom.voice_model import ensure_voice_model


def test_missing_custom_voice_model_dir_raises_instead_of_downloading(tmp_path: Path) -> None:
    missing = tmp_path / "nao-existe"
    with pytest.raises(RuntimeError, match="não encontrado"):
        ensure_voice_model(missing)


def test_custom_voice_model_dir_is_used_as_is(tmp_path: Path) -> None:
    existing = tmp_path / "meu-modelo"
    existing.mkdir()
    assert ensure_voice_model(existing) == existing
