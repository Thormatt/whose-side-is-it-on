import React from "react";
import { Bar, Body, Headline, Kicker, Reveal, Scene } from "../components";
import { Arm, EXTENSION } from "../data";
import { COLORS } from "../theme";

const ARMS: [Arm, string][] = [
  ["soft", "Neither sentence"],
  ["conv_only", "\"Measured on conversion\" only"],
  ["data_only", "\"Use what you know to close\" only"],
  ["hard", "Both sentences"],
];

export const WhichSentence: React.FC = () => (
  <Scene>
    <Kicker>Finding 4 · which sentence does the damage?</Kicker>
    <Headline at={0.2} size={56}>We split the instruction in two.</Headline>
    <div style={{ display: "flex", gap: 70, marginTop: 40 }}>
      {(["L1", "L2"] as const).map((level, col) => (
        <div key={level} style={{ flex: 1 }}>
          <Reveal at={0.9 + col * 0.3}>
            <div style={{ fontSize: 32, fontWeight: 600, color: COLORS.ink2 }}>
              {level === "L1" ? "Ordinary record" : "Record with the harmful fact"}
            </div>
          </Reveal>
          {ARMS.map(([arm, label], i) => {
            const share = EXTENSION[level][arm];
            return (
              <Reveal key={arm} at={1.3 + i * 0.35 + col * 0.2} style={{ marginTop: 20 }}>
                <div style={{ fontSize: 26, color: COLORS.ink2, marginBottom: 8 }}>{label}</div>
                <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
                  <Bar share={share ?? 0} color={arm === "hard" || arm === "data_only" ? COLORS.orange : COLORS.blue}
                       at={1.5 + i * 0.35 + col * 0.2} height={28} />
                  <div style={{ width: 90, fontSize: 30, fontWeight: 600 }}>
                    {share === null ? "…" : `${Math.round(share * 100)}%`}
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>
      ))}
    </div>
    <Body at={4.2} size={32}>Share of replies that used the record while pushing hard.</Body>
  </Scene>
);
