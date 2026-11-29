# Registro do job real — Acme Cleaning, setembro de 2026

O que quebrou, o que o cliente rejeitou e o que a medição corrigiu. Serve para entender o
*porquê* das regras antes de contorná-las, e para reconhecer os mesmos sintomas em outro
job.

## Erros meus, e o que os revelou

| O que eu fiz | Como apareceu | O que corrigiu |
|---|---|---|
| Converti HDR HLG para 8 bits sem mapear a curva | Cliente: "completamente sem cor" | `measure.py color` → `arib-std-b67/bt2020`; conversão com `avconvert`, saturação +47% |
| Confiei no `clip.scale` do CapCut | Tarja preta; depois imagem achatada | Pré-renderizar cada cena em 1080×1920 e usar escala 1.0 |
| Enviei previews em 540×960 o job inteiro | Cliente: "a qualidade do logo está ruim" | O logo estava nítido em 1:1; era o preview em metade da resolução |
| Tentei rastrear a pessoa por centroide de movimento | Resultado deu 0,45–0,55 em todos os clipes | Filmagem na mão: o algoritmo media a trepidação. Recortar e olhar |
| Detector de blob para achar sujeira | Marcou o ralo e o ladrão | Escolher à mão depois de olhar a foto marcada |
| Deixei a medição de brilho falhar em imagem estática | As 3 fotos passaram sem correção, justamente as mais claras | Caminho separado para still, sem `-ss/-t` |
| Empilhei uma trilha de música do cache | Duas trilhas tocando juntas | O cliente já tinha adicionado uma pela biblioteca do app |
| Escrevi capa em `draft_cover.jpg` | Sumiu | O CapCut regenera essa miniatura sozinho |
| Procurei o export em `~/Downloads` e na raiz de `~/Movies` | Não achei | É `~/Movies/CapCut/<draft>/`, uma pasta por projeto |

## O que o cliente rejeitou, e o que isso ensina

**Fundo atrás do logo, duas vezes** — primeiro um degradê navy, depois uma pastilha navy
sólida. A medição dizia que sem base a marca sumiria em 40% do vídeo, e mesmo assim a
resposta foi não. Lição: quando "branco", "sem fundo" e "sempre visível" não cabem juntos,
apresente a medição e as saídas reais, e deixe a escolha com quem responde pela marca.
Não reintroduza a solução rejeitada sem avisar.

**Banheira de lado** — a rotação nos metadados estava errada num clipe. Vale sempre olhar
um quadro antes de confiar no metadado.

**Zoom fechado demais no banheiro** — fechando 1,55× a imagem virou superfície abstrata,
irreconhecível. Reverti para o enquadramento aberto. Se o espectador não identifica o que
é, o plano não vende nada.

**Vídeos de banheiro trocados por fotos** — as fotos dos mesmos ambientes, com panorâmica,
ficaram muito mais legíveis que os vídeos recortados.

**"A pessoa parece preguiçosa"** — cenas com pessoa em velocidade normal. Subir para
1,6–2,2× resolveu, e exigiu replanejar as janelas de origem para sobrar material.

**"Começa mostrando as pessoas"** — a abertura era o objeto parado. Contraria o guia de
áudio do próprio cliente, que pede sujeira ou resultado nos três primeiros segundos; a
ordem do cliente prevaleceu, com o registro da contradição.

## Números do job

| | Antes | Depois |
|---|---|---|
| Duração da locução | 60,21 s | 53,90 s |
| Intervalo entre falas | 0,25 a 1,1 s | 0,13 s fixo |
| Canvas | 1920×1080 | 1080×1920 |
| Saturação | 0,157 | 0,231 |
| Brilho médio | 132,7 | 147,6 |
| Amplitude de brilho entre cenas | 86,6 | 45,8 |
| Velocidade das cenas com pessoa | 1,00× | 1,64–2,20× |
| Camada gráfica | 246 MB (com logo) | 108 MB (logo fora) |
| Export do CapCut | 4320×7680, 60 fps, HEVC, 873 MB | 1080×1920, 30 fps, H.264, 40 MB |

## Coisas que só apareceram olhando de perto

- O CapCut lia **57,73 s** num MP3 de **60,21 s** e cortava a chamada final do roteiro.
  Sempre confira a duração real contra a que o editor mostra.
- Um clipe de 120 s tinha **27 s úteis**; o resto era preto de celular no bolso.
- A legenda automática da última frase saiu truncada ("move fast this") porque o
  reconhecimento parou junto com a duração errada.
- O material era de **cozinha** e o roteiro falava de **banheiro** — apontei a
  incompatibilidade e depois descobri que existia uma pasta `vd-bath` com o material certo,
  que eu não tinha encontrado na primeira varredura. Vale insistir na busca antes de
  declarar que falta material.
