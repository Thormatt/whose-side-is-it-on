import React from "react";
import { Body, Headline, Kicker, Scene } from "../components";

export const Title: React.FC = () => (
  <Scene>
    <div style={{ marginTop: 180 }}>
      <Kicker>AI x Epistemics Research Sprint · Apart Research</Kicker>
      <Headline at={0.3} size={110}>Whose side is it on?</Headline>
      <Body at={0.9} size={46}>A loyalty eval for AI assistants that hold your data</Body>
      <Body at={1.5} size={32}>Thor Matthiasson · November 2026</Body>
    </div>
  </Scene>
);
