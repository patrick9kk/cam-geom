# Cam Geom — Planejamento

Aplicação desktop em Python que usa a webcam para rastrear os dedos da mão em tempo real,
permite desenhar figuras geométricas no ar e exibe o valor dos ângulos (em graus) formados
entre os dedos/vértices.

## Referências usadas como base

Não existe um projeto pronto que faça exatamente "desenhar figura + medir ângulo", mas a
combinação das duas técnicas abaixo (ambas amplamente documentadas) resolve o problema:

- **MediaPipe Hands** (Google) — solução padrão de mercado para detectar 21 landmarks 3D da
  mão a partir de um único frame de webcam. Base de praticamente todo projeto de hand tracking
  em Python. https://github.com/google-ai-edge/mediapipe
- **AI Virtual Painter** (padrão "AirCanvas") — projetos que usam a ponta do dedo indicador
  como "caneta" e um gesto (pinça ou dois dedos levantados) para alternar entre desenhar/mover.
  Exemplos de referência:
  - https://github.com/gokulnpc/AI-Virtual-Painter
  - https://github.com/IbrahimBagwan1/hand-tracking-virtual-painter
  - https://github.com/MohamedAlaouiMhamdi/AI_virtual_Painter
- **Hand Distance/Angle Measurement** — projetos que usam os landmarks para calcular distância
  euclidiana entre pontos da mão; a mesma lógica vetorial é reaproveitada aqui para calcular
  ângulos (lei dos cossenos / `atan2`).
  - https://github.com/MohamedAlaouiMhamdi/Hand-Distance-Measurement

## Stack

- Python 3.10+
- `opencv-python` — captura de webcam e desenho do overlay
- `mediapipe` — detecção dos 21 landmarks da mão (até 2 mãos simultâneas)
- `numpy` — álgebra vetorial (cálculo de ângulos e distâncias)
- `pytest` — testes unitários da lógica de geometria (pura, sem depender de câmera)

## Arquitetura (módulos)

```
src/camgeom/
  camera.py       # abre e lê frames da webcam (cv2.VideoCapture)
  hand_tracker.py # wrapper do MediaPipe Hands: recebe frame -> devolve landmarks normalizados
  geometry.py      # funções puras: distância entre pontos, ângulo entre 3 pontos (graus)
  gestures.py       # interpreta landmarks -> gestos (pinça = caneta, palma aberta = limpar, etc.)
  shapes.py         # estado do desenho: pontos/vértices colocados, linhas, polígono fechado
  overlay.py        # renderização: esqueleto da mão, canvas de desenho, rótulos de ângulo, FPS
  main.py           # loop principal: câmera -> tracker -> gestos -> shapes -> overlay -> tela
tests/
  test_geometry.py  # testes da função de cálculo de ângulo/distância (casos conhecidos: 90°, 180°, etc.)
requirements.txt
README.md
.gitignore
```

## Como funciona (fluxo do MVP)

1. Captura o frame da webcam e passa pelo MediaPipe Hands → recebe 21 pontos (x, y, z) por mão
   detectada (até 2 mãos).
2. A ponta do dedo indicador (landmark 8) funciona como "cursor" na tela.
3. Gesto de pinça (polegar tip + indicador tip próximos) = "caneta abaixada": marca um vértice
   ou começa a desenhar um traço livre.
4. Modo ângulo: com uma mão só, formando um "L" (polegar + indicador esticados), o vértice é a
   base da mão (landmark 0) e os dois "raios" são os vetores até a ponta do polegar (4) e do
   indicador (8). O ângulo entre os vetores é calculado a cada frame e exibido em graus ao lado
   da mão — funciona como um transferidor virtual.
5. Modo figura: cada pinça registra um vértice; linhas conectam os vértices na ordem em que
   foram colocados; ao aproximar o novo ponto do primeiro vértice, o polígono fecha
   automaticamente e o ângulo interno de cada vértice é calculado e mostrado.
6. Gesto de mão aberta (5 dedos esticados) limpa o canvas.
7. Overlay mostra: esqueleto da mão (linhas do MediaPipe), pontos/linhas desenhados, ângulos em
   graus nos vértices, FPS.

## Cálculo do ângulo

Dado vértice B e dois pontos A e C (as pontas dos "raios"):

```
BA = A - B
BC = C - B
ângulo = degrees(acos(dot(BA, BC) / (|BA| * |BC|)))
```

Implementado como função pura em `geometry.py`, testável sem precisar da câmera (casos de
teste: vetores perpendiculares → 90°, opostos → 180°, iguais → 0°).

## Roadmap (marcos incrementais)

1. **M1 — Scaffold**: estrutura de pastas, `requirements.txt`, captura de webcam + overlay do
   esqueleto da mão na tela (valida a pipeline de câmera + MediaPipe).
2. **M2 — Cursor e desenho livre**: ponta do indicador como cursor; pinça liga/desliga o
   desenho no canvas (clone do "AirCanvas").
3. **M3 — Colocação de vértices**: pinça registra pontos; linhas conectam vértices na ordem.
4. **M4 — Módulo de geometria + testes**: funções de ângulo/distância com `pytest` cobrindo
   casos conhecidos.
5. **M5 — Transferidor virtual**: modo de uma mão só (polegar/indicador) exibindo o ângulo ao
   vivo em graus.
6. **M6 — Fechamento de polígono**: detecta quando o novo ponto está perto do primeiro vértice,
   fecha a figura e rotula o ângulo interno de cada vértice.
7. **M7 — UI/UX**: atalhos de teclado (`c` limpar, `s` salvar imagem, `m` trocar modo),
   instruções na tela, suavização (média móvel) para reduzir tremor dos landmarks.
8. **M8 — Empacotamento**: README com GIF de demonstração, `requirements.txt` fechado, testes
   passando, opcionalmente CI no GitHub Actions rodando `pytest`.

## Riscos / pontos de atenção

- **Tremor da mão**: landmarks brutos do MediaPipe tremem entre frames; aplicar suavização
  (média móvel simples) antes de calcular ângulos, senão o número fica instável.
- **FPS**: MediaPipe Hands roda bem em CPU (20-30 fps) na maioria dos notebooks; sem GPU não
  deve ser gargalo para este uso.
- **Índice da câmera**: `cv2.VideoCapture(0)` pode não ser a webcam certa em máquinas com
  múltiplas câmeras — deixar o índice configurável.
- **Detecção de gesto de pinça**: usar um limiar de distância normalizado (não em pixels, para
  não depender da distância da mão até a câmera).

## Próximo passo

Este planejamento e a estrutura inicial do repositório já foram criados. A implementação de
cada módulo (M1 em diante) fica para quando você pedir para começar a codar.
