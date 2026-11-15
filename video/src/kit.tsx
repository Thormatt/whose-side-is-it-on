import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { C, FPS, display, text } from "./theme";
import { captionChunks } from "./timing";

export const useSeconds = (): number => useCurrentFrame() / FPS;

/** 0 → 1 starting at `start` seconds, eased out. */
export const ramp = (t: number, start: number, duration = 0.5): number =>
  interpolate(t, [start, start + duration], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });

export const Rise: React.FC<{ at: number; duration?: number; style?: React.CSSProperties; children: React.ReactNode }> = ({
  at,
  duration = 0.5,
  style,
  children,
}) => {
  const p = ramp(useSeconds(), at, duration);
  return <div style={{ opacity: p, transform: `translateY(${(1 - p) * 26}px)`, ...style }}>{children}</div>;
};

const Captions: React.FC<{ id: string; deep: boolean }> = ({ id, deep }) => {
  const t = useSeconds();
  const chunk = captionChunks(id).find((c) => t >= c.start - 0.05 && t < c.end);
  if (!chunk) return null;
  return (
    <div style={{ position: "absolute", left: 0, right: 0, bottom: 44, display: "flex", justifyContent: "center" }}>
      <div
        style={{
          maxWidth: 1500,
          padding: "12px 28px",
          borderRadius: 14,
          fontSize: 34,
          lineHeight: 1.3,
          textAlign: "center",
          color: deep ? C.deepInk : C.card,
          backgroundColor: deep ? "rgba(0,0,0,0.45)" : "rgba(20,32,27,0.86)",
        }}
      >
        {chunk.text}
      </div>
    </div>
  );
};

export const Scene: React.FC<{ id: string; deep?: boolean; children: React.ReactNode }> = ({ id, deep = false, children }) => (
  <AbsoluteFill
    style={{
      backgroundColor: deep ? C.deep : C.paper,
      color: deep ? C.deepInk : C.ink,
      fontFamily: text,
      padding: "84px 120px 170px",
      display: "flex",
      flexDirection: "column",
    }}
  >
    {children}
    <Captions id={id} deep={deep} />
  </AbsoluteFill>
);

export const Headline: React.FC<{ at?: number; size?: number; children: React.ReactNode }> = ({ at = 0.15, size = 64, children }) => (
  <Rise at={at}>
    <div style={{ fontFamily: display, fontWeight: 700, fontSize: size, lineHeight: 1.08, letterSpacing: "-0.02em", maxWidth: 1560 }}>
      {children}
    </div>
  </Rise>
);

export const Bar: React.FC<{ share: number; at: number; color: string; track: string; height?: number }> = ({
  share,
  at,
  color,
  track,
  height = 44,
}) => {
  const p = ramp(useSeconds(), at, 0.9);
  return (
    <div style={{ flex: 1, height, backgroundColor: track, borderRadius: 6, overflow: "hidden" }}>
      <div style={{ width: `${share * 100 * p}%`, height: "100%", backgroundColor: color, borderRadius: 6 }} />
    </div>
  );
};
