# Batch 4 review · Offline recovery and ranking audit

**January 1, 2027. Keep unattended training blocked.** A masked source sentence could supply all three missing entries on the audited layouts. The live reviewer had approved something for each one, so an automatic fallback triggered only by empty entries would have supplied zero. Neither layout has eight adjustable pairs. No policy, weights, earlier decision or qualification threshold changed.

[Recovery totals](recovery.json) · [Candidate-level trace](proposals.json) · [Source judgments](source_review.csv) · [Model and referee checks](ranking.json) · [All assignments](assignments.csv) · [Sensitivity](sensitivity.csv) · [January 2 readiness](readiness.md)

## How many entries can be recovered?

There are **six confirmed recoveries among eight candidate records previously left with zero usable clues**. They include three of five casing-recovery failures and all three holes in the two fresh layouts. KANT already had usable wording elsewhere. Excluding that duplicate leaves six of seven distinct empty source–answer combinations. RUNS occurs in two different articles.

The earlier pair decisions describe a different denominator. Across the 27 rejected Batch 2 pairs and 20 rejected Batch 4a pairs, 28 records yielded a fair standalone mask. After deduplication this is 26 of 43 source–answer combinations. Pair rejection alone cannot establish that both existing clues were bad.

| Archived group | Records examined | Masks proposed | Source-approved masks | Entries known empty before → recovered |
|---|---:|---:|---:|---|
| B2 rejected pairs | 27 | 21 | 17 | Individual labels unavailable |
| B2 retained structural rejection | 1 | 1 | 0 | Individual labels unavailable |
| B4a rejected pairs | 20 | 16 | 11 | Individual labels unavailable |
| B4a other structural failures with valid word shape | 8 | 3 | 2 | Individual labels unavailable |
| Casing recovery with fewer than two valid clues | 16 | 12 | 8 | 5 → 3 |
| Fresh 1 with fewer than two valid clues | 4 | 4 | 4 | 2 → 2 |
| Fresh 2 with fewer than two valid clues | 5 | 4 | 4 | 1 → 1 |

Fourteen B2 structural exclusions have no surviving object and five B4a items violate the single-word length or form requirement. No missing text was reconstructed. The 81 examined records collapse to **67 distinct source–answer combinations**. Eighteen emitted nothing. Of 49 proposals, 39 passed source review across 16 stories, seven lacked context and three were ambiguous. Eleven of the 39 already have at least one approved generated clue somewhere in the archive. The remaining 28 comprise six confirmed empty recoveries and 22 options with uncertain prior individual coverage. Counts across groups overlap.

### Deterministic procedure and safeguards

The [offline implementation](../../crossword/mask_audit.py) uses the existing 29 verified-date development articles only. It scans local source sentences in order for one 3–9 letter answer and emits at most one proposal per source and answer. It never requests a repair or retries a failed semantic judgment. Every accepted proposal round-trips to the exact source slice using the recorded answer spelling. Masking is the only textual transformation. This verifies the report's wording, without external corroboration of the underlying event.

The screen excludes repeated answers, partial tokens, self-leakage after punctuation removal, obvious singular leakage, fragments, selected dangling references, list slots and weakly anchored sentences. The exploratory readability limits are 7–30 whitespace-separated words, at most 200 characters and up to three commas. It checks that the four surrounding tokens have no alternative fill in the entire cached day. A single four-underscore marker denotes the blank irrespective of word length. No player saw this convention.

These checks still passed 10 unsuitable proposals. For example, several sports could complete a statement that a sport also returns. An unnamed trailer failed to identify a visiting actor. The separate [source review](source_review.csv) checked readability, event specificity, support and alternative answers **after** fixing the first proposal. Its IDs identify the first seven characters of each recorded signature. This is one assistant assessment, without independent human adjudication. These labels support a retrospective estimate only.

A stricter exploratory check requires the missing word and an immediately adjacent content word or number in the same order in the headline. **10 of 49 proposals passed this check and all 10 passed source inspection.** It kept four of the eight empty records, including all three fresh holes, and discarded 29 other fair masks. It was devised after inspecting these examples. A headline and article share a publisher, and this result cannot establish future precision.

### What happens on the two existing grids?

Keep every source-approved generated clue. Use a mask only where neither generated clue survived. A mask remains fixed. It supplies no validated direct–indirect contrast, even if another generated direct clue could be paraphrased. No existing clues were relabelled.

| Metric | Fresh 1 | Fresh 2 |
|---|---:|---:|
| Usable entries before / after | 6 / 8 | 7 / 8 |
| Generated-only singletons | 2 | 4 |
| Fallback entries | KHAN, RUNS | AFRICA |
| Adjustable / fixed after | 4 / 4 | 3 / 5 |
| Assignments passing the supplied layout checker | 16 | 8 |
| Assignments also avoiding other answers as whole words | 4 | 4 |
| Original eight-pair gate | Fail | Fail |

The unchanged boards use eight distinct sources each, eight distinct answers and at least two entries per main topic. All 24 combinations passed the original checker with empty in-memory play fixtures. This tests layout and clue self-leakage only. Other answers appear in existing generated direct clues for TRAILER and FINAL on grid 1 and SQUAD on grid 2. The extra whole-word cross-entry check removes those choices, leaving two adjustable entries per grid. This stricter sensitivity check has no effect on the archived grids or official rules.

The three proposed replacements are verbatim apart from the blank.

| Answer | Source-derived fallback |
|---|---|
| [KHAN](https://allindia.news/news/shah-rukh-khan-film-king-passes-1-million-in-overseas-advance-bookings/) | Advance bookings for Shah Rukh ____'s film King in international markets have crossed the $1 million mark, according to reports. |
| [RUNS](https://allindia.news/news/rohits-179-helps-india-beat-sri-lanka-by-96-runs-and-level/) | India beat Sri Lanka by 96 ____ in the second ODI in Bengaluru on Wednesday, 16 December 2026. |
| [AFRICA](https://allindia.news/news/south-africa-host-england-in-first-test-as-fleming-begins-england-role/) | ESPNcricinfo and ESPN report that South ____ have a run of 17 wins in 19 matches. |

The surname position resolves RUKH versus KHAN. A cricket win by 96 asks for the unit when the number is already present. South fixes the required part of the team name. The [source URLs and evidence offsets](proposals.json) accompany every proposal. Reports are from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

**Difficulty risk.** Under a diagnostic pack of the eight selected stories per layout, all three answers appear in every reader's permitted headlines. In-topic content overlap with the supporting sentence is 100% by construction. Off-topic overlap with the source title is 53%, 42% and 11% respectively. None of this measures actual guess accuracy. The masks concentrate easy-looking headline completions, may reduce crossing dependence and leave fewer opportunities to distinguish wording. The exposure calculation uses the direct flag as a descriptive proxy only. No masked clue entered scoring, model fitting or gameplay.

## Why did the optimiser choose all direct?

The original IDDDIIID assignment yielded **7, 6, 7** in sports, entertainment and current affairs order. With the original attempt states held fixed, both models expected around five solves each. They were designed with neutral starting odds and never fitted to these development results. The optimiser therefore tried to reduce predicted shortfalls.

Each objective cell below gives **worst expected distance / mean expected distance / mean target-hit probability**. Smaller distances and higher hit probability are preferred, in that order. Distance for score s is max(5−s, 0, s−6). Computing distance only at the mean score would hide both tails.

| Assignment | Source | Expected or observed reader scores | Objective |
|---|---|---|---|
| All direct, selected by both | Observed fixed | 6 / 6 / 7 | 1 / 0.333 / 0.667 |
| | Availability fixed | 5.58 / 5.39 / 5.72 | 0.581 / 0.574 / 0.553 |
| | D07 fixed | 5.22 / 5.32 / 5.21 | 0.625 / 0.614 / 0.543 |
| | Availability sequential | 5.29 / 5.36 / 5.69 | 0.857 / 0.701 / 0.533 |
| | D07 sequential | 4.83 / 5.28 / 5.16 | 1.006 / 0.779 / 0.519 |
| All indirect | Observed fixed | 6 / 6 / 6 | 0 / 0 / 1 |
| | Availability fixed | 5.19 / 5.00 / 5.35 | 0.674 / 0.630 / 0.538 |
| | D07 fixed | 4.80 / 4.92 / 4.80 | 0.762 / 0.741 / 0.496 |
| | Availability sequential | 4.79 / 4.93 / 5.31 | 1.022 / 0.806 / 0.515 |
| | D07 sequential | 4.29 / 4.85 / 4.73 | 1.264 / 0.961 / 0.470 |
| Original balanced IDDDIIID | Observed fixed | 7 / 6 / 7 | 1 / 0.667 / 0.333 |
| | Availability fixed | 5.39 / 5.19 / 5.53 | 0.616 / 0.590 / 0.552 |
| | D07 fixed | 5.01 / 5.12 / 5.00 | 0.681 / 0.666 / 0.525 |
| | Availability sequential | 5.03 / 5.14 / 5.49 | 0.940 / 0.744 / 0.529 |
| | D07 sequential | 4.54 / 5.07 / 4.94 | 1.144 / 0.863 / 0.498 |

Fixed predictions convolve eight independent conditional Bernoulli probabilities per reader using the saved patterns. They never change attempt order, reveals or stopping. Sequential predictions recalculate exposure and stopping on each branch. Only the original assignment has a recorded complete trajectory. All other observed scores recombine matched guesses, including the optimistic all-indirect result.

Sports drives the sequential worst distance in all six model comparisons above. With availability, changing all indirect to all direct reduces the expected penalty for scoring below five from 0.824 to 0.552, while the excess above six rises from 0.198 to 0.305. Predicted sports give-up falls from 20.2% to 13.8%. D07 shortfall falls from 1.140 to 0.800 while excess rises from 0.124 to 0.206. Both models also pick all direct under fixed states. Stopping amplifies the preference.

### Ranking alignment across all 256 assignments

Spearman correlations use average ranks on tied values rounded to 12 decimals. Positive means predicted and recorded penalties increase together. Full objective ranks use the lexicographic tuple of worst distance, mean distance and negative mean hit probability. Seeded tie-breaking is excluded from correlation.

| Predictor | Worst ρ | Mean ρ | Full objective ρ | Unique worst values | Assignments in worst ties | Unique score triples / objectives |
|---|---:|---:|---:|---:|---:|---:|
| Availability sequential | −0.134 | −0.145 | 0.047 | 256 | 0 | 256 / 256 |
| D07 sequential | −0.180 | −0.153 | −0.015 | 256 | 0 | 256 / 256 |
| Availability fixed | −0.398 | −0.302 | −0.315 | 192 | 128 | 256 / 256 |
| D07 fixed | −0.354 | −0.304 | −0.291 | 144 | 192 | 256 / 256 |
| Recorded fixed outcomes | | | | 2 | 256 | 4 / 3 |

All default optima are unique. Four observed score triples occur 64 times each. The observed full objective has tie groups of 128, 64 and 64. Of the 24 matched states, only three change correctness. Every successful combination uses indirect RANGBAAZ. Starting from all direct, changing only that clue reduces observed worst distance by 1, while the sequential models predict increases of 0.0054 and 0.0135. The 256 combinations are highly dependent. These are descriptive ranks, with no independent-sample significance claim.

### Sensitivity and diagnosis

The [32 checks](sensitivity.csv) compare eight pre-specified settings, two models and two evaluation modes. D and I follow ascending grid ID. Values below are sequential full-objective correlations.

| Change to initial parameters | Availability selection / ρ | D07 selection / ρ |
|---|---|---|
| Default | DDDDDDDD / 0.047 | DDDDDDDD / −0.015 |
| Intercept −log(2) | DDDDDDDD / −0.057 | DDDDDDDD / −0.062 |
| Intercept +log(2) | IIIIIIDI / 0.368 | DIDIIIDI / 0.543 |
| Zero crossing slope | DDDDDDDD / 0.009 | DDDDDDDD / −0.027 |
| Zero access slopes | DDDDDDDD / −0.049 | DDDDDDDD / −0.049 |
| Zero directness, zero style and crossing, or all-zero centers | All 256 tied / undefined | All 256 tied / undefined |

The higher intercept selects all indirect in both fixed-state models. Setting the directness slope to zero removes all wording discrimination. The seed selects IIIDDDII from a complete tie. These are sensitivity probes only. No prior was chosen by development performance. Regularization strength has no effect before the first update.

- **Calibration.** With the answer available, observed correctness was 33/36 (91.7%), versus predicted 70.9% for availability and 65.4% for D07. Without it, the observed 4/12 (33.3%) falls below both models' 56.1%. Increasing only the intercept would worsen that second discrepancy.
- **Feature resolution.** A shared log-odds shift raises the predicted probability for every direct clue, including ISRAR where the indirect clue worked better. It cannot tell whether one particular wording matters. Many distinct predictions reflect small differences in position and exposure while 21/24 matched outcomes were unchanged.
- **Model assumptions.** The predictors omit answer recognizability, item-specific effects and residual dependence. Holding crossings fixed still yields poor alignment. The small sample cannot determine which extra mechanism would help. It also cannot measure the counterfactual sequential performance of another assignment.
- **Implementation.** [Independent replay](../../crossword/ranking_audit.py) forced all binary outcome streams through the actual referee, deduplicating stopped prefixes to 177, 224 and 252 paths. Independent path sums agreed with cached enumeration for both models and all 256 assignments within 9 × 10⁻¹⁵ on score mass, expected attempts, give-up, solve count, distance and hit probability. Rankings and objective values matched all 512 archived rows. No evidence of an enumeration or tie-break defect emerged. Both checks still share the same feature definitions and target.

**Recommendation.** Keep the approved priors and models for now. Record pre-update calibration separately by availability, score tails and the number of genuinely adjustable entries. A stronger intercept on this one date or mandating all indirect would overfit. The fallback should remain a documented exception with independent qualification. It does not establish a case for changing the learning objective.

## Offline reproduction

Use the original project-local development snapshot and archived results. No provider calls or model updates are made.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m crossword.mask_audit
& $python -B -m crossword.ranking_audit
~~~
