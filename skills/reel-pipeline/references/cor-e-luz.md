# Cor e luz

## HDR é o assassino silencioso

Filmagem de iPhone recente vem em **HLG**: `color_space=bt2020nc`,
`color_transfer=arib-std-b67`, `pix_fmt=yuv420p10le`. Se o pipeline converte para 8 bits
sem mapear a curva — e mantém a etiqueta de HLG na saída — o player aplica uma conversão
de HDR sobre dados já errados. O resultado é imagem lavada, pretos levantados e banding
que se desloca a cada quadro.

O cliente descreve isso como "sem cor" e, às vezes, como "piscando".

### Por que o ffmpeg comum não resolve

Um Homebrew ffmpeg típico não traz `zscale` (libzimg) nem `libplacebo`, que são os dois
caminhos para mapear HLG. O filtro `colorspace` existe, mas **não aceita `arib-std-b67`
como transferência de entrada** — só curvas SDR. Confira antes de planejar:

```bash
ffmpeg -hide_banner -filters | grep -E "zscale|libplacebo"
ffmpeg -hide_banner -buildconf | grep -oE "enable-(libzimg|libplacebo)"
```

### A saída: avconvert

`/usr/bin/avconvert` vem no macOS e gerencia cor corretamente. Converte HLG BT.2020 em
BT.709 SDR em um comando, e ainda aplica a rotação dos metadados na imagem:

```bash
avconvert --preset Preset3840x2160 --source in.MOV --output out.mov
```

Presets: `Preset1920x1080` para fonte já vertical; `Preset3840x2160` para fonte deitada,
porque o recorte 9:16 usa só ~31% da largura e partir de 1080p deixaria a cena com menos
pixels que o canvas.

Confirme com `measure.py color`: a saída precisa dizer `bt709 / bt709`.

## Normalização de brilho entre cenas

Brilho desigual entre cortes **lê como piscada**. No job real a média por cena ia de 91,6
a 178,2 — quase o dobro — com corte a cada três segundos.

O tratamento, por cena: medir a mediana de luma do trecho de origem e aplicar o gama que a
leva a um alvo comum.

```
g = log(mediana/255) / log(alvo/255)
```

Parâmetros que funcionaram para Reels:

- **alvo 142** — Reels pedem imagem clara; abaixo de ~130 o material parece subexposto.
- **gama entre 0,86 e 1,52** — acima disso o ruído das cenas escuras aparece.
- **saturação +0,30 × (g−1), teto de +0,14** — clarear por gama lava a cor.

Resultado: média 132,7 → 147,6 e amplitude 86,6 → 45,8.

Duas correções que só apareceram testando:

- A medição precisa de caminho separado para **imagem estática**: com `-ss/-t` num JPEG o
  ffmpeg não devolve quadro, a mediana sai 0 e a foto passa sem correção — justamente as
  mais claras do job.
- **Não force assunto legitimamente claro até o alvo.** Escurecer uma banheira branca faria
  o "depois" parecer encardido. O limite de gama em 0,86 protege isso naturalmente.

## Legibilidade: quando o branco some

Branco só se lê sobre fundo com luma **abaixo de ~150**. Meça a faixa exata onde o
elemento vai ficar, ao longo de todas as cenas, antes de decidir a cor:

```bash
measure.py band <cena> 1700 200
```

No job: 6 das 15 cenas passavam de 150 no rodapé. E mapeando o quadro por faixas, o rodapé
já era o lugar **mais escuro** (125 contra 172 no topo) — mover não ajudaria. Quando
"branco", "sem fundo" e "sempre visível" não cabem juntos, mostre a medição e deixe a
escolha com o cliente.
