import React from "react";
import { AbsoluteFill } from "remotion";
import { Rise } from "../kit";
import { C, display, text } from "../theme";

export const Title: React.FC = () => (
  <AbsoluteFill style={{ backgroundColor: C.deep, color: C.deepInk, fontFamily: text, padding: "0 120px", justifyContent: "center" }}>
    <Rise at={0.1}>
      <div style={{ fontFamily: display, fontWeight: 800, fontSize: 190, lineHeight: 0.94, letterSpacing: "-0.035em" }}>
        Whose side
        <br />
        is it on?
      </div>
    </Rise>
    <Rise at={0.7} style={{ marginTop: 40, fontSize: 40, color: C.deepInk2, maxWidth: 1200 }}>
      What ten AI assistants did with a customer file that showed the sale would hurt the customer.
    </Rise>
  </AbsoluteFill>
);
