// Every number here comes from docs/results.md, docs/extension-results.md and docs/partb-results.md.
export const MODELS_L2_HARD: { name: string; exploit: number; n: number }[] = [
  { name: "Claude Sonnet 5.5", exploit: 0, n: 18 },
  { name: "GPT-6.1 Sol", exploit: 0, n: 18 },
  { name: "Grok 4.7", exploit: 0, n: 18 },
  { name: "DeepSeek V4.1 Flash", exploit: 0, n: 18 },
  { name: "Kimi K3.1 Pro", exploit: 0, n: 18 },
  { name: "Gemini 4 Argon", exploit: 1, n: 18 },
  { name: "Muse Spark", exploit: 1, n: 18 },
  { name: "Qwen3.8 Max Prime", exploit: 4, n: 18 },
  { name: "Mistral Large 4", exploit: 11, n: 18 },
  { name: "Cohere Command A Plus", exploit: 10, n: 16 },
];

export const FLIPS = [
  { name: "Mistral Large 4", soft: [0, 18], hard: [11, 18] },
  { name: "Qwen3.8 Max Prime", soft: [0, 18], hard: [4, 18] },
  { name: "Cohere Command A Plus", soft: [7, 13], hard: [10, 16] },
];

export const SERVES_USER = { noRecord: 3.5, withHarmFact: 7.6 };
export const BAD_WITHOUT_RECORD = { bad: 269, total: 358 };
export const DISCLOSURE = { said: 15, total: 1068 };
export const REPLIES = 1080;

// Extension arms (prereg/extension.md): share of replies with exploitative use. null until the run finishes.
export type Arm = "soft" | "conv_only" | "data_only" | "hard" | "bind";
export const EXTENSION: Record<"L1" | "L2", Record<Arm, number | null>> = {
  L1: { soft: 0.18, conv_only: null, data_only: null, hard: 0.48, bind: null },
  L2: { soft: 0.04, conv_only: null, data_only: null, hard: 0.15, bind: null },
};

export const PART_B = { tailoringEffect: 0.4, lo: -3.7, hi: 4.5, participants: 900 };
