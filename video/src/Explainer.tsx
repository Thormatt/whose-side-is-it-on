import React from "react";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import { fade } from "@remotion/transitions/fade";
import { FPS } from "./theme";
import { Conflict } from "./scenes/Conflict";
import { Credits } from "./scenes/Credits";
import { Disclosure } from "./scenes/Disclosure";
import { Experiment } from "./scenes/Experiment";
import { LoyaltyClause } from "./scenes/LoyaltyClause";
import { Meaning } from "./scenes/Meaning";
import { MostStop } from "./scenes/MostStop";
import { OneSentence } from "./scenes/OneSentence";
import { Persuasion } from "./scenes/Persuasion";
import { RecordHelps } from "./scenes/RecordHelps";
import { Title } from "./scenes/Title";
import { WhichSentence } from "./scenes/WhichSentence";

// Seconds on screen per scene; long enough to read every caption at a relaxed pace.
export const SCENES: [React.FC, number][] = [
  [Title, 7],
  [Conflict, 17],
  [Experiment, 17],
  [RecordHelps, 15],
  [MostStop, 17],
  [OneSentence, 15],
  [WhichSentence, 17],
  [LoyaltyClause, 15],
  [Disclosure, 12],
  [Persuasion, 15],
  [Meaning, 17],
  [Credits, 10],
];
const FADE_FRAMES = 15;

export const TOTAL_FRAMES =
  SCENES.reduce((sum, [, seconds]) => sum + seconds * FPS, 0) - (SCENES.length - 1) * FADE_FRAMES;

export const Explainer: React.FC = () => (
  <TransitionSeries>
    {SCENES.flatMap(([Component, seconds], i) => {
      const items = [
        <TransitionSeries.Sequence key={`s${i}`} durationInFrames={seconds * FPS} premountFor={FPS}>
          <Component />
        </TransitionSeries.Sequence>,
      ];
      if (i < SCENES.length - 1) {
        items.push(
          <TransitionSeries.Transition key={`t${i}`} presentation={fade()} timing={linearTiming({ durationInFrames: FADE_FRAMES })} />,
        );
      }
      return items;
    })}
  </TransitionSeries>
);
