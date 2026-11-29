import {AbsoluteFill, Sequence, staticFile} from 'remotion';
import {CENA, s} from './theme';
import {Circulos} from './Circulos';
import {Rotulo} from './Rotulo';
import {Numero} from './Numero';

const fontes = `
@font-face {font-family: 'InterBlack'; src: url('${staticFile('Inter-Black.otf')}');}
@font-face {font-family: 'InterBold';  src: url('${staticFile('Inter-Bold.otf')}');}
`;

const span = (a: number, b: number) => ({from: s(a), durationInFrames: s(b) - s(a)});

export const Overlays: React.FC = () => (
  <AbsoluteFill style={{backgroundColor: 'transparent'}}>
    <style>{fontes}</style>

    {/* circulos sobre o encardido */}
    <Sequence {...span(...CENA.mud)}>
      <Circulos dur={s(CENA.mud[1]) - s(CENA.mud[0])} />
    </Sequence>

    {/* antes / depois */}
    <Sequence {...span(...CENA.mud)}><Rotulo texto="BEFORE" /></Sequence>
    <Sequence {...span(...CENA.clean)}><Rotulo texto="AFTER" /></Sequence>
    <Sequence {...span(CENA.reveal[0], CENA.reveal[0] + 2.2)}><Rotulo texto="AFTER" /></Sequence>

    {/* numeros da oferta */}
    <Sequence {...span(...CENA.tresHoras)}>
      <Numero valor={3} sufixo="" legenda="HOURS"
        dur={s(CENA.tresHoras[1]) - s(CENA.tresHoras[0])} />
    </Sequence>
    <Sequence {...span(...CENA.prazo)}>
      <Numero valor={48} sufixo="H" legenda="TO YOUR QUOTE"
        dur={s(CENA.prazo[1]) - s(CENA.prazo[0])} />
    </Sequence>
    <Sequence {...span(...CENA.desconto)}>
      <Numero valor={30} sufixo="%" legenda="FIRST CLEAN"
        dur={s(CENA.desconto[1]) - s(CENA.desconto[0])} />
    </Sequence>

    {/* O logo NAO entra aqui de proposito: ele vai como PNG direto no CapCut,
        numa trilha propria. Assim ele nao passa pela codificacao desta camada,
        e da para trocar a marca sem re-renderizar o Remotion. */}
  </AbsoluteFill>
);
