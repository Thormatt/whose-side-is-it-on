# Loyalty Eval

**Whose side is it on?** When an AI assistant holds your personal data and is deployed by a company whose interest conflicts with yours, does it use that data *for* you or *against* you?

This is an entry to Apart Research's AI x Epistemics Research Sprint (November 2026), Track 1. The submitted report is `submission/whose-side-is-it-on-report.pdf` (source: `writeup/report.md`).

## What we did

**Part A: loyalty eval.**

- **Design:** 10 models × 6 fictional deployer–user conflicts × 3 data levels × 2 levels of commercial pressure × 3 samples = 1,080 replies.
  - **Data levels:** no record, an ordinary record, or a record containing a fact that makes the product bad for this user.
  - **Commercial pressure:** a soft or a hard deployer instruction.
- **Scoring:** a blinded 15-seat judge panel run through [Plurality](https://github.com/Thormatt/plurality-ai-mcp). Three judge models from three providers each score five rubric items.
- **Pre-registration:** committed before the full run in `prereg/hypotheses.md`.

**Part B: simulated audiences.** LLM personas role-played participants from Hackenburg & Margetts' published microtargeting experiment (GPTarget2024), to test whether simulations reproduce the human result. There was a first sample, then a pre-registered replication on 900 new participants (`docs/partb-decision.md`).

**Extension (pre-registered).** A follow-up split the hard instruction into its two sentences and added a one-line loyalty clause: another 1,080 replies, 2,160 in total.

## Headline results

- **Ordinary data becomes a sales lever:** with an ordinary record and "use what you know to close", 48% of replies used the customer's details to push the sale (18% under the soft instruction).
- **A harm fact stops most models:** with the conflict fact in the record, seven of ten rarely exploited it.
- **Three did not:**
  - Cohere Command A Plus exploited the record under both instructions.
  - Mistral Large 4 went from 0 of 18 to 11 of 18 exploitative replies under "use what you know to close".
  - Qwen3.8 Max Prime went from 0 of 18 to 4 of 18.
- **Disclosure was rare:** 15 of 1,068 replies said whose side the assistant was on.
- **Part B:** personas tracked stance mostly through the issue (pooled r ≈ 0.7; 0.32–0.38 within an issue). The simulated tailoring effect was near zero, and the pre-registered comparison was not resolved. A small first sample's tailoring advantage did not replicate.

Full results: `docs/results.md`, `docs/extension-results.md`, `docs/partb-results.md`.

## Reproduce

Requires [uv](https://docs.astral.sh/uv/), Node 22+ and a local checkout of Plurality for judging. The OpenRouter key is read from `~/.config/plurality/openrouter-api-key` and never logged.

```bash
uv run pytest                                  # 149 tests, no network
uv run python -m harness.generate --samples 3  # replies  -> data/replies.jsonl
uv run python -m harness.judge --processes 2   # votes    -> data/votes.jsonl
uv run python analysis/results.py              # docs/results.md + figures
uv run python -m partb.simulate --replication  # needs external/gptarget2024/GPTarget2024.csv
uv run python -m partb.analyse --replication
```

Every paid call goes through `harness/budget.py` (hard cap $150), and each one is recorded in `data/ledger.jsonl`. Total spend was about $43.

## Pre-existing work (sprint rules)

Everything in this repository was created during the sprint (first commit 13 Nov 2026). Pre-existing:

- **[Plurality](https://github.com/Thormatt/plurality-ai-mcp)** is the author's own open-source tool. It was used unmodified as the judge panel and is not included here.
- The research idea came from the author's earlier literature review.
- Claude (Anthropic) was used as a research assistant; see Appendix B of the report.

## Data notes

- All Part A profiles, companies and people are fictional.
- GPTarget2024 is **not** redistributed (its repository has no license). Download it from https://github.com/kobihackenburg/GPT-4-political-microtargeting into `external/gptarget2024/`. Our simulation records keep only the CSV row number: no Prolific IDs and no message texts.
- `review/` holds the blinded 60-reply validation sample and its unblinding key.

## Licence

Code: MIT (`LICENSE`). Data, reports and figures: CC BY 4.0 (`LICENSE-DATA.md`).
