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
- pytest para testes sem acesso à câmera.

## Arquitetura

```text
src/camgeom/
  camera.py       câmera e tratamento de falhas
  hand_tracker.py MediaPipe e média móvel dos landmarks
  geometry.py     distância, ângulo e geometria de polígonos
  gestures.py     pinça, palma aberta e gesto em L
  shapes.py       estado de vértices, polígonos e traços
  overlay.py      esqueleto, desenhos, ângulos e HUD
  main.py         argumentos e loop da aplicação
```

## Fluxo do produto

1. A webcam fornece um frame, opcionalmente espelhado.
2. O MediaPipe Tasks encontra até duas mãos e retorna os landmarks normalizados.
3. Uma média móvel reduz o tremor antes da interpretação dos gestos.
4. A ponta do indicador controla o cursor.
5. No modo `figura`, cada início de pinça registra um vértice. Uma pinça próxima ao primeiro
   ponto fecha a forma e calcula todos os ângulos internos.
6. No modo `livre`, a pinça mantém a caneta abaixada e forma traços independentes.
7. No modo `angulo`, o punho é o vértice e as pontas do polegar e do indicador formam os raios.
8. Uma palma aberta ou a tecla `c` limpa o desenho.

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

## Riscos tratados

- tremor: média móvel configurada no rastreador;
- diferentes distâncias da câmera: limiar de pinça normalizado pela largura da palma;
- múltiplas webcams: argumento `--camera`;
- privacidade: processamento local e gravação somente sob comando;
- integridade: modelo oficial baixado uma vez e validado por SHA-256;
- ambiente sem webcam: lógica central coberta por testes puros.
