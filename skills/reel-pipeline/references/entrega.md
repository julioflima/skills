# Entrega

## Exportação

Configure no painel do editor, antes de exportar:

| | |
|---|---|
| Resolução | **1080×1920** |
| Taxa de quadros | **30 fps** |
| Formato | **MP4** |
| Codec | **H.264** |

O CapCut exportou este job em **4320×7680, 60 fps, HEVC Main 10, 129 Mbps** — 873 MB para
54 segundos, a partir de material que é 1080p a 30 fps. É upscale puro: não acrescenta um
pixel de qualidade, estoura o limite do upload, e ainda degrada tipografia fina porque a
imagem é ampliada e reduzida de novo.

Rode `measure.py export` no arquivo antes de entregar; ele avisa sobre upscale, fps
excessivo e codec problemático.

### Transcodificação de emergência

Quando o arquivo já saiu errado e não dá para reexportar:

```bash
ffmpeg -i entrada.mov \
  -vf "scale=1080:1920:flags=lanczos,fps=30,format=yuv420p" \
  -c:v libx264 -profile:v high -level 4.0 -preset slow -crf 20 \
  -maxrate 12M -bufsize 24M \
  -c:a aac -b:a 160k -ar 48000 -ac 2 -movflags +faststart \
  saida-instagram.mp4
```

873 MB viraram 40 MB, mesma duração e mesmo conteúdo.

## Capa

O Instagram deixa escolher capa de duas formas na tela de publicação: um quadro do próprio
vídeo, ou uma imagem da galeria. Dá para trocar depois de publicado.

**Cuidado com o recorte da grade do perfil.** A grade mostra um recorte central. Se a
manchete ficar numa faixa no topo, ela **some** na grade. Ponha os elementos essenciais
dentro da área central, e gere as duas versões para conferir.

O Instagram migrou a grade de 1:1 para 4:5 ao longo de 2025 — confirme qual formato o
perfil do cliente está usando antes de fixar a área segura.

A capa do editor só afeta o arquivo exportado; o Instagram pede a dele de novo no upload.

**Grave a capa junto do vídeo exportado**, na mesma pasta e com o mesmo prefixo de nome.
No CapCut isso é `~/Movies/CapCut/<draft>/`.

## Legenda

Siga a fórmula que a conta do cliente já usa, se houver — no job as oito legendas
publicadas tinham uma fôrma consistente e funcional:

```
[emoji] Afirmação sobre a dor, em caixa alta
Descrição da dor com detalhe doméstico concreto
O que a empresa faz, em contraste com a dor
✨ Linha de serviço
📍 Cobertura
💬 CTA
```

O gancho precisa caber nos **125 caracteres** que aparecem antes do "mais".

Reaproveite a melhor frase que o próprio cliente já publicou — costuma ser mais forte e
mais autêntica do que qualquer coisa nova.

**CTA no comentário fixado** deixa a legenda limpa e permite editar sem republicar, mas
comentário fica abaixo da dobra. Compense com uma ponte na última linha da legenda
("Booking details in the comments 👇"). Sem ela, o CTA desaparece.

Peça uma palavra-chave no DM ("DM us BATHROOM") em vez de um "DM us" solto: dá ao leitor
uma ação exata e permite rastrear de qual peça veio o lead.

## Hashtags

Local ganha de genérica. Se o cliente tem plano editorial, a base sai de lá e você ajusta
por peça — tirando o que não se aplica e entrando com o específico daquele assunto. Dez
bem escolhidas bastam.
