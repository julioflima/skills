---
name: capcut-apresentacao
description: Edição de vídeo 16:9 de uma gravação de chamada (Google Meet/Zoom) em que alguém apresenta slides, montada e exportada no CapCut — slides limpos em tela, apresentador recortado em círculo no canto, cortes de trechos, remoção de silêncios com vídeo/áudio/legenda sincronizados, cartões com bullets nos trechos sem slide, abertura e encerramento. Use quando pedirem para editar a gravação de uma apresentação/reunião/call, "transformar o Meet em vídeo", "deixar o apresentador no canto", "remover silêncios sincronizando legenda", ou mandarem uma gravação de tela + PDF de slides. Para vídeo vertical (Reels/TikTok) use reel-pipeline; para os comandos do CapCut, capcut-kit.
---

# Edição: gravação de chamada → vídeo de apresentação no CapCut

Fluxo validado em out/2026 (CapCut 9.4, macOS). Ferramentas genéricas em `scripts/` (cada uma tem o uso no cabeçalho): analyze, intervals,
validate, speakers, overlay, compose, cards, remap_silences.
Insumos que não são edição (narração, trilhas, artes) chegam prontos; aqui só se montam.

## 0. Postura (o que mais custou tempo)

- **Mostre um primeiro corte cedo** e itere; não passe muito tempo analisando sem entregar.
- **Edite o rascunho que a pessoa tem aberto no CapCut**, nunca um duplicado. Backup do
  `draft_info.json` antes de cada edição; edições *aditivas* sobre o estado atual, para não
  apagar o que ela ajustou à mão (legendas principalmente).
- **Exportar é no CapCut.** ffmpeg só prepara mídia e confere o resultado.
- **Disco:** gravações de tela 4K passam de 10 GB; cheque `df -h ~` antes de gerar intermediários.
- Pergunte só o que bloqueia; nos demais casos escolha um default e avise.

## 1. Material

1. Slides do PDF → `pdftoppm -png -scale-to-x 1920 -scale-to-y 1080`.
2. Gravação: pegue o caminho no rascunho (`draft_info.json` → `materials.videos[].path`).
   O macOS usa espaço estreito (` `) antes de "PM" no nome — use glob.
3. Legendas da pessoa: `tracks[type=text]` + `materials.texts` (`content` = JSON com `text`);
   só existem no arquivo depois que o CapCut salva. Para pontos de corte exatos, transcreva com
   `mlx_whisper --word-timestamps True` (`mlx-community/whisper-large-v3-turbo`).

## 2. Mapear a gravação (scripts/analyze.py → intervals.py → validate.py; speakers.py)

- Miniaturas a cada 2 s em 1/4 da resolução — base de toda a análise.
- **Rosto do apresentador:** Haar (opencv-python-headless **<5**; o 5.x não tem
  CascadeClassifier) + histograma HSV do entorno do rosto contra uma referência dele.
  Compartilhamento de tela → tile fixo, recorte fixo. Grade → limite o quadrado à coluna/linha
  do tile (gaps na cor de fundo do Meet, ~RGB 18,19,18).
- **Qual slide está na tela:** ORB contra as páginas do PDF, ≥80 matches; segure o anterior em falhas curtas.
- **Revise visualmente** (contact sheets) e marque como inválidos os trechos em que alguém
  compartilha tela pessoal (WhatsApp, e-mail, navegador) — isso nunca pode aparecer.
- **Quem fala:** pitch mediano por legenda (autocorrelação); voz masculina < ~150 Hz.

## 3. Montagem

- **Slide suspenso:** card 1440x810, cantos arredondados, borda e sombra, no alto; faixa inferior
  livre para as legendas (scripts/compose.py). No slide final, tela cheia é mais imersivo.
- **Apresentador em círculo** com borda, pequeno no canto inferior direito (~210 px em 1080p),
  como UM clipe contínuo pré-renderizado (scripts/overlay.py): ao vivo onde o recorte é válido;
  onde falha, **um único quadro bom congelado** (não "o último quadro", que pega caretas/telas
  erradas); foto da outra pessoa enquanto ela fala. Junte os pedaços com o filtro `concat`
  (re-encode) — o concat demuxer com `-c copy` gerou arquivo que parava no meio.
- **Trechos sem slide** (conversa antes de começar, áudios avulsos): cartões com imagem genérica,
  título e bullets que aparecem um a um conforme o assunto (scripts/cards.py);
  não repita os slides da apresentação ali.
- **Cortes de conteúdo:** ache cada frase pedida nos word timestamps e defina `keep` ranges.
- **Silêncios:** `silencedetect -35dB d=0.6`, mantenha 0,2 s de cada lado, e aplique o MESMO mapa
  de corte em todas as trilhas — vídeo, overlay, voz e legendas (scripts/remap_silences.py).
- **Mixagem:** trilha baixa sob qualquer voz (~0,07–0,12) e sobe só depois dela; a música da
  abertura termina antes da primeira fala da gravação.
- **Áudios de terceiros (notas de voz etc.) entram inteiros.** Se precisar aparar, corte na
  fronteira de silêncio MEDIDA no áudio (`silencedetect`), nunca pelo fim da última palavra da
  transcrição — o word timestamp vem adiantado e corta a fala (aconteceu; a reel-pipeline já avisa).

## 4. Escrever no CapCut (via ~/projects/capcut-kit)

Leia a skill capcut-kit. Além das regras dela:

- `edit_draft` precisa fechar o CapCut; sem permissão de Automação o quit falha
  ("User canceled -128"). Rode pelo **Terminal do usuário** (`run_in_terminal`), ou confirme que o
  autosave já está no arquivo e use `pkill -x CapCut`.
- Mídia sob `~/Movies` (`local_media` faz hardlink). Trocar uma imagem/áudio já usado =
  sobrescrever no mesmo inode (`cp` por cima) e recarregar o rascunho.
- **Áudio novo (voz, música, sfx) = `capcut-bridge.py add-audio`** (ou `audio_segment()` /
  `audio_material()` do kit em scripts). Nunca copie um segmento de outro rascunho como modelo:
  ele traz `common_keyframes` — foi assim que uma curva de volume alheia (18%, mudo aos 54 s)
  "cortou" todos os áudios desta edição.
- Precaução (não confirmada como causa): ao tirar da timeline o vídeo da gravação, a trilha
  `video_original_sound` depende dele; extraia o áudio para arquivo próprio (`-vn -c:a copy` →
  .m4a) e aponte os segmentos para ele.
- Legendas novas: clone uma legenda da própria pessoa (herda fonte/posição/escala); ≤ ~30
  caracteres por legenda, senão o CapCut quebra palavra ao meio.
- Nada de segmentos sobrepostos na mesma trilha. Fotos: `type: photo`, duração 10800 s no material.

## 5. Exportar e entregar

- O controle da interface (AX) só funciona a partir do Terminal do usuário:
  `open` / `state` / `click MainWindowTitleBarExportBtn` / `shot`. Para `clickxy`, pegue o
  retângulo da janela com `dump CapCut` e converta os pixels do `shot` (retina 2x).
- **Desmarque "Sync exported videos to space"** (sobe o vídeo para a nuvem do CapCut).
- O arquivo cai em `~/Movies/CapCut/<nome>/<nome>.mov` depois que a pasta temporária oculta some.
- **Confira o ARQUIVO EXPORTADO antes de entregar, não a timeline** (a timeline estava certa
  enquanto o render saía mudo): quadros-chave + `silencedetect` (nenhum silêncio longo onde há
  fala) + volume da abertura, dos áudios e do fim.
- ~/Downloads pode bloquear o sandbox ("Operation not permitted"): copie pelo Terminal do usuário.
