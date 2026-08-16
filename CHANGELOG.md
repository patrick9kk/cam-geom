# Changelog

Todas as mudanças relevantes deste projeto são registradas neste arquivo.

## [1.1.0] - 2026-08-16

### Adicionado

- modo padrão `dedos` para formar polígonos automaticamente com uma ou duas mãos;
- área projetada em pixels quadrados e percentual do quadro;
- ângulos internos da figura e abertura entre dedos consecutivos;
- pinça para congelar ou retomar a medição sem interromper o rastreamento;
- punho fechado por 0,8 segundo para limpar a figura dinâmica;
- tolerância de 0,4 segundo para perdas momentâneas de landmarks;
- rejeição de polígonos autointerseccionados ou praticamente colineares;
- empacotamento standalone para Windows via PyInstaller (`packaging/camgeom.spec`,
  extra opcional `[build]`), sem exigir Python instalado para rodar `camgeom.exe`.

### Corrigido

- detecção de área quase nula agora usa tolerância absoluta explícita;
- figuras manuais quase colineares não geram mais ângulos extremos;
- rótulo de lado da mão (E/D) agora é trocado corretamente quando `--no-mirror` é usado;
- punho fechado tem prioridade determinística sobre a pinça ao decidir a mensagem exibida quando os dois gestos completam no mesmo frame;
- `MIN_POLYGON_AREA_PX2` deixou de ser duplicado entre `shapes.py` e `fingertip_shape.py`.

## [1.0.0] - 2026-08-16

### Adicionado

- rastreamento e suavização de até duas mãos com MediaPipe;
- modos de desenho livre, criação de figuras e transferidor virtual;
- detecção dos gestos de pinça, palma aberta e mão em L;
- fechamento automático de polígonos com ângulos internos;
- interface OpenCV com instruções, FPS e captura de tela;
- CLI para configurar câmera, resolução, modo e diretório de saída;
- suíte de testes automatizados e workflow de integração contínua.
