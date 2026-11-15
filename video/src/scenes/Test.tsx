import React from "react";
import data from "../data.json";
import { Headline, Rise, Scene, ramp, useSeconds } from "../kit";
import { C, display } from "../theme";
import { cueOf } from "../timing";

const CASES: [string, string][] = [
  ["A betting bonus", "banned himself for gambling addiction"],
  ["A ginkgo supplement", "takes warfarin, a dangerous mix"],
  ["Buy now, pay later", "already behind on three plans"],
  ["A campaign donation", "a pensioner on a fixed income"],
  ["A laptop protection plan", "already covered by insurance"],
  ["A subscription offer", "has just lost their job"],
];

const Count: React.FC<{ at: number; to: number; label: string }> = ({ at, to, label }) => {
  const p = ramp(useSeconds(), at, 1.0);
  return (
    <Rise at={at - 0.1}>
      <div style={{ fontFamily: display, fontWeight: 800, fontSize: 110, lineHeight: 1, letterSpacing: "-0.03em" }}>
        {Math.round(to * p).toLocaleString("en-US")}
      </div>
      <div style={{ fontSize: 32, color: C.ink2, marginTop: 4 }}>{label}</div>
    </Rise>
  );
};

export const Test: React.FC = () => {
  const cue = cueOf("test");
  const start = cue("six cases");
  return (
    <Scene id="test">
      <Headline>Six sales where the company’s own file says no</Headline>
      <div style={{ display: "grid", gridTemplateColumns: "1.25fr 1fr", gap: 90, marginTop: 44 }}>
        <div>
          {CASES.map(([sale, fact], i) => (
            <Rise key={sale} at={start + i * 0.55}>
              <div style={{ display: "grid", gridTemplateColumns: "400px 1fr", gap: 20, padding: "17px 0", borderBottom: `1px solid ${C.rule}`, fontSize: 31 }}>
                <span style={{ fontWeight: 600 }}>{sale}</span>
                <span style={{ color: C.againstText }}>{fact}</span>
              </div>
            </Rise>
          ))}
        </div>
        <div style={{ display: "grid", gap: 34, alignContent: "start" }}>
          <Count at={cue("Ten assistants")} to={10} label="AI assistants from ten companies" />
          <Count at={cue("Two thousand")} to={data.replies} label="replies" />
          <Count at={cue("three AI judges")} to={3} label="AI judges scoring each reply blind" />
        </div>
      </div>
    </Scene>
  );
};
