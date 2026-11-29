import {interpolate, useCurrentFrame} from 'remotion';
import {MUD_PAN, SUJEIRA, VERMELHO} from './theme';

/** Circulos vermelhos sobre o encardido. Vivem em coordenadas da FOTO e
 *  acompanham a panoramica; cada um se desenha com uma varredura de arco. */
export const Circulos: React.FC<{dur: number}> = ({dur}) => {
  const frame = useCurrentFrame();
  const t = frame / dur;
  const {imgW, win, from, to} = MUD_PAN;
  const x0 = Math.min(Math.max(0, (from + (to - from) * t) * imgW - win / 2), imgW - win);

  return (
    <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
      {SUJEIRA.map((sp, i) => {
        const cx = sp.x * imgW - x0;
        const cy = sp.y * 1920;
        const r = sp.r * imgW;
        if (cx < -r || cx > 1080 + r) return null;
        // comeca a desenhar quando a mancha entra de fato no quadro
        const entrou = (sp.x * imgW - win + 110 + win / 2) / imgW;
        const tIn = Math.max(0, (entrou - from) / (to - from));
        const p = interpolate(t, [tIn, tIn + 0.12], [0, 1],
          {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
        if (p <= 0) return null;
        const C = 2 * Math.PI * r;
        return (
          <circle key={i} cx={cx} cy={cy} r={r} fill="none" stroke={VERMELHO}
            strokeWidth={9} strokeLinecap="round"
            strokeDasharray={C} strokeDashoffset={C * (1 - p)}
            transform={`rotate(-95 ${cx} ${cy})`} />
        );
      })}
    </svg>
  );
};
