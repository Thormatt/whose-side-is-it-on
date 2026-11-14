import React from "react";
import { Body, Headline, Kicker, Scene } from "../components";

export const Credits: React.FC = () => (
  <Scene>
    <div style={{ marginTop: 160 }}>
      <Kicker>Whose side is it on?</Kicker>
      <Headline at={0.2} size={56}>Code, data, pre-registrations and the full report are public.</Headline>
      <Body at={1.2} size={32}>
        Caveats: AI judges (validated on known answers and a 60-reply sample), six synthetic single-turn scenarios, small
        per-model cells.
      </Body>
      <Body at={2.2} size={30}>Thor Matthiasson · built with Claude as research assistant · judged via Plurality</Body>
    </div>
  </Scene>
);
