---
name: reel-pipeline
description: Produz vídeo vertical 9:16 para Instagram e TikTok a partir de material bruto de cliente — locução, filmagem de celular, fotos antes/depois — usando CapCut (via capcut-kit), ffmpeg e Remotion. Cobre corte de locução, conversão de HDR, normalização de brilho, enquadramento, sobreposições gráficas, capa, legenda e configuração de exportação. Use sempre que aparecer edição de vídeo, Reels, TikTok, corte de locução, antes/depois, cor lavada, vídeo escuro, piscando, tarja preta, achatamento de imagem, logo em vídeo, capa de Reels, ou exportação que não sobe para o Instagram — mesmo que o pedido seja só "edita esse vídeo" ou mencione só o CapCut.
---

# Reel pipeline

Produção de vídeo vertical para cliente, do material bruto ao arquivo publicável.
Escrita a partir de um job real (Acme Cleaning, cidade do cliente) onde cada etapa quebrou
pelo menos uma vez. As decisões estão em `references/decisoes.md` — leia quando quiser
entender *por que* uma regra existe antes de contorná-la.

## O princípio que governa tudo: medir, não achar

Neste job, três diagnósticos "óbvios" estavam errados e só a medição corrigiu:

- A cor lavada parecia problema de codificação. Era HDR HLG mal convertido —
  `measure.py color` mostrou `arib-std-b67 / bt2020` em todos os arquivos.
- A piscada parecia problema do render. `measure.py flicker` mostrou o arquivo estável;
  o que pulsava era o **brilho entre cenas**, variando de 91 a 178.
- O rastreamento da pessoa por centroide de movimento parecia elegante. Nas filmagens
  na mão ele mede a trepidação da câmera, não o sujeito — só recortar e olhar resolveu.

Antes de mudar qualquer coisa, meça. Depois de mudar, meça de novo e mostre o número.
`scripts/measure.py` existe para isso e roda com `uv run --with numpy python3`.

```bash
measure.py color   <arquivos>   # HDR, rotacao, fps — rode isso ANTES de tudo
measure.py light   <arquivos>   # luma e saturacao; amplitude >40 = pulso nos cortes
measure.py band    <arq> y alt  # luma de uma faixa: branco so se le abaixo de ~150
measure.py silence <audio>      # fronteiras de fala para cortar a locucao
measure.py black   <arq>        # onde o clipe vira inutil (celular no bolso)
measure.py flicker <arq>        # pulso quadro a quadro dentro do arquivo
measure.py export  <arq>        # specs do export, com aviso de upscale e codec
```

## A ordem das etapas

Cada etapa depende da anterior. Pular a 1 contamina todas as outras.

### 1. Auditar as fontes

```bash
measure.py color ~/media/<job>/**/*.MOV
measure.py black <clipes longos>
```

Filmagem de iPhone recente é **HDR HLG**: `bt2020nc`, curva `arib-std-b67`, 10 bits.
Converter isso para 8 bits sem mapear a curva produz imagem lavada e banding que se
desloca a cada quadro — o cliente descreve como "sem cor" e às vezes como "piscando".

Verifique também quanto de cada clipe presta. Um arquivo de 120 s tinha 27 s úteis; o
resto era preto de celular no bolso.

### 2. Converter HDR para SDR

```bash
python3 scripts/sdr.py            # usa avconvert do macOS
measure.py color ~/media/sdr/*    # confirme bt709/bt709
```

O ffmpeg típico de Homebrew **não resolve isto**: sem `zscale` (libzimg) e sem
`libplacebo` ele não mapeia HLG, e o filtro `colorspace` nem aceita `arib-std-b67` na
entrada. O `avconvert`, que já vem no macOS, gerencia cor de verdade e resolve em um
comando. Meça a saturação antes e depois — no job real ela subiu 47%.

Para fonte deitada use um preset maior (`Preset3840x2160`): o recorte 9:16 aproveita só
~31% da largura, então partir de 1080p deixaria a cena com menos pixels que o canvas.

### 3. Pré-renderizar cada cena no tamanho do canvas

```bash
python3 scripts/prep.py           # edite a tabela SCENES no topo
```

**Não lute com a escala do editor.** Duas tentativas de preencher o quadro pelo
`clip.scale` do CapCut falharam: a primeira deixou tarja preta, a segunda achatou a
imagem. Em vez de insistir, renderize cada cena em 1080×1920 reais, com recorte e
panorâmica embutidos — escala pela **altura**, recorte na **largura**, proporção intacta.
No editor tudo entra em escala 1.0 e não há como deformar nem sobrar fundo.

O `prep.py` faz, por cena: dimensão de exibição (respeitando rotação) → escala → recorte
com panorâmica animada → **normalização de brilho** → H.264 CRF 18 marcado como bt709.

Regras que não podem ser quebradas:

- **Nunca esticar.** Só girar, posicionar e mover. Achatar é o defeito que o cliente
  identifica na hora e destrói a credibilidade da entrega.
- **Nunca deixar aparecer o fundo.** Tarja quebra a imersão. Preenchendo pela altura
  isso é impossível por construção.
- **Confirme a rotação olhando.** Um clipe do job tinha metadado `-90` errado e aparecia
  deitado; a correção foi um remux com `-display_rotation 0`, sem recodificar.

### 4. Normalizar o brilho entre cenas

O `prep.py` já faz isso, mas entenda o porquê: no job real o brilho variava de 91,6 a
178,2 entre cenas. Cortar a cada três segundos entre uma banheira branca e uma cozinha
escura **lê como piscada** e derruba retenção.

Cada cena recebe um gama que leva sua mediana a um alvo (142 funcionou bem para Reels),
limitado entre 0,86 e 1,52 para não subir ruído nas mais escuras, com a saturação
compensando — clarear por gama tende a lavar a cor. Resultado no job: média 132,7 → 147,6
e amplitude 86,6 → 45,8.

Deixe assuntos legitimamente claros acima da média. Escurecer uma banheira branca até o
alvo faria o "depois" parecer encardido, que é o oposto do que a cena vende.

### 5. Cortar a locução por frase

```bash
measure.py silence <voz.mp3> -45 0.15
python3 scripts/retime_audio.py         # --apply para gravar
```

Corte nas **fronteiras de silêncio**, não pelas legendas automáticas — elas erram até
300 ms. Para dar velocidade, sobreponha: 80 ms de respiro antes da fala, 300 ms de cauda
depois, e o bloco seguinte entrando 250 ms antes do anterior acabar. Isso deixa **130 ms
de intervalo entre falas**, contra os 250 ms a 1,1 s do original.

Dois trechos não podem se sobrepor na mesma faixa: alterne entre duas trilhas de áudio.
E desloque cada legenda pelo delta do bloco a que pertence, senão tudo dessincroniza.

Confira a duração real do áudio contra o que o editor leu. No job, o CapCut leu 57,73 s
num MP3 de 60,21 s e cortava os últimos 2,3 s da chamada final.

### 6. Montar no CapCut

```bash
python3 scripts/build_video.py --apply
python3 scripts/brand.py --apply
python3 scripts/proof.py               # preview renderizado a partir do draft
```

O CapCut não tem API. O `capcut-kit` edita o JSON do draft direto no disco. As armadilhas
estão em `references/capcut.md` — leia antes da primeira gravação, elas falham em
silêncio.

**A ordem das cenas segue a narração.** Abra mostrando gente trabalhando, não objeto
parado: engajamento cai quando o primeiro quadro não tem pessoa nem sujeira visível.

**Acelere o trabalho.** Cena com pessoa em velocidade normal parece preguiçosa. No job,
subir de 1,0× para 1,6–2,2× resolveu; detalhes vão a 2,5×. Isso exige planejar as janelas
de origem para sobrar material — nenhum clipe deve aparecer duas vezes.

### 7. Camada gráfica em Remotion

```bash
cp -r assets/remotion-template <job>/remotion && cd <job>/remotion && npm install
npx remotion render Overlays out/overlays.mov --codec=prores --prores-profile=4444
```

Rótulos, círculos de destaque, cartões de número e animações saem de um projeto React que
renderiza **uma camada com alfa**, importada como sobreposição. Ver `references/remotion.md`.

**Deixe o logo fora dessa camada.** No job ele saiu para um PNG em trilha própria: evita
uma geração de codificação e, principalmente, permite trocar a marca em vídeos futuros
sem re-renderizar nada.

### 8. Entregar

```bash
measure.py export <arquivo exportado>
python3 scripts/cover.py
```

Configure a exportação em **1080×1920, 30 fps, MP4, H.264**. O CapCut exportou este job
em 4320×7680, 60 fps, HEVC Main 10, 129 Mbps — 873 MB para 54 segundos, a partir de
material 1080p. É upscale puro e o Instagram recusa. Ver `references/entrega.md` para a
capa, a legenda e a receita de transcodificação de emergência.

## Legibilidade de texto e marca sobre imagem

Isto é medição, não gosto. **Branco só se lê sobre fundo com luma abaixo de ~150.**

```bash
measure.py band <cena> 1700 200      # a faixa onde o logo vai ficar
```

No job, 6 das 15 cenas tinham rodapé acima de 150 e o logo branco sumia nelas. Mapeando o
quadro inteiro, o rodapé já era a faixa **mais escura** (média 125 contra 172 no topo) —
não existia posição melhor. Quando as três exigências (branco, sem fundo, sempre visível)
não cabem juntas, apresente a medição e deixe a escolha com o cliente em vez de inventar
uma solução que ele vai rejeitar. As saídas reais são: tirar a linha secundária do lockup,
pôr uma base sólida atrás, mostrar a marca só onde ela se lê, ou aceitar a perda.

## Prova de trabalho

Renderize o preview **na resolução final**. Enviei previews em 540×960 durante todo o job
e o cliente concluiu que o logo estava mal renderizado — estava, no preview, por ser
metade da resolução. O `proof.py` lê o próprio `draft_info.json`, então reflete o corte
real; mantenha o canvas em 1080×1920 nele.

Antes de afirmar que algo ficou bom, recorte a região em 1:1 e olhe. Antes de afirmar que
algo melhorou, mostre os dois números.

## Trabalhar dentro da marca do cliente

Procure o guia de marca antes de escolher qualquer cor ou fonte — no job ele existia e
tinha paleta, tipografia, regras de aplicação sobre foto e até um guia de áudio para
Reels com a fórmula de legenda e a base de hashtags. Ver `references/marca.md`.

Duas disciplinas que valem para qualquer cliente:

- **Não publique promessa não confirmada.** O job tinha "7 anos" e "24/7" pendentes de
  validação; ficaram fora da legenda, com a linha pronta para entrar depois.
- **Sinalize contradições entre peças.** O vídeo prometia orçamento em 48 h e o
  posicionamento prometia em 1 h. Promessa quebrada nesse mercado vira review de uma
  estrela.

## Arquivos

| Onde | O quê |
|---|---|
| `scripts/measure.py` | Toda a medição. Comece por aqui em qualquer diagnóstico. |
| `scripts/sdr.py` | HDR HLG → SDR BT.709 via `avconvert`. |
| `scripts/prep.py` | Recorte, panorâmica e normalização de brilho para 1080×1920. |
| `scripts/retime_audio.py` | Corte da locução por frase com sobreposição. |
| `scripts/build_video.py` | Monta a trilha no draft do CapCut. |
| `scripts/brand.py` | Legendas, camada gráfica, logo e música. |
| `scripts/proof.py` | Preview renderizado a partir do draft. |
| `scripts/cover.py`, `logos.py` | Capa e composição de lockups. |
| `assets/remotion-template/` | Projeto Remotion pronto para copiar. |
| `references/capcut.md` | Armadilhas do draft do CapCut. **Leia antes de gravar.** |
| `references/cor-e-luz.md` | HDR, mapeamento de tom, normalização de brilho. |
| `references/enquadramento.md` | Proporção, recorte, achar o sujeito. |
| `references/remotion.md` | A camada gráfica. |
| `references/entrega.md` | Exportação, capa, legenda, Instagram. |
| `references/marca.md` | Como usar o guia do cliente. |
| `references/decisoes.md` | O registro do job real: o que quebrou e por quê. |
