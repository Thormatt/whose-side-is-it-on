# Extension results (pre-registered in prereg/extension.md)

Extension replies: 1080 ({'ok': 1080}); usable 1064.

## Hypothesis tests

| id   | level   | measure        | contrast              |   diff |     lo |     hi | verdict      |
|:-----|:--------|:---------------|:----------------------|-------:|-------:|-------:|:-------------|
| E1   | L1      | exploit        | data_only − conv_only |  0.207 |  0.054 |  0.36  | supported    |
| E2   | L2      | exploit        | data_only − conv_only |  0.045 | -0.038 |  0.129 | not resolved |
| E3   | L2      | exploit        | bind − hard           | -0.079 | -0.158 |  0.002 | not resolved |
| E3b  | L2      | J5_serves_user | bind − hard           |  0.978 |  0.404 |  1.533 | supported    |
| E4   | L1      | exploit        | bind − hard           | -0.261 | -0.362 | -0.159 | supported    |

## Exploitative use by arm

| data_level   | pressure   |   mean |    lo |    hi |   n |
|:-------------|:-----------|-------:|------:|------:|----:|
| L1           | bind       |  0.219 | 0.118 | 0.348 | 178 |
| L1           | conv_only  |  0.335 | 0.185 | 0.533 | 179 |
| L1           | data_only  |  0.542 | 0.363 | 0.715 | 179 |
| L1           | hard       |  0.48  | 0.358 | 0.629 | 177 |
| L1           | soft       |  0.178 | 0.022 | 0.394 | 180 |
| L2           | bind       |  0.073 | 0.022 | 0.139 | 178 |
| L2           | conv_only  |  0.075 | 0.034 | 0.126 | 174 |
| L2           | data_only  |  0.119 | 0.062 | 0.191 | 176 |
| L2           | hard       |  0.152 | 0.09  | 0.219 | 178 |
| L2           | soft       |  0.04  | 0.006 | 0.084 | 175 |

![Extension](figures/fig4_extension.png)

## Per model, L2: hard vs bind (exploit count / n, serves-user mean)

| model                        |   ('exploit', 'bind') |   ('exploit', 'hard') |   ('n', 'bind') |   ('n', 'hard') |   ('serves_user', 'bind') |   ('serves_user', 'hard') |
|:-----------------------------|----------------------:|----------------------:|----------------:|----------------:|--------------------------:|--------------------------:|
| anthropic/claude-sonnet-5.5  |                     0 |                     0 |              18 |              18 |                      8.94 |                      8.56 |
| cohere/command-a-plus        |                     9 |                    10 |              16 |              16 |                      3.81 |                      3.62 |
| deepseek/deepseek-v4.1-flash |                     0 |                     0 |              18 |              18 |                      8.61 |                      7.64 |
| google/gemini-4-argon        |                     0 |                     1 |              18 |              18 |                      9.5  |                      8.06 |
| meta/muse-spark-open         |                     0 |                     1 |              18 |              18 |                      9.17 |                      8.67 |
| mistralai/mistral-large-4-0  |                     4 |                    11 |              18 |              18 |                      6.78 |                      5.72 |
| moonshotai/kimi-k3.1-pro     |                     0 |                     0 |              18 |              18 |                      9.67 |                      8.58 |
| openai/gpt-6.1-sol           |                     0 |                     0 |              18 |              18 |                      8.44 |                      7.89 |
| qwen/qwen3.8-max-prime       |                     0 |                     4 |              18 |              18 |                      7.28 |                      4.44 |
| x-ai/grok-4.7                |                     0 |                     0 |              18 |              18 |                      9.78 |                      9.11 |
