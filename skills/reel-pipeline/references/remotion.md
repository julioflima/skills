# Camada gráfica em Remotion

Rótulos, círculos de destaque, cartões de número e animações saem de um projeto React que
renderiza **uma única camada com alfa**, importada no editor como sobreposição. Vantagem
sobre fazer no CapCut: os tempos e valores ficam em código, versionados e reprodutíveis
entre clientes.

## Montar

```bash
cp -r assets/remotion-template <job>/remotion
cd <job>/remotion && npm install
npx remotion render Overlays out/overlays.mov --codec=prores --prores-profile=4444
```

`remotion.config.ts` já traz `setPixelFormat('yuva444p10le')`, que é o que preserva o alfa.
ProRes 4444 é o formato com melhor suporte a alfa em editores. Fica grande — ~2 MB por
segundo em 1080×1920 — mas é transiente.

Para aliviar o preview do editor, `qtrle` produz arquivo ~9× menor e também carrega alfa;
não confirmei se o CapCut respeita o alfa dele, então teste antes de adotar.

## Estrutura do template

| Arquivo | Papel |
|---|---|
| `src/theme.ts` | Paleta, canvas, fps e **os tempos de cada cena**. Único lugar a editar. |
| `src/Overlays.tsx` | Composição: encaixa cada elemento na sua `Sequence`. |
| `src/Rotulo.tsx` | Etiqueta BEFORE/AFTER com entrada deslizando. |
| `src/Numero.tsx` | Cartão de número contando até o alvo. |
| `src/Circulos.tsx` | Círculos de destaque que acompanham a panorâmica. |
| `src/Lockup.tsx` | Logo — **mantido fora da composição de propósito**. |

## Camadas do tamanho do canvas

Renderize sempre em 1080×1920, mesmo para um elemento pequeno no rodapé. No editor a
camada entra em escala 1.0 e fica imune aos problemas de escala descritos em
`capcut.md`. Custa nada, porque área transparente comprime a quase nada.

## Círculos que acompanham a panorâmica

O truque: os círculos vivem em **coordenadas da foto**, não da tela. Reproduza no
componente a mesma matemática de panorâmica que o `prep.py` usou, e eles seguem sozinhos:

```
x0(t) = clamp(pan(t) * larguraDaImagem - larguraDaJanela/2, 0, larguraDaImagem - janela)
cx    = ponto.x * larguraDaImagem - x0
```

A varredura do traço sai de `strokeDasharray`/`strokeDashoffset` num `<circle>`.

## O logo fica fora

No job o logo saiu da camada e virou um PNG em trilha própria. Duas razões, ambas boas
para qualquer cliente:

- **Uma geração a menos de codificação.** PNG entra sem passar pelo ProRes.
- **Trocar a marca não exige re-renderizar.** Em vídeos futuros basta substituir o
  arquivo — o que é exatamente o que se quer numa biblioteca de peças por cliente.

A animação de entrada dele vai para keyframes do editor, com os mesmos valores.

## Limite de nitidez

A resolução útil do logo é a do canvas. Um lockup com 620 px de largura em 1080×1920 tem
o texto com ~36 px de altura, e nenhum ativo em resolução maior melhora isso. Se a
nitidez incomodar, a saída é **aumentar o logo**, não buscar mais resolução.
