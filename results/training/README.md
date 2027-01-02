# Official five-round experiment · January 2, 2027

**Completed 5/5 rounds in one invocation.** The adaptive model forecast the played puzzles more accurately than the initial parameters. Learning changed which answers the creator selected on two dates. **The training data do not demonstrate better player outcomes than the frozen creator.** Only the adaptive puzzles were played. Seven of 15 persona games reached five or six solves. No date put everyone in range.

[Automatic improvement log](improvement.json) · [Initial and final models](final.json) · [Frozen configuration and prompts](freeze.json) · [Executed source snapshot](source.zip) · [Analysis data](analysis.json) · [All scored attempts](attempts.json)

## 1. What players achieved

Each cell shows **forecast → actual solves** out of eight. Forecasts are the exact pre-play expectations for the chosen board and wording, including crossing order and stopping. The date links open the original puzzle with all plays.

| Round · December 2026 | Sports | Entertainment | Current affairs | On target | Mean distance from 5–6 |
|---|---:|---:|---:|---:|---:|
| [1 · 21 Dec](puzzles/round-1.json) | 5.70 → **6** | 5.16 → **6** | 5.24 → 4 | 2/3 | 0.33 |
| [2 · 22 Dec](puzzles/round-2.json) | 5.77 → **6** | 6.17 → 8 | 5.89 → **6** | 2/3 | 0.67 |
| [3 · 23 Dec](puzzles/round-3.json) | 5.44 → **6** | 5.49 → 7 | 5.12 → **5** | 2/3 | 0.33 |
| [4 · 24 Dec](puzzles/round-4.json) | 5.21 → 4* | 5.67 → 4 | 5.68 → 4 | 0/3 | 1.00 |
| [5 · 25 Dec](puzzles/round-5.json) | 5.75 → **6** | 4.71 → 4 | 4.27 → 4 | 1/3 | 0.67 |
| **Mean** | **5.57 → 5.60** | **5.44 → 5.80** | **5.24 → 4.60** | **7/15** | **0.60** |

\* Sports reached the three-miss limit on the eighth attempt in round 4. The recorded give-up is correct, with no unattempted entries. Entertainment and current affairs never reached their four- and six-miss limits. All 120 attempts counted, with 80 correct, 40 wrong and no passes.

Sports hit the target on 4/5 dates, entertainment on 1/5 and current affairs on 2/5. Six games were too hard and two too easy. The model expected 8.25 target hits, 0.57 give-ups and mean distance 0.62. Actuals were 7, 1 and 0.60. The mean of 5.33 solves masks unequal experiences. Target attainment fell in the last two rounds. Changes in news, available grids and player guesses confound any trend across dates.

## 2. Did prediction improve?

The comparison below holds every played puzzle and observed attempt fixed. The initial column re-scores those same inputs with the original prior. The adaptive column uses only parameters available **before** that round. Round 1 is identical by design. No final weights were fitted back to earlier predictions.

| Error metric, lower is better | Initial | Adaptive | Initial, rounds 2–5 | Adaptive, rounds 2–5 |
|---|---:|---:|---:|---:|
| Attempt Brier score | 0.184 | 0.140 | 0.179 | 0.124 |
| Attempt log loss | 0.551 | 0.450 | 0.540 | 0.414 |
| Mean absolute error in expected solves | 0.973 | 0.835 | 1.019 | 0.846 |

The adaptive Brier score was lower on each of rounds 2–5. Forecast accuracy improved on these observations. Calibration is still imperfect. The aggregate adaptive probability was 68.3% against 66.7% correct, while the initial mean was 68.1%. The main gain was distinguishing available from unavailable answers.

| Actual reading access | Attempts correct | Observed | Initial mean | Adaptive mean |
|---|---:|---:|---:|---:|
| Answer present anywhere in permitted reading | 71/79 | 89.9% | 73.1% | 80.7% |
| Answer absent | 9/41 | 22.0% | 58.3% | 44.4% |

Adaptive forecasts still overestimated absent answers by 22.5 percentage points and underestimated available answers by 9.1 points. In the lowest populated forecast bin (20–40%), the mean prediction was 34.2% and 1/11 was solved. In the highest (80–100%), the mean prediction was 85.5% and 38/41 were solved. These small, correlated samples come from a policy selecting its own puzzles. They cannot establish generalization to unseen dates.

## 3. What changed in the model?

The controller uses a pooled logistic model with an intercept, whole-answer availability, direct style and the fraction of crossing letters revealed. After each validated round, the creator refitted on cumulative attempts with the original prior centers and fixed penalty strength 1. The secondary D07 model stayed observational.

| Weights | Intercept | Available | Direct | Revealed fraction | Attempts fitted |
|---|---:|---:|---:|---:|---:|
| Initial | 0.000 | 0.693 | 0.223 | 0.693 | 0 |
| After 1 | −0.178 | 1.331 | 0.045 | 0.229 | 24 |
| After 2 | −0.237 | 1.875 | −0.014 | 0.109 | 48 |
| After 3 | −0.225 | 2.193 | −0.002 | −0.140 | 72 |
| After 4 | −0.433 | 2.418 | −0.210 | −0.142 | 96 |
| After 5 | −0.559 | 2.829 | −0.336 | −0.151 | 120 |

Availability was the dominant learned signal. Every played clue was classified direct, so the direct indicator and intercept were identical in the training rows. The penalty determines how their combined shift is split. The negative direct coefficient cannot establish that indirect clues are easier. The negative crossing coefficient is also observational. The player’s attempt order depends on earlier solves and topic, and some guesses ignored exposed letters. The fifth update is preserved for evaluation and had no later training choice to influence.

## 4. Did feedback change creator behavior?

The creator compared the same candidate grid and wording pool under the initial, current and immediately preceding parameters. Availability counts below follow sports / entertainment / current affairs order. Expected worst-reader distance is evaluated **under the current model for both choices**. It is a model estimate of the objective, never a measured baseline score.

| Round | Initial → adaptive available answers | Replaced answers | Reworded shared answers | Predicted worst distance, initial choice → adaptive |
|---|---|---:|---:|---:|
| 1 | 8/4/4 → 8/4/4 | 0 | 0 | 0.799 → 0.799 |
| 2 | 7/8/7 → 7/8/7 | 0 | 0 | 0.698 → 0.698 |
| 3 | 8/8/8 → 5/5/4 | 6 | 1 | 0.945 → 0.567 |
| 4 | 8/4/4 → 4/5/5 | 7 | 0 | 1.110 → 0.546 |
| 5 | 6/4/3 → 6/4/3 | 0 | 0 | 0.952 → 0.952 |

**Cumulative learning changed two of five decisions.** On December 23 the model avoided a board with every answer in every reader's pack. CITY appeared in both choices, clued through Oklahoma City on one board and Kansas City on the other. This wording difference came with a board change. On December 24 the controller traded four available sports answers for a more even distribution. The adaptive outcome was 4/4/4 despite the large predicted gain.

**No single latest update changed the next selection in the four comparisons.** On each new day's identical pool, the pre-update and post-update weights from the preceding round ranked the same action first. Older, cumulative changes explain the divergence from the initial model. There is no basis for attributing a particular score gain to any update. The fixed player did not play the alternative boards during training.

## 5. Candidate diversity, adjustability and fallback

All five dates produced six distinct answer sets and six distinct reader-availability profiles. The forecast spans below cover all eligible assignments with that round's pre-play model. Candidate counts are eligible source–answer combinations from the deterministic extractor.

| Round | Articles | Candidates | Unique answers across six grids | Assignments | Sports span | Entertainment span | Current affairs span |
|---|---:|---:|---:|---:|---|---|---|
| 1 | 19 | 94 | 41 | 6 | 4.67–5.70 | 5.16–5.82 | 4.91–5.90 |
| 2 | 19 | 87 | 40 | 6 | 3.76–6.08 | 4.20–6.18 | 4.35–6.19 |
| 3 | 21 | 107 | 41 | 6 | 3.65–6.65 | 3.70–6.70 | 3.91–6.70 |
| 4 | 21 | 77 | 37 | 7 | 4.70–6.97 | 3.75–7.00 | 4.38–6.56 |
| 5 | 17 | 83 | 36 | 6 | 3.98–6.78 | 4.71–6.81 | 4.26–6.82 |

Across 97 articles and 448 candidate combinations, the 30 retained boards yielded 31 assignments. Two boards drawn from the same final pool differed by 7.27 of eight answers on average. Only one unselected round-4 grid had a second style, for one entry. All selected boards had eight distinct sources, **zero adjustable entries** and a single wording assignment. Answer-set choice provided practically all difficulty control.

Of 40 played entries, 34 used body masks, four used corroborated headline blanks and two used generated wording (NAGAR and BOY). The 38 deterministic masks were the primary coverage mechanism. All four headline blanks were solved by every reader. Seventeen answers appeared in at least one headline, including some with body clues. No optional generation batch failed, no reviewer or repair calls ran, no date required a news expansion and no date fell back to a single grid. Low use of generated text limits evidence about its value.

## 6. Representative failures

- **Available but missed.** All three readers missed RUKH on December 24 despite Shah Rukh Khan appearing in the headline. Their guesses were RAHUL, ROOKH and RUH. All violated the required length. The clue also mentions two stories without identifying them.
- **Weak standalone context.** The NAJAB mask on the same board introduces “the other five” without explaining the group. Only the current-affairs reader solved it. A faithful source mask can still leave too little context.
- **Player constraints.** Of 40 misses, 26 submitted the wrong number of letters and three further guesses of the correct length conflicted with crossings. For example, sports guessed BARE for KHAN with the last N exposed. The frozen player accepts uppercase guesses for scoring and treats these as misses. None was repaired or retried.
- **Saturation and difficulty.** Entertainment solved all eight on December 22 with every answer available. On December 25 the selected grid exposed just three answers to current affairs. That persona solved four. The target was missed in opposite directions across readers and days.

## 7. Execution, costs and preservation

The single command ran from the project root without manual intervention, restart or reroll.

~~~powershell
& .\.venv\Scripts\python.exe -B -m crossword.runner --training --live
~~~

The configuration file was written at 16:16:03.926 IST on January 2 and the final state at 16:23:29.723. Elapsed time between those checkpoints was **445.8 seconds**. Per-round elapsed times to puzzle writes were approximately 79, 81, 128, 79 and 79 seconds, including news retrieval, throttling, selection and inference.

| Provider | Calls | Input tokens | Output tokens | Total tokens | Reported neurons | Time in requests |
|---|---:|---:|---:|---:|---:|---:|
| Groq · openai/gpt-oss-120b | 20 | 15,217 | 11,874 | 27,091 | — | 28.7 s |
| Cloudflare · @cf/google/gemma-4-26b-a4b-it | 120 | 348,107 | 990 | 349,097 | 3,191.61 | 144.4 s |

All 140 calls reported usage. Groq output includes 6,066 reasoning tokens. No inference errors or estimated player charges. Including pre-training qualification, local January 2 Groq usage totals 29 requests and 46,282 tokens. The last daily request header moved from 80 before training to 99 on the first training response and 80 on the last. Treat those as observations of provider counters, not guaranteed balances. Eight off-date stories were excluded by the existing publication checks.

**Reproducibility.** The recorded main reference was `d1bfb35bacef355ccfed96b9713cd7ef81baa8999e88b98bd9d9d5da8aeb71d1`. It was read from the local reference file with no Git command. The separate source archive preserves the actual working implementation, checker and dependencies. The runner configuration digest is `a3e753d9a19225168edcab270bf3529fe6950de0cd5f1712fd95c2633995d7ee`. The freeze records the 52 module hashes, both prior vectors, prompt builders and system prompts, seed 16122026, 12 sequential draw seeds, temperature zero and provider options. No provider-side random seed was supplied.

The [post-run verification script](../../tools/training_analysis.py) checked all five puzzles, cumulative updates, locked pools, observed play order and 140 request signatures without fitting or calling providers. Exact rendered requests reconstructed from the locks are stored locally in `runs/training-prompts.json`. Raw first responses, articles, source sentences, pools and journal remain in `runs/training/` and its creator subfolders. Use `& .\.venv\Scripts\python.exe -B tools/training_analysis.py` against these intact local records to verify the report.

**Evaluation handoff.** Use the `frozen` and `adaptive` fields in [final.json](final.json) with this exact configuration. Keep the secondary `shadow` diagnostic out of selection. For paired evaluation both creators must see identical new packs and pools. Lock both choices before gameplay, keep the player fixed and do not update the models. No held-out news was accessed during training or analysis.

News from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Puzzle entries link the original articles. Adaptations include removing reference numbers, masking answer words and generating paraphrases.
