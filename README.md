# Cam Geom

Rastreia os dedos da mão pela webcam em tempo real, permite desenhar figuras geométricas no ar
e mostra os ângulos formados (em graus), como um transferidor virtual.

Veja o planejamento completo, arquitetura e roadmap em [PLANNING.md](PLANNING.md).

## Stack

Python + [OpenCV](https://github.com/opencv/opencv) + [MediaPipe Hands](https://github.com/google-ai-edge/mediapipe).

## Status

Em planejamento — implementação ainda não iniciada.

## Setup (quando o código existir)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m src.camgeom.main
```
