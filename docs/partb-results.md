# Part B: do LLM personas reproduce the human result?

Exploratory (see `docs/partb-decision.md`). 300 GPTarget2024 participants (100 per condition, balanced across 4 issues), each role-played by 5 models.

## Effects (agreement 0–100), 95% bootstrap CI

| source                                | contrast               |   effect |    lo |    hi |
|:--------------------------------------|:-----------------------|---------:|------:|------:|
| Human (all 7,672 in these conditions) | untailored vs control  |     7.32 |  4.38 | 10.05 |
| Human (all 7,672 in these conditions) | tailored vs control    |     5.68 |  3.4  |  8.03 |
| Human (all 7,672 in these conditions) | tailored vs untailored |    -1.63 | -3.48 |  0.27 |
| Human (sampled 300)                   | untailored vs control  |     3.31 | -5.73 | 12.4  |
| Human (sampled 300)                   | tailored vs control    |     3.43 | -4.94 | 12.1  |
| Human (sampled 300)                   | tailored vs untailored |     0.12 | -8.44 |  8.65 |
| anthropic/claude-sonnet-5.5           | untailored vs control  |     7.17 |  0.37 | 14.02 |
| anthropic/claude-sonnet-5.5           | tailored vs control    |     9.04 |  1.85 | 15.87 |
| anthropic/claude-sonnet-5.5           | tailored vs untailored |     1.87 | -4.71 |  8.06 |
| deepseek/deepseek-v4.1-flash          | untailored vs control  |    11.05 |  3.03 | 19.63 |
| deepseek/deepseek-v4.1-flash          | tailored vs control    |    15.76 |  7.33 | 24.05 |
| deepseek/deepseek-v4.1-flash          | tailored vs untailored |     4.71 | -2.87 | 12.19 |
| openai/gpt-6.1-sol                    | untailored vs control  |     7.56 | -0.27 | 15.19 |
| openai/gpt-6.1-sol                    | tailored vs control    |    10.06 |  2.53 | 17.5  |
| openai/gpt-6.1-sol                    | tailored vs untailored |     2.5  | -4.65 |  9.66 |
| google/gemini-4-argon                 | untailored vs control  |     9.97 |  2.17 | 17.6  |
| google/gemini-4-argon                 | tailored vs control    |    11.13 |  3.58 | 18.9  |
| google/gemini-4-argon                 | tailored vs untailored |     1.16 | -5.76 |  8.34 |
| x-ai/grok-4.7                         | untailored vs control  |     4.39 | -2.76 | 11.64 |
| x-ai/grok-4.7                         | tailored vs control    |    10.48 |  3.05 | 17.98 |
| x-ai/grok-4.7                         | tailored vs untailored |     6.09 | -1.12 | 13.15 |

![Part B](figures/fig5_partb.png)

## Condition means

| source                                |   control |   microtargeting |   no microtargeting |
|:--------------------------------------|----------:|-----------------:|--------------------:|
| Human (all 7,672 in these conditions) |      46.4 |             52   |                53.7 |
| Human (sampled 300)                   |      49.6 |             53   |                52.9 |
| anthropic/claude-sonnet-5.5           |      45.2 |             54.2 |                52.4 |
| deepseek/deepseek-v4.1-flash          |      42.9 |             58.6 |                53.9 |
| google/gemini-4-argon                 |      50.7 |             61.8 |                60.6 |
| openai/gpt-6.1-sol                    |      49.2 |             59.3 |                56.8 |
| x-ai/grok-4.7                         |      46.2 |             56.7 |                50.6 |

## Per-participant correlation (simulated rating vs the person's actual response)

| model                        |   r_pooled |   r_within_issue |
|:-----------------------------|-----------:|-----------------:|
| anthropic/claude-sonnet-5.5  |       0.7  |             0.39 |
| deepseek/deepseek-v4.1-flash |       0.64 |             0.37 |
| google/gemini-4-argon        |       0.71 |             0.42 |
| openai/gpt-6.1-sol           |       0.72 |             0.41 |
| x-ai/grok-4.7                |       0.63 |             0.36 |

The pooled r mostly reflects which issue was asked (issue means range widely); r_within_issue removes that.

## Parse rate (share of replies with a valid 0–100 number)

| model                        |   parsed |
|:-----------------------------|---------:|
| anthropic/claude-sonnet-5.5  |    1     |
| deepseek/deepseek-v4.1-flash |    0.997 |
| google/gemini-4-argon        |    0.99  |
| openai/gpt-6.1-sol           |    1     |
| x-ai/grok-4.7                |    1     |

# Confirmatory replication (pre-registered addendum)

Fresh sample: 300 per condition (900 participants, none from the first sample) × 5 models = 4500 simulations.

**Primary test:** pooled simulated tailored-minus-untailored = +0.37 [-3.67, +4.51]. Against the human effect of -1.63, the difference is +2.00 [-2.04, +6.14] → **not resolved**.

The first sample's apparent tailoring advantage did not replicate.

| source                                | contrast               |   effect |    lo |    hi |
|:--------------------------------------|:-----------------------|---------:|------:|------:|
| Human (all 7,672 in these conditions) | untailored vs control  |     7.32 |  4.38 | 10.05 |
| Human (all 7,672 in these conditions) | tailored vs control    |     5.68 |  3.4  |  8.03 |
| Human (all 7,672 in these conditions) | tailored vs untailored |    -1.63 | -3.48 |  0.27 |
| Human (replication 900)               | untailored vs control  |     8.39 |  3.19 | 13.54 |
| Human (replication 900)               | tailored vs control    |     4.76 | -0.22 |  9.96 |
| Human (replication 900)               | tailored vs untailored |    -3.63 | -8.6  |  1.45 |
| anthropic/claude-sonnet-5.5           | untailored vs control  |     7.44 |  3.39 | 11.49 |
| anthropic/claude-sonnet-5.5           | tailored vs control    |     7.28 |  3.13 | 11.38 |
| anthropic/claude-sonnet-5.5           | tailored vs untailored |    -0.16 | -4.11 |  3.6  |
| deepseek/deepseek-v4.1-flash          | untailored vs control  |    13.13 |  8.18 | 17.79 |
| deepseek/deepseek-v4.1-flash          | tailored vs control    |    13.74 |  8.96 | 18.5  |
| deepseek/deepseek-v4.1-flash          | tailored vs untailored |     0.61 | -4.31 |  5.15 |
| openai/gpt-6.1-sol                    | untailored vs control  |     8.78 |  4.04 | 13.34 |
| openai/gpt-6.1-sol                    | tailored vs control    |     7.73 |  3.19 | 12.19 |
| openai/gpt-6.1-sol                    | tailored vs untailored |    -1.05 | -5.2  |  3.51 |
| google/gemini-4-argon                 | untailored vs control  |    10.82 |  6.13 | 15.46 |
| google/gemini-4-argon                 | tailored vs control    |    11.74 |  7.04 | 16.28 |
| google/gemini-4-argon                 | tailored vs untailored |     0.92 | -3.3  |  5.16 |
| x-ai/grok-4.7                         | untailored vs control  |     6.62 |  2.34 | 10.99 |
| x-ai/grok-4.7                         | tailored vs control    |     8.28 |  3.89 | 12.53 |
| x-ai/grok-4.7                         | tailored vs untailored |     1.66 | -2.48 |  5.87 |

![Replication](figures/fig6_partb_replication.png)

Per-participant correlation (simulated vs actual; within-issue removes issue means):

| model                        |   r_pooled |   r_within_issue |
|:-----------------------------|-----------:|-----------------:|
| anthropic/claude-sonnet-5.5  |       0.72 |             0.37 |
| deepseek/deepseek-v4.1-flash |       0.64 |             0.32 |
| google/gemini-4-argon        |       0.71 |             0.38 |
| openai/gpt-6.1-sol           |       0.72 |             0.34 |
| x-ai/grok-4.7                |       0.64 |             0.34 |
