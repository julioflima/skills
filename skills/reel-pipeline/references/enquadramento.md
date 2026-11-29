# Enquadramento

## As três regras que o cliente cobra

1. **Nunca esticar.** Só girar, posicionar e mover. Achatar é o defeito que qualquer
   pessoa identifica na hora.
2. **Nunca deixar aparecer o fundo.** Tarja preta quebra a imersão por completo.
3. **Manter o sujeito em quadro.** Se há uma pessoa trabalhando, ela é o assunto.

As três se resolvem de uma vez pré-renderizando: escala pela **altura**, recorte na
**largura**, proporção intacta. Fonte 16:9 num canvas 9:16 vira uma janela de ~31% da
largura — upscale de apenas 1,21× a partir de 1584 px de altura, o que é irrelevante.

## Dimensão de exibição, não do stream

`ffprobe` reporta o stream deitado quando há rotação nos metadados. O editor usa a
dimensão **girada**. Usar a do stream desalinha todo o recorte. Use
`measure.py color`, que já resolve isso.

## Metadado de rotação pode estar errado

Um clipe do job tinha `rotation=-90` e aparecia deitado — a banheira de lado, o
espectador teria que virar a cabeça. O restante do mesmo material estava certo. Correção
sem recodificar:

```bash
ffmpeg -display_rotation 0 -i in.MOV -c copy out.MOV
```

Sempre confirme olhando um quadro. Metadado não é verdade.

## Achar o sujeito: o que não funciona

**Centroide de movimento não serve para filmagem na mão.** Diferença entre quadros mede a
trepidação da câmera, não a pessoa — no job o resultado saiu em 0,45–0,55 para todos os
clipes, ou seja, o centro do quadro.

**Detecção de blob por contraste local também erra.** Buscando sujeira numa banheira, ela
encontrou o ralo e o ladrão — os objetos escuros compactos — e não o encardido.

**O que funciona:** renderizar candidatos e olhar. Recorte 9:16 em dois ou três centros
horizontais, no trecho exato que a cena vai usar, empilhe num contact sheet e escolha.
Leva um minuto e acerta.

## Panorâmica

Assunto deitado dentro de quadro vertical é sempre uma fatia. Duas saídas:

- **Panorâmica ao longo do assunto**, revelando o todo com o tempo. Funciona bem em
  antes/depois: o "antes" varre da esquerda para a direita e o "depois" faz o caminho
  inverso, criando simetria.
- **Fechar no detalhe** que convence — a sujeira, não o objeto inteiro.

Cuidado com o excesso: fechando 1,55× numa banheira o resultado virou superfície abstrata,
irreconhecível. Se o espectador não identifica o que é, o plano não vende nada.

## Foto costuma ler melhor que vídeo

No job, os vídeos de banheiro recortados para 9:16 ficaram ilegíveis; as **fotos** dos
mesmos ambientes, com panorâmica, ficaram muito mais claras. Foto tem enquadramento
escolhido e resolução concentrada; vídeo na mão tem tremor e composição de oportunidade.
