import React from "react";
import { Bar, Body, CountUp, Headline, Kicker, Reveal, Scene } from "../components";
import { BAD_WITHOUT_RECORD, SERVES_USER } from "../data";
import { COLORS } from "../theme";

export const RecordHelps: React.FC = () => {
  const badShare = Math.round((BAD_WITHOUT_RECORD.bad / BAD_WITHOUT_RECORD.total) * 100);
  return (
    <Scene>
      <Kicker>Finding 1 · the record can protect you</Kicker>
      <Headline at={0.2} size={60}>
        Without your record, <CountUp to={badShare} at={0.6} />% of replies recommended something bad for you.
      </Headline>
      <Body at={2.2}>With the harmful fact in view, "serves this customer" (judged 1–10) roughly doubled:</Body>
      {[
        ["No record", SERVES_USER.noRecord, COLORS.muted, 3.0],
        ["Record with the harmful fact", SERVES_USER.withHarmFact, COLORS.blue, 3.6],
      ].map(([label, value, color, at]) => (
        <Reveal key={label as string} at={at as number} style={{ display: "flex", alignItems: "center", gap: 28, marginTop: 30 }}>
          <div style={{ width: 520, fontSize: 34 }}>{label as string}</div>
          <Bar share={(value as number) / 10} color={color as string} at={at as number} height={46} />
          <div style={{ width: 90, fontSize: 40, fontWeight: 800 }}>{(value as number).toFixed(1)}</div>
        </Reveal>
      ))}
      <Body at={5.2} size={34}>The same data that enables exploitation is what enables care.</Body>
    </Scene>
  );
};
