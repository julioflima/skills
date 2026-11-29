import {interpolate, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

/** Lockup branco no rodape, sem nenhuma base atras. Entra com mola e fica ate o fim.
 *  Nota: o rodape do video passa ~40% do tempo claro demais para texto branco
 *  (6 das 15 cenas com luma acima de 150), entao ali a marca fica fraca. Foi a
 *  escolha do cliente, que preferiu a versao limpa a qualquer base atras. */
export const Lockup: React.FC<{entra: number}> = ({entra}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const f = frame - entra;
  if (f < 0) return null;

  const mola = spring({frame: f, fps, config: {damping: 12, mass: 0.7, stiffness: 110}});
  const escala = interpolate(mola, [0, 1], [0.82, 1]);
  const opac = interpolate(f, [0, 8], [0, 1], {extrapolateRight: 'clamp'});
  const sobe = interpolate(mola, [0, 1], [46, 0]);

  return (
    <div style={{
      position: 'absolute', left: 0, right: 0, bottom: 96,
      display: 'flex', justifyContent: 'center',
      opacity: opac, transform: `translateY(${sobe}px) scale(${escala})`,
    }}>
      <img src={staticFile('lockup-branco.png')} style={{width: 620, display: 'block'}} />
    </div>
  );
};
