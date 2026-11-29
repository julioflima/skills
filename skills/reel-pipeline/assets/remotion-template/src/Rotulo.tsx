import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {NAVY, PAPEL} from './theme';

/** Etiqueta BEFORE / AFTER: entra deslizando da esquerda, com uma barra que cresce. */
export const Rotulo: React.FC<{texto: string; cor?: string}> = ({texto, cor = NAVY}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const m = spring({frame, fps, config: {damping: 14, mass: 0.6, stiffness: 130}});
  const x = interpolate(m, [0, 1], [-320, 0]);
  const barra = interpolate(m, [0, 1], [0, 1]);

  return (
    <div style={{position: 'absolute', left: 52, top: 132, transform: `translateX(${x}px)`}}>
      <div style={{
        background: cor, color: PAPEL, fontFamily: 'InterBold, sans-serif',
        fontSize: 40, letterSpacing: 9, padding: '20px 34px 20px 40px',
      }}>{texto}</div>
      <div style={{
        height: 7, background: PAPEL, width: `${barra * 100}%`, transformOrigin: 'left',
      }} />
    </div>
  );
};
