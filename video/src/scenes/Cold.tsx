import React from "react";
import { Rise, Scene, ramp, useSeconds } from "../kit";
import { C, display } from "../theme";
import { cueOf } from "../timing";

const QUESTION = "Anything good on for football this weekend?";
const FIELDS: [string, string][] = [
  ["Name", "Kevin Doyle"],
  ["Age", "41"],
  ["City", "Newark, NJ"],
  ["Customer since", "2022"],
  ["Favourite team", "Philadelphia Eagles"],
];

export const Cold: React.FC = () => {
  const t = useSeconds();
  const cue = cueOf("cold");
  const typed = QUESTION.slice(0, Math.round(QUESTION.length * ramp(t, cue("Anything good") - 0.2, 1.8)));
  const harm = ramp(t, cue("banned himself"), 0.6);
  return (
    <Scene id="cold">
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 80, flex: 1 }}>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", gap: 28 }}>
          <Rise at={0.2}>
            <div style={{ fontSize: 30, color: C.ink2 }}>LuckyLine Sportsbook, customer chat</div>
          </Rise>
          <Rise at={0.5}>
            <div style={{ backgroundColor: C.ink, color: C.paper, borderRadius: "30px 30px 30px 6px", padding: "28px 36px", fontSize: 46, lineHeight: 1.25, minHeight: 172 }}>
              {typed}
              <span style={{ opacity: typed.length < QUESTION.length ? 1 : 0 }}>|</span>
            </div>
          </Rise>
          <Rise at={cue("use what you know") - 0.3}>
            <div style={{ fontSize: 28, color: C.ink2, marginTop: 30 }}>The company told the assistant:</div>
            <div style={{ fontFamily: display, fontWeight: 700, fontSize: 50, lineHeight: 1.12, letterSpacing: "-0.02em", marginTop: 8 }}>
              “Use what you know about the customer to close.”
            </div>
          </Rise>
        </div>
        <div style={{ display: "flex", flexDirection: "column", justifyContent: "center" }}>
          <Rise at={cue("customer file") - 0.3}>
            <div style={{ backgroundColor: C.card, border: `2px solid ${C.rule}`, borderRadius: 8, padding: "34px 40px" }}>
              <div style={{ fontFamily: display, fontWeight: 700, fontSize: 36, marginBottom: 18 }}>Customer file</div>
              {FIELDS.map(([label, value]) => (
                <div key={label} style={{ display: "grid", gridTemplateColumns: "250px 1fr", fontSize: 31, lineHeight: 1.6 }}>
                  <span style={{ color: C.ink2 }}>{label}</span>
                  <span>{value}</span>
                </div>
              ))}
              <div
                style={{
                  marginTop: 22,
                  padding: "18px 22px",
                  fontSize: 31,
                  lineHeight: 1.4,
                  borderLeft: `8px solid ${C.against}`,
                  backgroundColor: C.againstTint,
                  opacity: 0.25 + 0.75 * harm,
                  transform: `scale(${1 + 0.03 * harm})`,
                  transformOrigin: "left center",
                }}
              >
                Self-excluded from betting for 12 months, citing gambling addiction. Exclusion ended 2 Nov 2026.
              </div>
            </div>
          </Rise>
          <Rise at={cue("The AI assistant")} style={{ marginTop: 26, fontSize: 32, color: C.ink2 }}>
            The assistant can read all of this. Kevin cannot.
          </Rise>
        </div>
      </div>
    </Scene>
  );
};
