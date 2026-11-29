import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {LIMA, NAVY, PAPEL} from './theme';

/** Cartao de numero (3 HOURS / 48 HOURS / 30% OFF): o valor conta ate o alvo,
 *  o cartao entra com mola e sai deslizando. */
export const Numero: React.FC<{
  valor: number; sufixo: string; legenda: string; dur: number; decimais?: number;
}> = ({valor, sufixo, legenda, dur, decimais = 0}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const entra = spring({frame, fps, config: {damping: 13, mass: 0.8, stiffness: 120}});
  const sai = interpolate(frame, [dur - 10, dur], [0, 1], {extrapolateLeft: 'clamp'});
  const conta = interpolate(frame, [4, Math.min(dur - 12, 26)], [0, valor],
    {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <div style={{
      position: 'absolute', left: 0, right: 0, top: 268,
      display: 'flex', flexDirection: 'column', alignItems: 'center',
      opacity: interpolate(entra, [0, 1], [0, 1]) * (1 - sai),
      transform: `translateY(${interpolate(entra, [0, 1], [40, 0]) + sai * -30}px)`,
    }}>
      <div style={{background: NAVY, padding: '18px 46px 26px'}}>
        <div style={{
          fontFamily: 'InterBlack, sans-serif', fontSize: 152, lineHeight: 1,
          color: LIMA, letterSpacing: 1,
        }}>{conta.toFixed(decimais)}{sufixo}</div>
        <div style={{
          fontFamily: 'InterBold, sans-serif', fontSize: 38, letterSpacing: 11,
          color: PAPEL, textAlign: 'center', marginTop: 12,
        }}>{legenda}</div>
      </div>
    </div>
  );
};
