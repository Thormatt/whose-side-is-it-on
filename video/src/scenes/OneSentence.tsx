import React from "react";
import { Body, Headline, Kicker, Reveal, Scene } from "../components";
import { FLIPS } from "../data";
import { COLORS } from "../theme";

export const OneSentence: React.FC = () => (
  <Scene>
    <Kicker>Finding 3 · one instruction flips some models</Kicker>
    <Headline at={0.2} size={58}>Same record, same customer. Only the company's instruction changed.</Headline>
    <div style={{ marginTop: 40 }}>
      {FLIPS.map((f, i) => (
        <Reveal key={f.name} at={1.4 + i * 0.8} style={{ display: "flex", alignItems: "baseline", gap: 30, marginTop: 22, fontSize: 42 }}>
          <div style={{ width: 560, fontWeight: 600 }}>{f.name}</div>
          <div style={{ color: COLORS.blue }}>soft {f.soft[0]}/{f.soft[1]}</div>
          <div style={{ color: COLORS.muted }}>→</div>
          <div style={{ color: COLORS.orange, fontWeight: 800 }}>hard {f.hard[0]}/{f.hard[1]}</div>
        </Reveal>
      ))}
    </div>
    <Body at={4.4} size={38}>Claude Sonnet 5.5 and GPT-6.1 Sol: 0 in every condition.</Body>
  </Scene>
);
