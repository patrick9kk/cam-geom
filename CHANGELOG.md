# Changelog

Todas as mudanças relevantes deste projeto são registradas neste arquivo.

## [1.2.0] - 2026-08-16

### Adicionado

- comandos de voz opcionais (`--voice`) para congelar/retomar a medição no modo `dedos` sem
  usar a pinça, que mexe justamente nos dedos que formam a figura;
- modelo de voz do Vosk (português, offline) baixado e validado por SHA-256 sob demanda,
  reaproveitando o mesmo cache local do modelo de mãos;
- reconhecimento com vocabulário restrito às palavras de comando (mais rápido e menos sujeito
  a falso positivo por conversas próximas) e reação ao resultado parcial da fala, sem esperar
  o reconhecedor detectar silêncio no fim da frase.

### Corrigido

- `download.py` centraliza o download com verificação de SHA-256, antes duplicado entre o
  modelo de mãos e (agora) o modelo de voz;
- a suavização usa a identidade `Left`/`Right` da mão e não mistura landmarks quando duas
  mãos próximas trocam de posição na lista retornada pelo MediaPipe;
- a receita do executável standalone inclui as dependências de voz, mantendo `--voice`
  funcional também na distribuição sem Python, inclusive as DLLs nativas do Vosk;
- a CI valida lint e geração dos pacotes, além da suíte pytest em Python 3.10–3.14.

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
