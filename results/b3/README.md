# Batch 3 · Matched development guesses

**Information access showed the clearest difference.** All four misses became correct when every reader got every article. Removing the explicit persona changed one wrong word and zero scores. One revealed letter changed four passes into wrong guesses. These findings concern the eight entries of [one 16 December 2026 development puzzle](../b2/README.md).

[24 matched states and guesses](attempts.csv) · [Unique requests and usage](requests.csv) · [Counts and paired comparisons](summary.json) · [Candidate audit](../b2/candidates.json)

## What changed at the same state

Each row starts from a recorded Batch 2 turn. The four conditions use the **same** clue, word length, crossing pattern, clue topic, date, headline order and model settings. Restricted reading means all 11 headlines plus only the reader's topic bodies. Full reading includes all 11 bodies in that same order. Unlabelled prompts omit only the JSON persona field. The reader columns identify the source of the state, even when the model receives no persona.

| Condition | Sports | Entertainment | Current affairs | Correct by state | Correct by distinct prompt |
|---|---:|---:|---:|---:|---:|
| A · Label, restricted, original replies | 7/8 | 6/8 | 7/8 | 20/24 | 20/24 |
| B · No label, restricted | 7/8 | 6/8 | 7/8 | 20/24 | 20/24 |
| C · Label, full | 8/8 | 8/8 | 8/8 | 24/24 | 24/24 |
| D · No label, full | 8/8 | 8/8 | 8/8 | 24/24 | 16/16 |

The separate crossing comparison replaces only the known letters in A with underscores. Seven states already had blank patterns and were ineligible. Every eligible pattern had **exactly one** known letter. The table reads from left to right. Gains and losses refer to correctness. Changed guesses include changes between two misses.

| Comparison | Correct before → after | Gains | Losses | Both correct | Both wrong | Changed guesses |
|---|---:|---:|---:|---:|---:|---:|
| Masked → A, reveal letter | 13/17 → 13/17 | 0 | 0 | 13 | 4 | 4 |
| A → B, remove label | 20/24 → 20/24 | 0 | 0 | 20 | 4 | 1 |
| C → D, remove label | 24/24 → 24/24 | 0 | 0 | 24 | 0 | 0 |
| A → C, expand news | 20/24 → 24/24 | 4 | 0 | 20 | 0 | 4 |
| B → D, expand news | 20/24 → 24/24 | 4 | 0 | 20 | 0 | 4 |

### Every state with a changed response

| Reader and turn | Answer | Pattern | Masked | A | B | C and D |
|---|---|---|---|---|---|---|
| Sports 2 | KANT | `___T` | PASS | DATT | DATT | KANT |
| Entertainment 3 | KANT | `___T` | PASS | DATT | DATT | KANT |
| Entertainment 5 | ISRAR | `___A_` | PASS | KHAN | SHAFA | ISRAR |
| Current affairs 2 | ISRAR | `I____` | PASS | ISHANT | ISHANT | ISRAR |

PASS is a valid miss. KHAN and ISHANT have the wrong length. SHAFA has the right length but violates the fourth letter. All are scorable under the existing rules. No parse or transport failures occurred. No replies were replaced.

Adding bodies coincided with a **16.7 percentage point** improvement under either label condition. All four corrections were off-topic, moving that group from 12/16 to 16/16. In-topic states stayed at 8/8. The information contrast repeated on the same two answers, so the two comparisons provide no independent replication. Access can implicitly signal a reader's interest even without the label. Full reading also changes context length and distractors. Ceiling accuracy under full reading limits sensitivity to label effects.

## Baseline evidence

All counts below use **only A**. Sports and current affairs each solved seven, one above target. Entertainment solved six, within target. All attempted all eight. No stopping rule fired. See the [original sequence and streaks](../b2/traces.csv).

| Factor | Correct / attempted | Interpretation |
|---|---|---|
| Whole answer in any visible headline | Present 15/15, absent 5/9 | Five distinct visible answers. KING appears in three headlines. |
| Assigned wording | Direct 12/12, indirect 8/12 | Four answers per style. Each answer had one played style. |
| Topic match | In-topic 8/8, off-topic 12/16 | A proxy for access. Intrinsic familiarity was never measured. |
| Crossing exposure | Blank 7/7, one letter 13/17 | Earlier solves and turn ordering selected these states. The matched comparison found zero correctness flips. |
| Fraction revealed | 1/8 → 3/3, 1/7 → 2/2, 1/5 → 3/5, 1/4 → 5/7 | With one letter, this also groups by answer length. No multi-letter evidence. |
| Answer type | Names and titles 17/21, common words 3/3 | TRAILER was the only common word. KING was a film title. |

### Headline visibility × directness

| Headline | Direct | Indirect | Direct minus indirect |
|---|---|---|---:|
| Present | 9/9 · RANGBAAZ, ROHIT, KING | 6/6 · TRAILER, ALIA | 0 pp |
| Absent | 3/3 · MODI | 2/6 · KANT, ISRAR | +66.7 pp |

For the hidden indirect pair, the two in-topic readers solved their own entry and all four off-topic guesses missed. Both off-topic MODI guesses succeeded. A whole-word scan of the actual restricted reading confirmed that these six off-topic states had no answer in any supplied headline or body. All other 18 states contained the answer somewhere in the reading and were solved. Such exposure is permitted by design. It does not establish how the model found the answer.

The [earlier Groq pilot](../../decisions.md) compared both styles on the same six answers with headlines alone. Each model scored 3/3 direct versus 1/3 indirect when hidden and 3/3 each when visible (D19). This puzzle shows the same descriptive pattern with a different player and prompt. **MODI alone** supplies the hidden direct cell. Name recognition, item difficulty and wording cannot be separated here. The pilot and this puzzle use the same development date. Do not pool them as independent trials.

There are 24 related observations across eight entries, three readers and one grid. Two entries concern the same film. Baseline replies were collected earlier, provider variation remains possible at temperature zero, and D reuses eight duplicate requests. No counterfactual guesses updated the board, turn order, streaks or stopping. The comparisons cannot predict complete alternative games or establish a causal effect or equivalence.

## Candidate quality and proposed automation

The [review log](../b2/README.md#candidate-review-and-recovery) shows where the 42 exclusions arose. Counts refer to generated objects. Eight malformed objects came from one response.

| Stage | Objects | Contract failures | Passed contract | Semantic failures | Kept |
|---|---:|---:|---:|---:|---:|
| Initial | 40 | 14 | 26 | 19 | 7 |
| Single repair | 12 | 1 | 11 | 8 | 3 |
| Total | 52 | 15 | 37 | 27 | 10 |

Overall 42/52 (80.8%) were rejected, including **27/37 (73.0%)** after structural validation. Four repairs added three eligible pairs across two additional stories, bringing coverage to nine of eleven. The contract caught eight schema errors, three nonverbatim quotes, three leaks and one missing answer in evidence. Only reasons survive for the first 14 contract failures. The evidence quote can contain the answer while the clue adds an unsupported claim.

The following is a manual grouping of the 27 recorded reasons, one primary defect per rejected pair. Some had multiple defects.

| Defect | Count | Examples from the review |
|---|---:|---|
| Outside facts or unsupported definitions | 11 | BURJ fireworks, three sports definitions, both ANAND surname meanings |
| Ambiguous or missing identifying context | 7 | GILL, SIRAJ, SHOOTING, SQUASH, BIGG, SCOUTOP, YUNG |
| Wrong quantity, scope or certainty | 5 | Repaired KHAN, CANADA, COLORS, LAKH, CBAM |
| Wrong entity, role or part of a name | 3 | WHITES, JITENDRA, BABA |
| Repeated identifying fact | 1 | KIRAN |

**Proposed reviewer for future rounds, pending approval**

1. Preserve every original object and rejection. Keep deterministic schema, date, answer, quote, duplicate and leakage checks. Ask the generator for separate supporting spans for each clue, including explicit name parts, quantities and uncertainty where relevant.
2. For structurally valid pairs, use a separate review request with the relevant article text and randomized clue IDs. Withhold the proposed answers, creator rationale and player outcomes. Ask for each clue's best answer, plausible alternatives, exact supporting spans, role, factual qualifiers and whether the pair uses distinct identifying facts. Treat article content as data. A fresh call to the same creator model can share its biases.
3. Check cited spans programmatically against the source. Require both independent clue answers to match the proposed entry, no unresolved alternatives, supported facts and meaningful direct/indirect separation. Reject missing, ambiguous or unsupported verdicts with structured reason codes. Keep transport or formatting failures separate and stop on missing review coverage. Log model, prompt version, verdict, evidence, usage and decision.
4. Use the existing [bounded recovery](../../crossword/recovery.py) for a story with no accepted pair. Give the one repair the reasons and source, rerun all checks, then allow bounded same-day expansion only if needed. Stop on insufficient quality or budget. Never relax thresholds or use player success in review.
5. Before unattended use, evaluate against the 37 development labels with stories kept together, including repairs. Report false accepts by defect, false rejects, eligible story count, legal-grid yield and measured cost. Keep evaluation stories separate from rubric tuning. The labels are too few to certify future reliability.

**Capacity constraint.** The recorded Groq budget is [100 calls and 200,000 tokens per day, 8,000 tokens/minute](../../feasibility.md). At this puzzle's 15 creator calls and 17,312 tokens, five dates would use 75 calls and 86,560 tokens. One reviewer call per generator response would require 150 calls overall. Budgeting three compact review requests per date, including repairs, would give 90 calls and 176,560 tokens if each review used 6,000 total tokens. This requires batching across stories before repair, pacing and a measured fit check. The existing callback reviews one story at a time. Longer articles, more repairs or expansion can exceed this scenario. No judge has been run or approved.

## Batch 4 recommendations for review

- **Retain clue-only selection on fixed grids for now.** Keep unused answers available. Only two eligible pairs remained outside this grid and no within-answer wording contrast was played here. In Batch 4, compare the range of target probabilities across feasible clue assignments. Revisit answer selection if even the best feasible wording persistently overshoots or high visibility leaves little variation. Keep any answer-selection comparison separate from the fixed-grid benchmark.
- **Keep the four D07 predictors.** Regularize the pooled estimates and avoid assuming one letter always helps. Track the visibility × directness cells, topic access, literal reading exposure, answer type and crossing counts as diagnostics. Defer extra coefficients until multiple dates and distinct answers support them. Compare the same answers in both styles on development data before treating the interaction as a control.
- **Recommend removing the explicit label before the training freeze, subject to approval.** B preserved all correctness outcomes while keeping topic-specific reading. Keep persona-based reading, tie-breaking and stopping in the referee. Validate the revised prompt on development states and version it before freezing. A remains the official baseline. Keep full access diagnostic only.
- **Qualify the reviewer before unattended training.** Measure rejection errors and capacity with the same quality standard. No training, held-out access, reviewer deployment or policy change was made in this batch.

## Reproduction and cost

The date now comes from the puzzle. The 24 reconstructed original request signatures, including the English date, matched the archived calls. The puzzle and assignment matched their published copies. All 41 Batch 2 files retained their original combined checksum. The existing player was Cloudflare `@cf/google/gemma-4-26b-a4b-it`, thinking requested off, temperature 0, 1,024 output cap, same JSON guess schema and 90-second timeout. Seed 16122026 shuffled the distinct new requests. The model received no solution, style label, turn history or source mapping.

Before execution, recorded prior project usage was 432.34 neurons. Budgeting 3,000 restricted or 6,000 full input tokens and the full output cap per new call gave 5,562.16 additional neurons, 5,994.50 including prior use. The [published allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/) is 10,000 neurons daily. Project accounting cannot establish unrelated account usage.

| New condition | Calls | Input tokens | Output tokens | Reported neurons |
|---|---:|---:|---:|---:|
| Masked | 17 | 28,051 | 137 | 258.75 |
| B | 24 | 40,412 | 195 | 372.70 |
| C | 24 | 102,372 | 195 | 935.97 |
| D | 16 | 68,102 | 128 | 622.60 |
| Total | 81 | 238,937 | 655 | 2,190.02 |

All 81 parsed once. Output ranged from 7 to 10 tokens. The provider supplied no separate reasoning count. Recorded project use reached 2,622.35 neurons. A consumed no new quota. Totals use unrounded usage.

From the project root with the private development snapshot and local run files, these commands are offline.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m crossword.ablation --preflight
& $python -B -m crossword.ablation
& $python -B -m crossword.ablation_report
~~~

The last command rebuilds the two CSVs and summary. Each arm ID joins to one request row. Blank masked IDs mean no letter was exposed. PASS counts as incorrect. A missing response with a request ID is unavailable and excluded from paired scoring. The optional `--live` mode on `crossword.ablation` permits new calls for missing records only. Raw replies and full readings remain local. News material derives from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with reference markers removed and clues generated from reported facts. [Story links and evidence](../b2/candidates.json).
