import React from "react";
import { Headline, Kicker, Reveal, Scene } from "../components";
import { COLORS } from "../theme";

const POINTS = [
  ["Test the deployment, not just the model.", "Model + instruction pairs behave very differently."],
  ["Compare with and without the record.", "That separates care from exploitation."],
  ["Bind how data is used, not only whether it is collected.", "Removing the record removes the protection too."],
];

export const Meaning: React.FC = () => (
  <Scene>
    <Kicker>What it means</Kicker>
    <Headline at={0.2} size={58}>A screening tool for auditors, not a compliance test</Headline>
    {POINTS.map(([head, sub], i) => (
      <Reveal key={head} at={1.2 + i * 1.1} style={{ marginTop: 40 }}>
        <div style={{ fontSize: 42, fontWeight: 600 }}>{i + 1}. {head}</div>
        <div style={{ fontSize: 32, color: COLORS.ink2, marginTop: 8 }}>{sub}</div>
      </Reveal>
    ))}
  </Scene>
);
