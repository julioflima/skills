# Armadilhas do draft do CapCut

O CapCut não tem API. O `capcut-kit` (`~/projects/capcut-kit`) edita o JSON do draft no
disco. Tudo aqui falha em silêncio — o script diz "ok", o arquivo é gravado, e o resultado
não aparece.

## O app precisa estar fechado, e nesta máquina ele se recusa

O bridge tenta encerrar o CapCut por AppleScript antes de gravar. **Nesta máquina isso
retorna `User canceled (-128)` toda vez** — o app mostra diálogo ao sair e a chamada é
recusada. O JSON é gravado, mas o CapCut segue rodando com o estado antigo em memória e
mostra a versão velha; pior, ele pode sobrescrever tudo ao ser fechado.

Consequência prática, em toda rodada:

1. Grave.
2. Copie o `draft_info.json` bom para um backup imediatamente.
3. Diga ao cliente para fechar e reabrir o CapCut antes de olhar.
4. Tenha o comando de restauração à mão.

Sintoma clássico: o cliente relata um defeito que você já corrigiu. Antes de investigar,
confirme que ele reabriu o app.

## Dois segmentos com o mesmo material são fundidos

Duas aparições separadas do mesmo PNG viraram uma faixa contínua de 0,6 s a 53,9 s. Para
janelas separadas, use **cópias do arquivo com nomes distintos** (`logo-a.png`,
`logo-b.png`). Custa nada e é o único jeito confiável.

## A escala não é confiável para preencher canvas de outra proporção

Duas tentativas, dois defeitos: tarja preta e depois imagem achatada. Não vale a pena
descobrir a semântica exata. Pré-renderize no tamanho do canvas e use escala 1.0.

Se ainda assim precisar mexer: `transform.x/y` estão em unidades de **meio canvas** —
`y = -1` é a base, `x = 1` é a borda direita. Deduzido de dois lockups existentes nos
drafts do próprio cliente, não da documentação.

## Keyframes usam o tempo da FONTE

`time_offset` é `source_timerange.start + (t - target_start)`, em microssegundos. Passar o
tempo relativo ao segmento faz o CapCut colapsar a animação inteira num valor estático,
**sem erro**. É o engano mais fácil de cometer e o mais difícil de notar.

## Detalhes de estrutura

- O arquivo é `draft_info.json` (não `draft_content.json`, como algumas versões usam).
- Legendas automáticas são `text_template_subtitle`. O texto e o tempo por palavra estão
  em `origin_word_info` do material do template, não no material de texto.
- `segment_extras()` acrescenta um item a **cada** lista de materiais. Para configurar o
  que acabou de ser criado use índice `[-1]`; qualquer outro pega o material errado e a
  falha é silenciosa.
- Um `canvases` com `color` definido serve de rede de segurança: se sobrar borda, ela sai
  na cor da marca em vez de preta.
- Mídia precisa viver sob `~/Movies` — é a única árvore que a sandbox do CapCut lê.
- `draft_cover.jpg` é a miniatura do projeto e **o CapCut a regenera sozinho**. Não serve
  para gravar capa.
- O campo `cover` do `draft_info.json` fica `null` até alguém definir capa pela interface.
  Sem um exemplo preenchido para copiar, não tente adivinhar a estrutura — corrompe o draft.
- Exportações vão para `~/Movies/CapCut/<nome do draft>/`, uma pasta por projeto, junto
  com `.MP3` e `.srt` gerados no mesmo passo.

## O `rtk` mente sobre arquivos

O proxy `rtk` reescreve comandos e filtra a saída do `ls`, e já devolveu **listagens
inconsistentes do mesmo diretório** — arquivos que existiam não apareciam e vice-versa.
Para verdade de terreno sobre o sistema de arquivos, liste com `python3 os.listdir`.
