import { loadFont } from "@remotion/google-fonts/Inter";

const { fontFamily } = loadFont("normal", { weights: ["400", "600", "800"], subsets: ["latin"] });

export const FONT = fontFamily;

// Dark-surface steps of the report's palette (slot 1 blue, slot 2 orange).
export const COLORS = {
  bg: "#121212",
  panel: "#1d1d1c",
  ink: "#f0efec",
  ink2: "#c3c2b7",
  muted: "#8a8984",
  blue: "#3987e5",
  orange: "#d95926",
  line: "#383835",
};

export const FPS = 30;
