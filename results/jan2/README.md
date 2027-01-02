# January 2 · Fresh qualification and five-round readiness

**Do not freeze or start official training.** Both locked development grids failed the revised eight-answer requirement. The first had three holes and the second had one before source inspection. The audit also found defects in retained wording. The integrated runner passed its offline checks. It cannot establish clue quality on its own.

[Fresh builds](fresh.json) · [Post-lock source audit](source_audit.json) · [Assessment](assessment.json) · [Usage](combined_usage.json) · [Synthetic improvement log](runner/improvement.json)

## What determines readiness

The user made historical classification diagnostic because repeated optimization on the same 37 examples risks overfitting. Preserve the original failure. Fresh generation must produce eight distinct answers from eight sources on each legal grid, with every offered clue grounded, accurate, fair and independently interpretable. Fixed wording is acceptable. Count adjustable entries and evaluate their predicted influence separately. No retrospective repairs or substitutions from archived results.

### Fresh results on 16 December 2026

| Measure | Build 1 | Build 2 |
|---|---:|---:|
| Seed | 16122026 | 16122027 |
| Candidate shortlist / articles | 21 / 11 | 33 / 18 |
| Skipped layouts containing duplicate requests | 1 | 3 |
| Legal connected 9×9 layout, eight sources | PASS | PASS |
| Sports / entertainment / current affairs | 2 / 4 / 2 | 3 / 3 / 2 |
| Generated text / abstentions | 11 / 5 | 16 / 0 |
| Structural leaks / additional local exclusions | 3 / 3 | 0 / 6 |
| Reviewed / accepted by model | 5 / 5 | 10 / 10 |
| Mask attempts / retained | 5 / 2 | 1 / 0 |
| Automatic pairs / singles / masks / holes | 2 / 1 / 2 / 3 | 3 / 4 / 0 / 1 |
| Automatically filled entries | 5/8 | 7/8 |
| Retained generated clues passing source audit | 3/5 | 5/10 |
| Retained masks passing source audit | 2/2 | 0 offered |
| Entries with ≥1 audited usable retained clue | **4/8** | **3/8** |
| Adjustable entries after source audit | 1 | 2 |
| Complete legal wording assignments | **0** | **0** |
| Predicted full-puzzle score range | Unavailable | Unavailable |
| Deployment | **FAIL** | **FAIL** |

The first build lacked RANGBAAZ, FINAL and FINALE. The second lacked EETHA. All four failed the adjacent headline requirement for a mask. The two accepted masks were KHAN and RUNS. Partial combinations numbered four and eight before audit. Neither grid can support a complete player trajectory. No dummy answers, projected scores for incomplete grids or hypothetical repairs count toward the results.

**Source review.** I inspected the 27 nonempty generated clues and two masks against the cited evidence after locking both builds. The [audit](source_audit.json) records the 32 requested slots and two masks, tied to the exact build hash. This was one assessment, with no second rater. The 15 machine-retained generated clues included eight acceptable ones. Of ten generated texts judged independently usable, two were lost. Both masks passed. The seven retained defects included the following.

- Both COURT variants removed the institution word without indicating which word was wanted. The indirect clue referred to unspecified remarks.
- CHOPRA left the name component unspecified. GONDIA relied on an age, date and sentence without identifying the case. SERVICES referred to “that same” tournament without naming it.
- The indirect PRADESH clue transferred accountability from the municipal bodies to the state. The AFRICA clue turned a scheduled fixture into a completed one.

Some fairness decisions are judgment calls. Even accepting every borderline clue would leave both grids incomplete. A repair-enabled run could improve coverage. Repairing holes alone would still leave already accepted factual defects untouched.

### Procedure and usage

[Selection record](layouts.json) preserves the two original shortlists' fingerprints, seed order, skipped duplicates, selected coordinates, evidence and four unique generation signatures. Within each capped 35,000-node search the first eligible layout won. No quality or gameplay observations selected either layout. All four generation requests were sent anew. No nonempty wording matched a B2 candidate, B4a candidate or B4a.1 original or final variant after case and whitespace normalization. The source pools and many answers recur.

For the seven available calls, [qualification](../../crossword/fresh_jan2.py) used four locked generation requests of four entries each. It removed empty, leaking or definitively rejected variants locally before packing surviving siblings with their full reports into three joint batches by byte length. The original review rubric and nonempty field reminder applied. No inference repairs, replacements or expansion. All calls finished and parsed. All 15 survivors received verdicts. No unavailable response triggered a fallback. No archived observations supplied fresh wording. The final source audit was excluded from selection.

| Groq phase | Calls | Billed tokens incl. reasoning | Of which reasoning |
|---|---:|---:|---:|
| Missing historical groups | 2 | 5,276 | 858 |
| Generation 1 | 2 | 3,064 | 1,176 |
| Generation 2 | 2 | 2,656 | 595 |
| Shared review | 3 | 8,195 | 1,223 |
| Fresh subtotal | **7** | **13,915** | **2,994** |
| Total | **9** | **19,191** | **3,852** |

Review cost is shared equally for phase accounting. Charging the odd token conservatively to both gives 7,162 and 6,754 tokens against 16,000 each. The combined ledger counts every bill once. Last [Groq](https://console.groq.com/docs/rate-limits) response reported **80 daily requests remaining** and **5,095 minute tokens**. The project estimates 180,809 daily tokens remaining under the 200,000 ceiling, 20,809 beyond the 160,000 reserve. Groq did not report a daily token balance. The protected 80 requests leave no confirmed spare requests. Cloudflare used zero calls. The [10,000-neuron daily allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/) remains an estimate given the reported lack of other usage.

## Standalone context and historical diagnostic

The [original failed result](history.json) and [first report](history_review.md) are preserved. SIRAJ's direct clue was “Bowler who claimed three wickets in the match.” It names neither match nor team. The updated [safeguard](../../crossword/safeguards.py) checks each generated variant, repair and source mask separately. For achievements, statistics or event references, it requires a source-backed identifying name or a specific multiword subject beyond generic roles, quantities, dates and event labels. It never borrows an anchor from the sibling or reviewer. No answer-specific exceptions.

| Historical diagnostic | Original | [Updated offline replay](standalone.json) |
|---|---:|---:|
| Decisions | 37/37 | 37/37 |
| Negative pairs accepted | 1/27 | 0/27 |
| Positive pairs retained | 8/10 | 5/10 |

SIRAJ's generic variant is now rejected. The rule also lost ISRAR, RANGBAAZ and KING as pairs. Its name extraction misses alphanumeric anchors such as ZEE5, and a shared two-word phrase can be generic, as in “old man.” That trade-off remains in the record. No changes were fitted to the audit.

### Adjustability and difficulty

The following complete grids are **archived diagnostics only**. The updated safeguard retained 16/20 previously fair generated variants and rejected all ten previously defective approvals. With the same three masks the two archived layouts still filled eight slots. [Exact prior ranges](assessment.json) use the original reader packs and seed for each grid.

| Retrospective grid | Adjustables / assignments | Sports | Entertainment | Current affairs | Worst expected distance |
|---|---:|---:|---:|---:|---:|
| 1 | 1 / 2 | 5.470–5.513 | 5.671–5.718 | 5.709–5.757 | 0.8380–0.8435 |
| 2 | 2 / 4 | 5.515–5.603 | 5.647–5.753 | 5.714–5.805 | 0.7986–0.8071 |

On the [separate complete benchmark](control.json), holding six styles fixed reduced the average predicted score range to about one quarter of the full eight-entry range. At zero crossings with an available answer, directness shifts probability from 66.67% to 71.43%. A single shared slope cannot recognize which wording matters. The [previous sensitivity review](history_review.md#why-the-range-is-narrow) gives the calculation. Prefer more adjustable entries among otherwise equivalent complete reviewed grids without spending extra inference to optimize the count.

## Integrated runner

The [runner](../../crossword/runner.py) defaults to isolated synthetic data. The [creator](../../crossword/training_build.py) restricts live acquisition to the five approved December dates, locks snapshots, rejects changed inputs and reserves later dates' budgets. Per date it allows 16 requests and 32,000 tokens, one repair pass covering up to three stories, re-use of reviewed entries with renewed grid checks, replacement search and at most one additional seven-link slice per topic. Among complete reviewed alternatives it favors more adjustable entries with deterministic ties. This fuller recovery path was tested synthetically. It did not run during the seven-call qualification.

Before play, the runner locks the shared grid, offered wording, evidence, initial frozen and current adaptive selections, shadow predictions, and exact score ranges. It uses the unlabelled restricted player, correct-only reveals, seeded ties and 3/4/6 miss limits. It journals the first request before sending, reuses completed responses and halts on pending or malformed calls. The supplied checker and referee validate the puzzle before one atomic cumulative update. A restart after update reconstructs the improvement log without fitting twice. Frozen and previous-model alternatives remain predictions on the same grid.

| Synthetic round | Scores in sports, entertainment, current affairs order | Attempts | Changes vs frozen | Changes from last update |
|---|---|---:|---:|---:|
| 1 | 7, 4, 5 | 24 | 0 | 0 |
| 2 | 8, 5, 4 | 24 | 3 | 3 |
| 3 | 7, 4, 3 | 24 | 3 | 6 |
| 4 | 7, 4, 5 | 24 | 2 | 0 |
| 5 | 8, 5, 4 | 24 | 5 | 2 |

[Improvement log](runner/improvement.json) · [Final synthetic state](runner/final.json). Five validated updates, 120 synthetic attempts, zero provider usage. A separate end-to-end test ran the actual build path with fabricated articles and stubbed creator and player responses. All PASS guesses produced 65 turns across five dates, exercising early stops. No claim of real gameplay improvement follows.

**Learning configuration.** Keep the pooled availability controller, D07 shadow model, immutable round-zero comparator, neutral intercept, odds multipliers of 2 for availability, 1.25 for directness, 2 for the full revealed fraction and √2 per D07 access signal. Keep cumulative attempted-outcome log loss with λ = 1 around the original centers, including the intercept. Exact shared clue selection minimizes worst then mean expected distance to 5–6, then maximizes mean target probability with seeded ties. No development fitting or manual recalibration.

**Decision.** The runner is verified offline. The creator has not demonstrated reliable eight-answer coverage or rejection of unsupported claims. Hold official execution. The specific remaining need is a fresh demonstration of complete, independently fair grids with bounded recovery and reliable checks on the actor, timing and subject of the claim. Reusing these audit labels as runtime fixes would invalidate that demonstration.

## Offline verification

185 tests passed, along with the supplied checker on the sample, original development puzzle and five synthetic puzzles. All 12 saved January 2 JSON artifacts remained byte-identical after replay. The two fresh FAIL lines are expected quality results. Commands below use the existing local snapshots and first responses. No live flags.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
$env:TEMP = (Resolve-Path -LiteralPath .cache).Path
$env:TMP = $env:TEMP
& $python -B -m pytest -q -p no:cacheprovider
& $python -B -m crossword.standalone_report
& $python -B -m crossword.fresh_jan2 generate
& $python -B -m crossword.fresh_jan2 review
& $python -B -m crossword.fresh_audit
& $python -B -m crossword.runner
~~~

Sources are [AllIndia.news](https://allindia.news/LICENSE.txt) originals under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [locked records](fresh.json) link each answer to its original source. Adaptations include extracted passages, generated clues and two sentence completions.
