# January 2 qualification and freeze review

**FAIL on historical fairness. Hold the freeze and official training.** All 37 historical judgments are complete. One known negative passed against a maximum of zero. Both new layouts passed structural checks and were locked. The [historical stop rule, step 2](../guarded/README.md#january-2-qualification-procedure-for-review) prevented spending generation quota. No player calls, official rounds, held-out news or updates. The separate decision to permit fixed wording has no effect on this failure.

## Capacity and actual consumption

The Groq model lookup and Cloudflare Workers AI model catalog both returned HTTP 200 and listed their respective models. Neither supplied a quota balance. The Cloudflare compatibility endpoint for listing models returned 405 before the native catalog check. The account dashboards were unavailable in this session.

- [Groq](https://console.groq.com/docs/rate-limits) lists GPT-OSS-120B at 100 requests and 200,000 tokens per day, with 10 requests and 8,000 tokens per minute. The request header reports remaining daily requests. The token header covers only the minute. The January 1 22:28 IST response showed 40 daily requests and 6,405 minute tokens left. Neither number establishes today's capacity. The last local ledger charged 95 requests and 189,248 tokens including failure reservations. There were no new project calls before preflight. No inference was spent on metadata.
- [Cloudflare](https://developers.cloudflare.com/workers-ai/platform/pricing/) provides 10,000 free neurons per UTC day. The 05:30 IST reset has passed. The user confirmed no unrelated use of either provider since yesterday. No new project player usage. The [stress estimate](../offline4/readiness.md) is about 7,949 neurons for 144 slots including reserve. Actual pack lengths need checking before play.
- Keep **80 Groq calls and 160,000 tokens** for five official dates. At full capacity qualification has a ceiling of 20 requests and 40,000 tokens, including failed requests and outstanding reservations. Only 18 requests are allocated. History has two calls and 10,000 tokens. Each build has eight calls and 15,000 tokens, expandable to 16,000 each only from unspent history. Preserve first responses and stop at either reserve. No player requests in qualification.

The user authorized conservative estimates with live monitoring. [Groq usage](usage.json) includes reasoning in completion tokens. Both calls finished normally. No retries or unbilled reservations.

| Group | Pairs | Input | Output (reasoning included) | Total | Requests left | Minute tokens left |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 3 | 1,579 | 581 (306) | 2,160 | 88 | 6,130 |
| 2 | 5 | 2,116 | 1,000 (552) | 3,116 | 87 | 5,577 |

Actual history spend was **2 requests and 5,276 tokens**. The peak history reservation was 8,832 including the first bill. Local qualification headroom is 34,724 tokens. The daily project estimate after history is 194,724 tokens before the training reserve. These figures assume replenishment and do not establish provider balances. At 10:19 IST the latest header showed **87 requests**, only **7** available above the protected 80. Even the previous 14-call build workload would need seven more requests to replenish. The maximum two-build allowance of 16 needs nine more. Avoid spending the reserve based on predicted replenishment.

## Historical qualification

| Measure | Required | Actual | Result |
|---|---:|---:|---|
| Completed judgments | 37 | 37 | PASS |
| Known negatives admitted | 0/27 | 1/27 | **FAIL** |
| Valid pairs retained | ≥8/10 | 8/10 | PASS |
| History spend | ≤2 calls, ≤10,000 tokens | 2 calls, 5,276 tokens | PASS |

[Historical record](history.json) combines the unchanged 29 [guarded decisions](../guarded/history.json) with the eight unavailable pairs only. Group 1 kept its original row IDs and omitted the two complete decisions, GILL and WHITES. The criterion and article stayed unchanged with an explicit nonempty-field reminder for NONE and UNRESOLVED. ISRAR passed, ROHIT was rejected, SIRAJ passed incorrectly and all five group 2 negatives were rejected. No masks, label-guided edits or rerolls. This is regression evidence on a familiar date.

Before the additional deterministic safeguards, the combined clue reviewer accepted 10 valid and 12 invalid pairs. Afterward 8 of 9 accepted pairs were valid (88.9% precision). Of 37 pairs, 9 retained two variants, 14 retained one and 14 retained neither. Twelve singletons came from rejected pairs. Pair-level reference labels cannot establish their individual fairness.

**Why the gate failed.** SIRAJ's direct clue, “Bowler who claimed three wickets in the match,” gives no match or team. Its sibling supplies the 3/83 figures. The reviewer returned NONE for the rival and accepted both. The local test found a shared term in the source and allowed the generic clue. A source can support a fact while the clue fails to identify its event. See the [original decision](../b2/review.json) and [article](https://allindia.news/news/rohits-179-helps-india-beat-sri-lanka-by-96-runs-and-level/). The two lost positives were ROHIT (the name check flagged “The Indian”) and TRAILER (the reviewer borrowed a number from its sibling). No rule was changed after reading the results.

## Fresh development layouts

Both original 16 December slices reproduced **4/4 identical creator requests**. The approved search continued in the original deterministic order, using the same shortlists, topic and word mix constraints, eight distinct stories and 35,000-node cap. At each complete layout, number entries, split into two ordered groups of four, hash each exact generation request including model and decoding, then skip the layout if either request repeats. Keep the first eligible layout and add its signatures to the exclusions for the second search. No generated quality, audit label or gameplay outcome influenced selection.

| Locked layout | Seed | Candidates / articles | Layouts skipped / duplicate batch occurrences | Sports / entertainment / current affairs | New request signatures |
|---|---:|---:|---:|---:|---:|
| 1 | 16122026 | 21 / 11 | 1 / 2 | 2 / 4 / 2 | 2 |
| 2 | 16122027 | 33 / 18 | 3 / 4 | 3 / 3 / 2 | 2 |

[Both locks and all skips](layouts.json) include sources, evidence, grid coordinates, prompts, order, fingerprints and cross-answer risks. The unchanged validator passed both geometries with placeholder clues and empty plays. Evidence for TRAILER mentions KHAN, FINAL mentions RUNS, CHOPRA mentions FILM and SEASON mentions AFRICA. These are risks for eventual wording checks. **No fresh generation requests sent.** Fresh semantic retention, fallback, number of adjustable entries, legal clue assignments and score ranges are unmeasured. Reporting zero for these would misrepresent a skipped build.

## Archived adjustability

[Detailed preflight predictions](preflight.json) cover all assignments of the prior guarded grids.

| Archived evidence only | Grid 1 | Grid 2 |
|---|---:|---:|
| Shortlist candidates / articles | 21 / 11 | 33 / 18 |
| Valid entries / distinct sources | 8 / 8 | 8 / 8 |
| Fair generated clues retained | 8 / 10 | 9 / 10 |
| Defective final approvals retained | 0 / 6 | 0 / 4 |
| Generated pairs / singles / masks / holes | 2 / 4 / 2 / 0 | 2 / 5 / 1 / 0 |
| Adjustable answers | ACCESS, FINALE | EETHA, FILM |
| Legal assignments | 4 / 4 | 4 / 4 |
| Expected sports score | 5.420–5.513 | 5.515–5.603 |
| Expected entertainment score | 5.619–5.718 | 5.647–5.753 |
| Expected current affairs score | 5.663–5.757 | 5.714–5.805 |
| Worst reader expected distance to 5–6 | 0.8380–0.8449 | 0.7986–0.8071 |
| Mean reader probability of 5–6 | 52.24–52.74% | 52.11–52.78% |

The January 2 calculation uses the unmodified availability prior, each grid's original seed and its own 11- or 18-story slice for restricted reading. All eight answers occur in each reader's permitted text on both layouts. The access indicator is constant, so these layouts cannot demonstrate learning an availability contrast. Forecasts include crossings and early stops. Expected scores inside 5–6 coexist with about a 52% average probability of actually landing there. A source mask is fixed direct wording. The validator uses empty play fixtures for geometry only.

## Why the range is narrow

**Most of the reduction in predicted range follows from having just two choices to vary.** The modest initial style effect sets the scale. Differences in actual phrasing cannot directly affect these forecasts because the scorer sees only a binary style indicator for wording.

To isolate the count effect, use [the saved 256 assignments](../offline4/assignments.csv) of one fully adjustable development puzzle. For each of the 28 ways to choose two adjustable entries, hold the other six fixed at each of 64 possible backgrounds. Within each group compute maximum minus minimum expected solves over four assignments. Average all 1,792 overlapping groups equally. No refitting, synthetic clues or new gameplay. [Computed ranges](control.json).

| Reader | Mean sequential range, two adjustable | Sequential range, all eight | Mean two-entry range at fixed states | Two-entry groups with unchanged recorded score |
|---|---:|---:|---:|---:|
| Sports | 0.125 | 0.499 | 0.096 | 960/1,792 |
| Entertainment | 0.108 | 0.430 | 0.099 | 1,792/1,792 |
| Current affairs | 0.097 | 0.389 | 0.094 | 1,344/1,792 |

The two-entry mean is about 25% of the eight-entry range for each reader on that board. With a visible answer and zero revealed letters, 1.25× directness odds move success from 66.67% to 71.43%. Two such changes contribute about **0.095 expected solves** with both attempts held fixed. Half-revealed letters reduce each gap to 4.07 percentage points. Sequential crossings and streaks can amplify the change, particularly for sports. The [existing sensitivity analysis](../offline4/sensitivity.csv) shows all 256 assignments tie with zero style coefficient. Removing crossing weight alone preserves the all-direct optimum. The current evidence gives no reliable basis to increase the style coefficient.

**Actual wording differences remain uncertain.** ACCESS and EETHA use different reported facts. Both FINALE clues focus on the same closing date, and both FILM clues use blanks in title or category phrases. The four pairs have no matched gameplay. In the separate [matched experiment](../b3b/README.md), 21/24 outcomes stayed unchanged and three changed on two answers in opposing directions. The last column above recombines those fixed-state observations. It does not represent independent games. Differences in wording may matter substantially on specific answers even when the controller predicts a small uniform shift.

## Freeze recommendation

Eight independently fair, grounded answers are mandatory. Eight adjustable pairs would maximize options but are not a demonstrated necessity. Each genuinely distinct pair doubles the assignment count. A single influential clue mattered in the [matched study](../b3b/README.md). Conversely, four choices here move the mean target probability by only 0.50 and 0.67 percentage points. Do not infer meaningful control from pair count alone. Report the score and objective ranges and the number of distinct choices on each grid. A hole prevents play. Zero adjustable entries leave no wording decision. No new quantitative threshold has been adopted.

Retain the [learning specification](../b4b/README.md) as the proposed freeze candidate. Use the pooled availability controller, D07 in parallel and the same immutable round-zero comparator. The intercept is zero. Odds multipliers are 2 for availability, 1.25 for direct wording and 2 per full revealed fraction. D07 uses √2 each for topic and headline. Refit using summed log loss on cumulative official attempts with λ = 1 around the prior, including the intercept, once per validated round. Keep unlabelled restricted play, correct-only reveals, 3/4/6 miss limits, exact shared assignment enumeration, worst then mean expected distance, mean target probability and seeded ties.

The [path audit](../offline4/README.md) supports the optimizer implementation. The initial ranking missed a feasible joint target, the common directness slope cannot capture opposite effects across answers and crossing estimates remained sensitive to priors. Five synthetic updates demonstrate mechanics only. No manual recalibration or model selection from development outcomes. The autonomous runner still needs date-scoped collection, generation, protected ledgers, resumable inference and validated transitions connected and checked before official use. Keep training and the full configuration freeze on hold.

## Reproduction

From the project root, run `& .\.venv\Scripts\python.exe -B -m crossword.jan2 preflight` with the original local cache. Repeat with `history`, `layouts` and `control` in place of `preflight`. No live flag is needed. Offline tests passed 153/153. Both supplied checker fixtures passed. All five JSON artifacts reproduced byte for byte, including the failed historical result. Source material is adapted from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [the archived source links and wording](../guarded/README.md).
