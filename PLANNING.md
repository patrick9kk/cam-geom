# Cam Geom — Planejamento

Aplicação desktop em Python que usa a webcam para rastrear os dedos em tempo real, desenhar
figuras geométricas no ar e exibir os ângulos formados entre dedos ou vértices.

## Referências técnicas

- [MediaPipe Hands](https://github.com/google-ai-edge/mediapipe): detecção dos 21 landmarks da mão;
- padrão AirCanvas/AI Virtual Painter: ponta do indicador como cursor e pinça como caneta;
- geometria vetorial: distância euclidiana, produto escalar e orientação de polígonos.

## Stack

- Python 3.10–3.14;
- OpenCV para captura e interface;
- MediaPipe para rastreamento das mãos;
- NumPy como dependência científica do pipeline;
- pytest para testes sem acesso à câmera;
- Ruff para análise estática e PyInstaller para o executável Windows.

## Arquitetura

```text
src/camgeom/
  camera.py       câmera e tratamento de falhas
  hand_tracker.py MediaPipe e média móvel dos landmarks
  geometry.py     distância, ângulo e geometria de polígonos
  gestures.py     pinça, palma aberta e gesto em L
  fingertip_shape.py polígonos dinâmicos entre dedos e medições
  shapes.py       estado de vértices, polígonos e traços
  overlay.py      esqueleto, desenhos, ângulos e HUD
  voice.py        comandos de voz offline para congelar/retomar
  voice_model.py  download e cache verificado do modelo Vosk
  main.py         argumentos e loop da aplicação
```

## Fluxo do produto

1. A webcam fornece um frame, opcionalmente espelhado.
2. O MediaPipe Tasks encontra até duas mãos e retorna os landmarks normalizados.
3. Uma média móvel reduz o tremor antes da interpretação dos gestos.
4. No modo padrão `dedos`, as pontas dos dedos estendidos de até duas mãos formam um polígono
   dinâmico com área, ângulos internos e abertura entre dedos.
5. Uma pinça congela ou retoma a geometria sem interromper o vídeo e o rastreamento.
6. A ponta do indicador controla o cursor nos modos manuais.
7. No modo `figura`, cada início de pinça registra um vértice. Uma pinça próxima ao primeiro
   ponto fecha a forma e calcula todos os ângulos internos.
8. No modo `livre`, a pinça mantém a caneta abaixada e forma traços independentes.
9. No modo `angulo`, o punho é o vértice e as pontas do polegar e do indicador formam os raios.
10. Um punho fechado limpa o modo `dedos`; uma palma aberta limpa os modos antigos.

## Cálculo

Para o ângulo A-B-C:

```text
BA = A - B
BC = C - B
ângulo = graus(acos(dot(BA, BC) / (|BA| × |BC|)))
```

Nos polígonos, a orientação dos vértices também é considerada. Assim, formas côncavas podem
ter ângulos internos maiores que 180° e polígonos desenhados em qualquer sentido produzem os
mesmos valores.

## Marcos

- [x] M1 — captura da webcam e esqueleto da mão;
- [x] M2 — cursor e desenho livre;
- [x] M3 — colocação de vértices;
- [x] M4 — módulo geométrico testado;
- [x] M5 — transferidor virtual;
- [x] M6 — fechamento de polígonos e ângulos internos;
- [x] M7 — atalhos, instruções e suavização;
- [x] M8 — pacote Python, documentação, testes e CI.
- [x] M9 — polígonos entre dedos, área, congelamento e validação de interseções.

## Riscos tratados

- tremor: média móvel configurada no rastreador;
- diferentes distâncias da câmera: limiar de pinça normalizado pela largura da palma;
- múltiplas webcams: argumento `--camera`;
- privacidade: processamento local e gravação somente sob comando;
- integridade: modelo oficial baixado uma vez e validado por SHA-256;
- ambiente sem webcam: lógica central coberta por testes puros.
- duas mãos: dedos agrupados por mão, busca de ordem simples e rejeição de autointerseções;
- perda breve de landmarks: última figura válida preservada por 0,4 segundo;
- quase colinearidade: área mínima de 25 px² antes de calcular ângulos.
