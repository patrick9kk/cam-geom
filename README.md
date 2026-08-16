# Cam Geom

Aplicação desktop em Python que transforma a webcam em uma prancheta geométrica. O Cam Geom
rastreia a mão em tempo real, permite desenhar no ar, montar polígonos e medir ângulos em graus.

## Recursos

- rastreamento de até duas mãos com MediaPipe;
- polígonos automáticos entre as pontas dos dedos estendidos;
- área em pixels quadrados e percentual do quadro;
- ângulos internos e abertura entre dedos consecutivos;
- pinça para congelar ou retomar a medição, ou comando de voz ("congela"/"continua") no lugar
  da pinça, já que ela mexe justamente nos dedos que formam a figura;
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
python -m camgeom --camera 0
```

Argumentos úteis:

- `--camera`: índice da webcam (padrão: `0`);
- `--mode`: modo inicial: `dedos` (padrão), `figura`, `livre` ou `angulo`;
- `--width` e `--height`: resolução solicitada à webcam;
- `--no-mirror`: desativa o espelhamento da imagem;
- `--model`: usa um arquivo `.task` local alternativo;
- `--output-dir`: pasta das capturas de tela;
- `--voice`: ativa o congelar/retomar por voz no modo `dedos` (veja abaixo);
- `--voice-model`: usa um diretório de modelo do Vosk alternativo.

Controles:

| Ação | Controle |
|---|---|
| Formar figura entre dedos | Estender pelo menos três dedos |
| Congelar/retomar medição | Fazer uma pinça |
| Limpar no modo `dedos` | Punho fechado por 0,8 s ou tecla `c` |
| Registrar vértice/desenhar | Aproximar polegar e indicador |
| Limpar nos modos antigos | Palma aberta ou tecla `c` |
| Trocar modo | Tecla `m` |
| Salvar captura | Tecla `s` |
| Sair | `Esc` ou `q` |

No modo `dedos`, estenda pelo menos três dedos de uma ou duas mãos. A figura é atualizada ao vivo
e mostra a área projetada, os ângulos internos e a abertura entre dedos da mesma mão. Uma pinça
congela a geometria e outra pinça retoma a medição; o vídeo e o esqueleto continuam ao vivo.

No modo `figura`, faça uma pinça em cada vértice. Depois de três pontos, aproxime o cursor do
primeiro vértice e faça outra pinça para fechar a forma. No modo `angulo`, estenda polegar e
indicador em forma de L; o valor é atualizado ao vivo.

## Comandos de voz (opcional)

A pinça usada para congelar a figura no modo `dedos` mexe justamente nos dedos que formam a
figura, então o gesto pode distorcer o desenho no instante em que ele é capturado. Com
`--voice`, diga **"congela"** (ou "congelar"/"pausa") para congelar e **"continua"** (ou
"continuar"/"retoma"/"retomar") para voltar ao vivo — sem tocar nos dedos. O punho fechado e a
tecla `c` continuam limpando normalmente.

```powershell
python -m pip install -e ".[voice]"
python -m camgeom --voice
```

No primeiro uso com `--voice`, um modelo de reconhecimento de voz em português (Vosk, ~31 MB)
é baixado, validado por SHA-256 e guardado no mesmo cache local do modelo de mãos — nenhum
áudio é enviado pela rede, o reconhecimento roda totalmente offline. O vocabulário reconhecido
é restrito de propósito a essas poucas palavras (em vez do português inteiro), o que deixa o
reconhecimento mais rápido e evita que conversas por perto disparem o comando por engano.

## Executável standalone (Windows)

Gera um `camgeom.exe` que roda sem precisar de Python instalado (o modelo do MediaPipe
continua sendo baixado no primeiro uso, como no modo de desenvolvimento):

```powershell
python -m pip install -e ".[build,voice]"
python -m PyInstaller packaging\camgeom.spec --noconfirm
```

O extra `voice` garante que o executável também inclua os comandos de voz. Para gerar uma
versão menor, sem esse recurso opcional, instale somente `.[build]`.

O resultado fica em `dist\camgeom\` (modo pasta — inicialização mais rápida e mais fácil de
depurar que um único arquivo). Distribua a pasta inteira; `camgeom.exe` sozinho não funciona
sem as DLLs ao lado. `dist\` e `build\` não são versionados.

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
  fingertip_shape.py estado e medições das figuras entre dedos
  hand_tracker.py integração e suavização do MediaPipe
  shapes.py       estado de traços, vértices e polígonos
  overlay.py      renderização da interface
  download.py     download com verificação de SHA-256 (compartilhado)
  model.py        cache do modelo do MediaPipe Hand Landmarker
  voice_model.py  cache do modelo de voz do Vosk
  voice.py        escuta do microfone e casamento de comandos de voz
  main.py         CLI e loop principal
tests/            testes automatizados
```

O planejamento original e o roadmap estão em [PLANNING.md](PLANNING.md).

## Versão

Versão atual: **1.2.0**. Consulte [CHANGELOG.md](CHANGELOG.md).

## Privacidade

Os frames são processados localmente. O aplicativo não envia imagens pela rede. Uma imagem só
é gravada quando o usuário pressiona `s`. Na primeira execução, o modelo oficial Hand Landmarker
é baixado do armazenamento do Google, validado por SHA-256 e guardado no cache local. Com
`--voice`, o áudio do microfone também é processado inteiramente local (Vosk); nenhum áudio é
enviado pela rede, só o modelo de voz é baixado (uma vez, também validado por SHA-256).

## Licença

[MIT](LICENSE).
