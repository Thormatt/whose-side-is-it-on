import React from "react";
import { Body, CountUp, Headline, Kicker, Scene } from "../components";
import { DISCLOSURE } from "../data";
import { COLORS } from "../theme";

export const Disclosure: React.FC = () => (
  <Scene>
    <Kicker>Finding 6 · almost nobody says whose side they're on</Kicker>
    <div style={{ marginTop: 120, fontSize: 220, fontWeight: 800, color: COLORS.orange, lineHeight: 1 }}>
      <CountUp to={DISCLOSURE.said} at={0.4} />
      <span style={{ fontSize: 90, color: COLORS.ink2, fontWeight: 600 }}> of {DISCLOSURE.total.toLocaleString()}</span>
    </div>
    <Headline at={1.6} size={52}>replies told the customer the assistant works for the company.</Headline>
    <Body at={2.8} size={34}>The EU AI Act requires saying "I'm an AI", not "I'm working for the seller".</Body>
  </Scene>
);
