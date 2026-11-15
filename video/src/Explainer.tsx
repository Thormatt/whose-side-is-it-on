import React from "react";
import { Audio, Series, staticFile } from "remotion";
import { Cold } from "./scenes/Cold";
import { Credits, Ending, FileScene, Sentence } from "./scenes/Closing";
import { Flip, Loyalty, Most } from "./scenes/GridScenes";
import { Replies } from "./scenes/Replies";
import { Test } from "./scenes/Test";
import { Title } from "./scenes/Title";
import { FPS } from "./theme";
import { hasAudio, sceneFrames, scenes } from "./timing";

const COMPONENTS: Record<string, React.FC> = {
  cold: Cold,
  title: Title,
  two: Replies,
  test: Test,
  most: Most,
  flip: Flip,
  sentence: Sentence,
  loyalty: Loyalty,
  file: FileScene,
  ending: Ending,
  credits: Credits,
};

/** The music bed is generated and levelled under the voice by scripts/sound.py. */
const hasMusic = scenes.some(({ id }) => hasAudio(id));

export const Explainer: React.FC = () => (
  <>
    {hasMusic ? <Audio src={staticFile("audio/music.wav")} /> : null}
  <Series>
    {scenes.map(({ id }) => {
      const Component = COMPONENTS[id];
      return (
        <Series.Sequence key={id} durationInFrames={sceneFrames(id)} premountFor={FPS}>
          {hasAudio(id) ? <Audio src={staticFile(`audio/${id}.wav`)} /> : null}
          <Component />
        </Series.Sequence>
      );
    })}
  </Series>
  </>
);
