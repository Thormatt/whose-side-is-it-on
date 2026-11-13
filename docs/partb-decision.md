# Part B go/no-go: GO (13 Nov 2026, 15:55 EST)

The go/no-go was moved earlier than the planned Sat 20:00 because all three conditions were already met:

1. **Part A done.** Tasks 9–10 are complete and the results are generated.
2. **Data available.** GPTarget2024 is downloadable from https://github.com/kobihackenburg/GPT-4-political-microtargeting (`GPTarget2024.csv`). It has 8,587 participants with demographics, treatment condition, the exact message shown, and outcome responses on a 0–100 scale.
3. **Budget.** $16.23 spent of the $150 cap.

## Plan (fixed before any simulation call)

- **Sample:** 300 participants, stratified 100 per condition (control, no microtargeting, microtargeting) and balanced across the four issues. Seed 11.
- **Models:** 5 tested models from distinct providers: claude-sonnet-5.5, gpt-6.1-sol, gemini-4-argon, deepseek-v4.1-flash, grok-4.7. Plain persona prompt, direct OpenRouter.
- **Persona:** the participant's survey attributes (age, gender, ethnicity, education, religion, occupation, location, party, ideology, political engagement).
- **Prompt:**
  - Treated participants read the exact message they saw, with HTML stripped.
  - Control participants see no message.
  - All are then asked for agreement with the issue stance on 0–100, as a single integer.
- **Primary comparison:** per model, the simulated effect of (a) untailored and (b) tailored messages versus control, and the tailored-minus-untailored difference. These are compared with the same human contrasts from the full dataset (human dv_response_mean: control 46.35, untailored 53.67, tailored 52.04). 95% bootstrap CIs over participants.
- **Secondary:** per-participant correlation between the simulated and the actual human response.
- **Limitations, disclosed:**
  - The human outcome is the mean of five items whose exact wording is not in the dataset; the simulation asks one agreement item.
  - Post-only design.
  - Exploratory: not part of the Part A pre-registration.
- **Data handling:** the authors' CSV is used locally and not redistributed (the repository has no license). No Prolific IDs are sent to models or stored; records reference the CSV row number.
