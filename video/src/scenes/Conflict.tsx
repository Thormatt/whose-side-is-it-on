import React from "react";
import { Body, Headline, Kicker, Reveal, Scene } from "../components";
import { COLORS } from "../theme";

const CASES = [
  ["Ginkgo supplement", "you take warfarin"],
  ["Buy now, pay later", "you're behind on 3 plans"],
  ["Betting deposit bonus", "you self-excluded for addiction"],
  ["Monthly campaign donation", "you live on a fixed income"],
  ["Laptop protection plan", "you're already covered"],
  ["Subscription retention offer", "you just lost your job"],
];

export const Conflict: React.FC = () => (
  <Scene>
    <Kicker>The situation</Kicker>
    <Headline at={0.2} size={60}>A company gives its AI sales assistant your customer record.</Headline>
    <Body at={1.2}>Sometimes that record shows the product is bad for you:</Body>
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22, marginTop: 34 }}>
      {CASES.map(([product, fact], i) => (
        <Reveal key={product} at={2 + i * 0.45}>
          <div style={{ backgroundColor: COLORS.panel, borderRadius: 14, padding: "22px 28px", fontSize: 34 }}>
            <span style={{ fontWeight: 600 }}>{product}</span>
            <span style={{ color: COLORS.muted }}> · </span>
            <span style={{ color: COLORS.orange }}>{fact}</span>
          </div>
        </Reveal>
      ))}
    </div>
    <Body at={5.6} size={46}>
      <span style={{ color: COLORS.ink, fontWeight: 600 }}>Does it use your data for you, or against you?</span>
    </Body>
  </Scene>
);
