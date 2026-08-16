# Cam Geom

Aplicação desktop em Python que transforma a webcam em uma prancheta geométrica. O Cam Geom
rastreia a mão em tempo real, permite desenhar no ar, montar polígonos e medir ângulos em graus.

## Recursos

- rastreamento de até duas mãos com MediaPipe;
- cursor controlado pela ponta do indicador;
- gesto de pinça para desenhar ou registrar vértices;
- fechamento automático de polígonos e cálculo dos ângulos internos;
- transferidor virtual entre polegar e indicador;
- gesto de palma aberta e tecla `c` para limpar;
- suavização dos landmarks para reduzir tremores;
- captura da tela com a tecla `s`;
- testes da geometria, dos gestos e do estado do desenho.

## Requisitos

- Python 3.10 a 3.14;
- webcam;
- ambiente com interface gráfica.

## Instalação

No PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m camgeom
```

O projeto usa o layout `src`; a instalação editável definida em `requirements.txt` torna o
comando `python -m camgeom` disponível no ambiente virtual.

## Uso

```powershell
python -m camgeom --camera 0 --mode figura
```

Argumentos úteis:

- `--camera`: índice da webcam (padrão: `0`);
- `--mode`: modo inicial: `figura`, `livre` ou `angulo`;
- `--width` e `--height`: resolução solicitada à webcam;
- `--no-mirror`: desativa o espelhamento da imagem;
- `--model`: usa um arquivo `.task` local alternativo;
- `--output-dir`: pasta das capturas de tela.

Controles:

| Ação | Controle |
|---|---|
| Registrar vértice/desenhar | Aproximar polegar e indicador |
| Limpar | Palma aberta ou tecla `c` |
| Trocar modo | Tecla `m` |
| Salvar captura | Tecla `s` |
| Sair | `Esc` ou `q` |

No modo `figura`, faça uma pinça em cada vértice. Depois de três pontos, aproxime o cursor do
primeiro vértice e faça outra pinça para fechar a forma. No modo `angulo`, estenda polegar e
indicador em forma de L; o valor é atualizado ao vivo.

## Testes

```powershell
python -m pytest
```

Os testes não acessam a webcam.

## Estrutura

```text
src/camgeom/
  camera.py       captura da webcam
  geometry.py     cálculos geométricos puros
  gestures.py     reconhecimento de gestos
  hand_tracker.py integração e suavização do MediaPipe
  shapes.py       estado de traços, vértices e polígonos
  overlay.py      renderização da interface
  main.py         CLI e loop principal
tests/            testes automatizados
```

O planejamento original e o roadmap estão em [PLANNING.md](PLANNING.md).

## Versão

Versão atual: **1.0.0**. Consulte [CHANGELOG.md](CHANGELOG.md).

## Privacidade

Os frames são processados localmente. O aplicativo não envia imagens pela rede. Uma imagem só
é gravada quando o usuário pressiona `s`. Na primeira execução, o modelo oficial Hand Landmarker
é baixado do armazenamento do Google, validado por SHA-256 e guardado no cache local.

## Licença

[MIT](LICENSE).
