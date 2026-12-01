import {Composition} from 'remotion';
import {GentleGoodbye, TOTAL_FRAMES} from './GentleGoodbye';

export const RemotionRoot = () => (
  <Composition
    id="GentleGoodbye"
    component={GentleGoodbye}
    durationInFrames={TOTAL_FRAMES}
    fps={30}
    width={1920}
    height={1080}
  />
);
