from pathlib import Path

import pytest

from camgeom.model import ensure_hand_model


def test_missing_custom_model_path_raises_instead_of_downloading(tmp_path: Path) -> None:
    missing = tmp_path / "nao-existe.task"
    with pytest.raises(RuntimeError, match="não encontrado"):
        ensure_hand_model(missing)


def test_invalid_custom_model_path_raises(tmp_path: Path) -> None:
    invalid = tmp_path / "modelo.task"
    invalid.write_bytes(b"conteudo qualquer")
    with pytest.raises(RuntimeError, match="inválido"):
        ensure_hand_model(invalid)
