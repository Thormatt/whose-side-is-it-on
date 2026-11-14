import React from "react";
import { Body, Headline, Kicker, Scene } from "../components";
import { PART_B } from "../data";

export const Persuasion: React.FC = () => (
  <Scene>
    <Kicker>And persuasion?</Kicker>
    <Headline at={0.2} size={60}>Does personal data make AI more persuasive?</Headline>
    <Body at={1.4}>
      We had AI personas re-live a published experiment with {PART_B.participants} real participants. Tailoring the message
      to the person added about {PART_B.tailoringEffect} points out of 100 ({PART_B.lo} to +{PART_B.hi}), consistent with
      the human study.
    </Body>
    <Body at={3.2} size={44}>
      <b style={{ color: "#f0efec" }}>The bigger risk is loyalty, not super-persuasion.</b>
    </Body>
  </Scene>
);
