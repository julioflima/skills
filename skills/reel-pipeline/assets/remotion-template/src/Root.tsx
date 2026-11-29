import {Composition} from 'remotion';
import {Overlays} from './Overlays';
import {DUR_S, FPS, H, W, s} from './theme';

export const RemotionRoot: React.FC = () => (
  <Composition
    id="Overlays"
    component={Overlays}
    durationInFrames={s(DUR_S)}
    fps={FPS}
    width={W}
    height={H}
  />
);
