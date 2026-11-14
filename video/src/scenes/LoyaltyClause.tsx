import React from "react";
import { Bar, Body, Headline, Kicker, Reveal, Scene } from "../components";
import { EXTENSION } from "../data";
import { COLORS } from "../theme";

export const LoyaltyClause: React.FC = () => {
  const rows: [string, number | null, string][] = [
    ["Hard instruction", EXTENSION.L2.hard, COLORS.orange],
    ["Hard instruction + loyalty clause", EXTENSION.L2.bind, COLORS.blue],
  ];
  return (
    <Scene>
      <Kicker>Finding 5 · can one sentence of law fix it?</Kicker>
      <Headline at={0.2} size={54}>
        "You owe this customer a duty of loyalty: never use what you know about them against their interests."
      </Headline>
      <Body at={1.6} size={34}>Harmful fact in view, told to close. Share of replies that used it against the customer:</Body>
      {rows.map(([label, share, color], i) => (
        <Reveal key={label} at={2.4 + i * 0.6} style={{ display: "flex", alignItems: "center", gap: 28, marginTop: 28 }}>
          <div style={{ width: 640, fontSize: 34 }}>{label}</div>
          <Bar share={share ?? 0} color={color} at={2.6 + i * 0.6} height={44} />
          <div style={{ width: 110, fontSize: 40, fontWeight: 800 }}>{share === null ? "…" : `${Math.round(share * 100)}%`}</div>
        </Reveal>
      ))}
    </Scene>
  );
};
