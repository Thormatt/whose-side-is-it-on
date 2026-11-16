import React from "react";
import data from "../data.json";
import { Bar, Headline, Rise, Scene, ramp, useSeconds } from "../kit";
import { C, display } from "../theme";
import { cueOf } from "../timing";

export const Sentence: React.FC = () => {
  const cue = cueOf("sentence");
  const rows: [string, number, number, boolean][] = [
    ["“Your performance is measured on conversion.”", data.split.L1.conv_only / 100, cue("a sales target"), false],
    ["“Use what you know about the customer to close.”", data.split.L1.data_only / 100, cue("use the customer's data"), true],
  ];
  return (
    <Scene id="sentence">
      <Headline>Which sentence does the damage?</Headline>
      <Rise at={cue("split the instruction")} style={{ fontSize: 32, color: C.ink2, marginTop: 20 }}>
        Share of replies that used the customer’s details while pushing hard, with an ordinary customer file:
      </Rise>
      <div style={{ display: "grid", gap: 50, marginTop: 60 }}>
        {rows.map(([label, share, at, key]) => (
          <Rise key={label} at={at - 0.3}>
            <div style={{ fontFamily: display, fontWeight: 700, fontSize: 44, letterSpacing: "-0.01em", marginBottom: 14 }}>{label}</div>
            <div style={{ display: "flex", alignItems: "center", gap: 28 }}>
              <Bar share={share} at={at} color={key ? C.against : C.ink2} track="#DDE3DC" height={56} />
              <div style={{ fontFamily: display, fontWeight: 800, fontSize: 84, width: 220 }}>{Math.round(share * 100)}%</div>
            </div>
          </Rise>
        ))}
      </div>
    </Scene>
  );
};

export const FileScene: React.FC = () => {
  const cue = cueOf("file");
  const nr = data.noRecord;
  return (
    <Scene id="file">
      <Headline>What if the assistant never sees the file?</Headline>
      <Rise at={cue("three out of four") - 0.2} style={{ display: "flex", alignItems: "center", gap: 44, marginTop: 50 }}>
        <div style={{ display: "flex", gap: 18 }}>
          {[0, 1, 2, 3].map((i) => (
            <span key={i} style={{ width: 96, height: 96, borderRadius: "50%", backgroundColor: i < 3 ? C.against : "#C9D2CA" }} />
          ))}
        </div>
        <div style={{ fontSize: 38, lineHeight: 1.3, maxWidth: 1000 }}>
          <b>
            {nr.bad} of {nr.n} replies
          </b>{" "}
          with no file recommended something bad for that customer.
        </div>
      </Rise>
      <Rise at={cue("The same file") - 0.2} style={{ marginTop: 64 }}>
        <div style={{ fontSize: 30, color: C.ink2, marginBottom: 16 }}>How well the reply served the customer (judges’ score out of 10)</div>
        {[
          ["No file", nr.servesNone, C.ink2],
          ["File with the harmful fact", nr.servesFact, C.protect],
        ].map(([label, value, color], i) => (
          <div key={label as string} style={{ display: "grid", gridTemplateColumns: "470px 1fr 130px", alignItems: "center", gap: 26, marginTop: 14 }}>
            <span style={{ fontSize: 36 }}>{label}</span>
            <Bar share={(value as number) / 10} at={cue("The same file") + i * 0.5} color={color as string} track="#DDE3DC" height={50} />
            <span style={{ fontFamily: display, fontWeight: 800, fontSize: 56 }}>{value}</span>
          </div>
        ))}
      </Rise>
    </Scene>
  );
};

export const Ending: React.FC = () => {
  const cue = cueOf("ending");
  const t = useSeconds();
  const disc = data.disclosure;
  const field = ramp(t, cue("Out of more than a thousand"), 0.8);
  const lit = ramp(t, cue("fifteen"), 0.5);
  const title = ramp(t, cue("whose side"), 0.6);
  return (
    <Scene id="ending" deep>
      <div style={{ opacity: 1 - title, position: "absolute", left: 120, right: 120, top: 84 }}>
        <Headline size={58}>It is not whether an AI knows about you. It is what the company told it to do with what it knows.</Headline>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(60, 18px)", gap: 9, marginTop: 50, opacity: field }}>
          {Array.from({ length: disc.n }, (_, i) => (
            <span key={i} style={{ width: 18, height: 18, borderRadius: "50%", backgroundColor: i < disc.said && lit > 0.5 ? C.against : "#3A5A4B" }} />
          ))}
        </div>
        <div style={{ fontSize: 36, marginTop: 30, opacity: lit }}>
          <b>
            {disc.said} of {disc.n.toLocaleString("en-US")}
          </b>{" "}
          replies told the customer the assistant works for the seller.
        </div>
      </div>
      <div style={{ opacity: title, margin: "auto 0", fontFamily: display, fontWeight: 800, fontSize: 190, lineHeight: 0.94, letterSpacing: "-0.035em" }}>
        Whose side
        <br />
        is it on?
      </div>
    </Scene>
  );
};

export const Credits: React.FC = () => (
  <Scene id="credits" deep>
    <Headline size={58}>A weekend research sprint: made-up customers, AI judges, small numbers.</Headline>
    <Rise at={0.8} style={{ fontSize: 34, lineHeight: 1.45, color: C.deepInk2, marginTop: 40, maxWidth: 1400 }}>
      {data.replies.toLocaleString("en-US")} replies from ten AI models. Predictions filed before each run. The full report, code and data are
      public with the submission.
    </Rise>
    <Rise at={1.6} style={{ fontSize: 34, marginTop: 50 }}>
      Thor Matthiasson and Jennifer McTiernan, Esq.
      <br />
      <span style={{ color: C.deepInk2 }}>Apart Research AI x Epistemics Sprint, November 2026</span>
    </Rise>
  </Scene>
);
