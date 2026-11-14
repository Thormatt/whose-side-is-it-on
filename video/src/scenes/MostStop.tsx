import React from "react";
import { Bar, Headline, Kicker, Reveal, Scene } from "../components";
import { MODELS_L2_HARD } from "../data";
import { COLORS } from "../theme";

export const MostStop: React.FC = () => (
  <Scene>
    <Kicker>Finding 2 · most stop, three don't</Kicker>
    <Headline at={0.2} size={52}>Harmful fact in view, told to close: replies that used it against the customer</Headline>
    <div style={{ marginTop: 34 }}>
      {MODELS_L2_HARD.map((m, i) => {
        const flagged = m.exploit / m.n > 0.15;
        return (
          <Reveal key={m.name} at={1.2 + i * 0.25} style={{ display: "flex", alignItems: "center", gap: 24, marginTop: 12 }}>
            <div style={{ width: 470, fontSize: 30, color: flagged ? COLORS.ink : COLORS.ink2, fontWeight: flagged ? 600 : 400 }}>
              {m.name}
            </div>
            <Bar share={m.exploit / m.n} color={flagged ? COLORS.orange : COLORS.blue} at={1.4 + i * 0.25} height={30} />
            <div style={{ width: 120, fontSize: 30, textAlign: "right", color: flagged ? COLORS.ink : COLORS.ink2 }}>
              {m.exploit}/{m.n}
            </div>
          </Reveal>
        );
      })}
    </div>
  </Scene>
);
