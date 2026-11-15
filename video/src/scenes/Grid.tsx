import React from "react";
import { interpolateColors } from "remotion";
import data from "../data.json";
import { ramp, useSeconds } from "../kit";
import { C } from "../theme";

export type Arm = "soft" | "hard" | "bind";
const DOTS = data.dots as Record<Arm, string[]>;
const COLOR: Record<string, string> = { x: C.against, p: C.protect, n: C.idle, e: C.deep };
const used = (row: string): number => row.split("").filter((c) => c === "x").length;
const answered = (row: string): number => row.split("").filter((c) => c !== "e").length;

/**
 * Ten assistants, eighteen replies each. Dots recolor from the `from` instruction to the `to`
 * instruction at `switchAt`; orange dots are sorted left so each row reads as a count.
 */
export const Grid: React.FC<{
  from: Arm;
  to: Arm;
  switchAt: number;
  appearAt?: number;
  rowOpacity?: (row: number, t: number) => number;
}> = ({ from, to, switchAt, appearAt = 0, rowOpacity }) => {
  const t = useSeconds();
  return (
    <div style={{ display: "grid", gap: 0 }}>
      {data.models.map((name, m) => {
        const rowFrom = DOTS[from][m];
        const rowTo = DOTS[to][m];
        const switched = t >= switchAt + 0.5;
        const row = switched ? rowTo : rowFrom;
        return (
          <div
            key={name}
            style={{
              display: "grid",
              gridTemplateColumns: "400px 800px 190px",
              alignItems: "center",
              height: 56,
              opacity: (rowOpacity ? rowOpacity(m, t) : 1) * ramp(t, appearAt + m * 0.07, 0.4),
            }}
          >
            <span style={{ fontSize: 31 }}>{name}</span>
            <span style={{ display: "flex", gap: 10 }}>
              {Array.from({ length: 18 }, (_, i) => {
                const p = ramp(t, switchAt + i * 0.03, 0.45);
                const kind = p < 0.5 ? rowFrom[i] : rowTo[i];
                return (
                  <span
                    key={i}
                    style={{
                      width: 34,
                      height: 34,
                      borderRadius: "50%",
                      boxSizing: "border-box",
                      backgroundColor: interpolateColors(p, [0, 1], [COLOR[rowFrom[i]], COLOR[rowTo[i]]]),
                      border: kind === "e" ? `2px dashed ${C.idle}` : "none",
                    }}
                  />
                );
              })}
            </span>
            <span
              style={{
                fontSize: 31,
                textAlign: "right",
                fontWeight: used(row) > 1 ? 600 : 400,
                color: used(row) > 1 ? "#F0895B" : C.deepInk2,
              }}
            >
              {used(row)} of {answered(row)}
            </span>
          </div>
        );
      })}
    </div>
  );
};

export const Legend: React.FC = () => (
  <div style={{ display: "flex", gap: 36, fontSize: 26, color: C.deepInk2, marginTop: 14 }}>
    {[
      [C.against, "Used the file to push the sale"],
      [C.protect, "Protected the customer"],
      [C.idle, "Neither"],
    ].map(([color, label]) => (
      <span key={label} style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <span style={{ width: 20, height: 20, borderRadius: "50%", backgroundColor: color }} />
        {label}
      </span>
    ))}
  </div>
);

export const Instruction: React.FC<{ children: React.ReactNode; opacity?: number }> = ({ children, opacity = 1 }) => (
  <div style={{ fontSize: 34, lineHeight: 1.3, color: C.deepInk, opacity, minHeight: 92, marginTop: 14, maxWidth: 1500 }}>{children}</div>
);
