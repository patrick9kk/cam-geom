# -*- mode: python ; coding: utf-8 -*-
"""Especificação do PyInstaller para o executável standalone do Cam Geom.

Gerar com (a partir da raiz do repositório):

    .venv\\Scripts\\python.exe -m PyInstaller packaging\\camgeom.spec --noconfirm

O resultado fica em dist\\camgeom\\camgeom.exe (modo pasta: inicialização mais
rápida e mais fácil de depurar do que --onefile). O modelo do MediaPipe Hand
Landmarker não é empacotado — continua sendo baixado e verificado por
SHA-256 no primeiro uso, como no modo de desenvolvimento (ver
src/camgeom/model.py).
"""

import os

from PyInstaller.utils.hooks import collect_all

PROJECT_ROOT = os.path.dirname(SPECPATH)
SRC_DIR = os.path.join(PROJECT_ROOT, "src")

datas = []
binaries = []
hiddenimports = []
# Vosk carrega libvosk.dll a partir do próprio diretório do pacote em runtime;
# por isso seus binários precisam preservar esse destino dentro de `_internal`.
for package in ("mediapipe", "cv2", "vosk"):
    package_datas, package_binaries, package_hiddenimports = collect_all(package)
    datas += package_datas
    binaries += package_binaries
    hiddenimports += package_hiddenimports

a = Analysis(
    [os.path.join(SRC_DIR, "camgeom", "__main__.py")],
    pathex=[SRC_DIR],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name="camgeom",
    console=True,
)

COLLECT(
    exe,
    a.binaries,
    a.datas,
    name="camgeom",
)
