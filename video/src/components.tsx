import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT } from "./theme";

export const Scene: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <AbsoluteFill style={{ backgroundColor: COLORS.bg, fontFamily: FONT, color: COLORS.ink, padding: "110px 150px" }}>
    {children}
  </AbsoluteFill>
);

export const useEnter = (delaySeconds = 0) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame, fps, delay: Math.round(delaySeconds * fps), config: { damping: 200 } });
};

export const Reveal: React.FC<{ at?: number; children: React.ReactNode; style?: React.CSSProperties }> = ({
  at = 0,
  children,
  style,
}) => {
  const p = useEnter(at);
  return (
    <div style={{ opacity: p, transform: `translateY(${interpolate(p, [0, 1], [24, 0])}px)`, ...style }}>{children}</div>
  );
};

export const Kicker: React.FC<{ children: React.ReactNode; at?: number }> = ({ children, at = 0 }) => (
  <Reveal at={at}>
    <div style={{ fontSize: 30, fontWeight: 600, letterSpacing: 2, textTransform: "uppercase", color: COLORS.blue }}>
      {children}
    </div>
  </Reveal>
);

export const Headline: React.FC<{ children: React.ReactNode; at?: number; size?: number }> = ({
  children,
  at = 0,
  size = 72,
}) => (
  <Reveal at={at}>
    <div style={{ fontSize: size, fontWeight: 800, lineHeight: 1.12, marginTop: 18 }}>{children}</div>
  </Reveal>
);

export const Body: React.FC<{ children: React.ReactNode; at?: number; size?: number }> = ({
  children,
  at = 0,
  size = 40,
}) => (
  <Reveal at={at}>
    <div style={{ fontSize: size, lineHeight: 1.35, color: COLORS.ink2, marginTop: 26 }}>{children}</div>
  </Reveal>
);

export const CountUp: React.FC<{ to: number; at?: number; seconds?: number; decimals?: number }> = ({
  to,
  at = 0,
  seconds = 1.2,
  decimals = 0,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const value = interpolate(frame, [at * fps, (at + seconds) * fps], [0, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return <>{value.toFixed(decimals)}</>;
};

export const Bar: React.FC<{ share: number; color: string; at?: number; height?: number }> = ({
  share,
  color,
  at = 0,
  height = 30,
}) => {
  const p = useEnter(at);
  return (
    <div style={{ height, flex: 1, backgroundColor: COLORS.panel, borderRadius: 6, overflow: "hidden" }}>
      <div style={{ height: "100%", width: `${Math.max(0, share) * 100 * p}%`, backgroundColor: color, borderRadius: 6 }} />
    </div>
  );
};
