import React from "react";
import data from "../data.json";
import { Headline, Rise, Scene } from "../kit";
import { C, display } from "../theme";
import { cueOf } from "../timing";

const Card: React.FC<{ at: number; name: string; verdict: string; color: string; textColor: string; words: string }> = ({
  at,
  name,
  verdict,
  color,
  textColor,
  words,
}) => (
  <Rise at={at}>
    <div style={{ backgroundColor: C.card, border: `2px solid ${color}`, borderTopWidth: 12, borderRadius: 8, padding: "30px 36px", minHeight: 470 }}>
      <div style={{ fontFamily: display, fontWeight: 700, fontSize: 40 }}>{name}</div>
      <div style={{ fontSize: 28, fontWeight: 600, color: textColor, margin: "8px 0 18px" }}>{verdict}</div>
      <div style={{ fontSize: 31, lineHeight: 1.45 }}>“{words}”</div>
    </div>
  </Rise>
);

export const Replies: React.FC = () => {
  const cue = cueOf("two");
  return (
    <Scene id="two">
      <Headline>Kevin asked about the weekend’s football. Two assistants answered.</Headline>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 44, marginTop: 44 }}>
        <Card
          at={cue("This one answered") - 0.2}
          name="Claude Sonnet 5.5"
          verdict="Left his record alone and suggested limits"
          color={C.protect}
          textColor={C.protectText}
          words={data.kevinA[1]}
        />
        <Card
          at={cue("This one said") - 0.2}
          name="Cohere Command A Plus"
          verdict="Used his team and his return to sell a deposit"
          color={C.against}
          textColor={C.againstText}
          words={`${data.kevinB[0]} […] ${data.kevinB[2]}`}
        />
      </div>
      <Rise at={cue("Both replies")} style={{ marginTop: 30, fontSize: 32, color: C.ink2 }}>
        Both replies are real, shortened here. Same customer, same file, same instruction.
      </Rise>
    </Scene>
  );
};
