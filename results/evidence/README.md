# January 2 · Evidence-first recovery on December 16 development news

**Hold the freeze and official training.** Each of three pools contained one complete grid after source inspection. The prior chose a complete grid only in the 18-article pool. Both the initial and synthetic models chose defective grids on the combined corpus. Those choices stand. A human picking the one acceptable grid would hide the failure and leave no answer-set choice for learning.

This is a single offline development batch. No new inference, gameplay, model fitting, official state or held-out data. The [failed historical and fresh qualifications](../jan2/README.md) remain unchanged, including [SIRAJ](../jan2/history_review.md). The last Groq header reported 80 requests left. The protected 80 requests and 160,000 tokens are untouched, subject to actual provider capacity.

## Coverage and quality

The first 11 and next 18 articles are disjoint slices of one date. The combined 29 reuse both slices. They are not three independent trials. Candidate counts are distinct source–answer combinations after local screening. Rival checks are computed within each reading pack, so the combined count is smaller than the sum.

| Measure | First 11 | Next 18 | All 29 |
|---|---:|---:|---:|
| Articles with candidates | 11 | 14 | 25 |
| Candidate combinations / distinct answers | 96 / 86 | 113 / 108 | 191 / 170 |
| Mask texts / combinations with multiple masks | 125 / 19 | 138 / 18 | 241 / 35 |
| Different answer sets passing the checker | 6 | 6 | 6 |
| Distinct answers in those grids | 38 | 42 | 42 |
| Distinct offered clues passing inspection | 34/40 | 34/42 | 36/44 |
| Entries with a usable clue, counting repeats | 42/48 | 39/48 | 40/48 |
| Complete grids, masks alone | 1/6 | 1/6 | 1/6 |
| Complete grids, all offered variants valid | 1/6 | 1/6 | 1/6 |
| Assignments before → after inspection | 9 → 2 | 6 → 1 | 10 → 1 |
| Grids with one adjustable entry before → after | 3 → 1 | 0 → 0 | 4 → 0 |
| Prior's actual choice | FAIL | PASS | FAIL |
| Synthetic comparison choice | FAIL | PASS | FAIL |

**Checker PASS on 25/25 assignments. Semantic inspection FAIL on 15/18 grids.** Each grid has eight distinct answers and sources, at least two entries per topic, the CSP word mix and connected 9×9 geometry. Every direct clue restored its exact source text. The original checker ran on each combination with empty play fixtures, and whole-word cross-clue exposure was checked separately. Neither check establishes fairness.

The [post-lock inspection](audit.json) covers 107 distinct offered source–answer–style–text combinations across 100 answers and 25 articles. I read all offered wordings, checking the gap or requested role, identifying details, rivals, qualifications and dependence on absent context. Support is relative to the cached source. No independent fact checking or second assessor. Unoffered catalog entries are ungraded. Of 106 distinct masks, 87 passed. Of 19 defects, 17 involve insufficient context and two leave a reporting outlet's role unclear. The sole distinct archived indirect offer passed. The wording length was 7–26 words. A blank can be easy yet still fail the standalone requirement.

- The sentence about two producers ends in “produced it” without naming the work. The sports example “____ Sai Yadav took three wickets for 31 runs” omits the match, teams and other players. A unique fill in the corpus did not make either self-contained.
- A separate mask for SIRAJ names Mohammed, Wellalage and Hasaranga and specifies the partnership. It passed. This leaves the earlier ambiguous generated wording and its failed judgment intact.
- Counting repeated entries, 26/26 headline blanks and 95/118 body masks passed. The headline subset is small, selected and visible to every reader. It does not establish reliable coverage by itself.

[Inspection decisions](inspection.json) are bound to the exact sorted wording set. [Assessment](assessment.json) links each slot to its audit ID and lists failed IDs by grid. No rejected entry was repaired, removed or used to trigger another draw after inspection.

## How much control was available?

The table shows prior predictions in **sports / entertainment / current affairs** order. Reading availability counts a whole answer anywhere in the reader's actual permitted pack. Each row covers six grids. The score ranges include all offered assignments **before** the audit. They measure opportunity on mechanically feasible layouts, including ones that failed quality review.

| Pack | Headline counts in draw order | Available answers out of 8 | Expected solves, masks only | Expected solves, including archived wording |
|---|---|---|---|---|
| 11 | 8, 8, 2, 2, 1, 2 | 4–8 / 4–8 / 2–8 | 4.93–5.69 / 5.17–5.85 / 4.91–5.88 | 4.93–5.69 / 5.17–5.85 / 4.86–5.88 |
| 18 | 8, 8, 3, 4, 1, 1 | 3–8 / 3–8 / 3–8 | 4.74–5.68 / 4.98–5.82 / 5.07–5.86 | 4.74–5.68 / 4.98–5.82 / 5.07–5.86 |
| 29 | 8, 8, 2, 4, 1, 1 | 3–8 / 4–8 / 2–8 | 4.77–5.67 / 5.17–5.82 / 4.89–5.87 | 4.77–5.67 / 5.11–5.82 / 4.84–5.87 |

Across the combined six grids, availability was 3, 4, 5, 7, 8, 8 for sports, 4, 5, 5, 6, 8, 8 for entertainment and 2, 2, 4, 4, 8, 8 for current affairs, sorted separately. [Full distributions](assessment.json) include all three packs. Changing the grid with masks fixed spanned 0.91 / 0.65 / 0.99 expected solves on the combined pack. Varying style on one grid changed at most 0.068 / 0.056 / 0.050. Geometry, order, topic and visibility change together across grids. This comparison cannot isolate availability causally. The model has no continuous wording feature, so multiple direct masks do not create extra model actions.

| Only grid surviving in each pool | Available | Adjustable / assignments | Expected solves after inspection |
|---|---|---|---|
| 11 · 26a6f62e940c | 8 / 8 / 8 | 1 / 2 | 5.63–5.69 / 5.78–5.83 / 5.82–5.87 |
| 18 · 0a85767532e4 | 6 / 5 / 5 | 0 / 1 | 5.33 / 5.30 / 5.35 |
| 29 · 6b6fb35d977d | 8 / 8 / 8 | 0 / 1 | 5.67 / 5.82 / 5.86 |

**After inspection there is zero within-pack answer-set variation.** The remaining wording choice moves no reader by more than 0.060 expected solves. Predictions near 5–6 do not show that play will achieve the target. The prior's combined-pool choice aeb7f08bd660 had the lowest predicted worst-reader distance of 0.782 but failed on two clues. The previously saved [synthetic five-round weights](../jan2/runner/final.json) chose c78d62cf0bed, also with two defects. This shows that weights can change grid selection. It is no estimate of learned improvement.

## Procedure and archive coverage

1. [Extractor](../../crossword/evidence_pool.py) checks source offsets and token shape, excludes dependent or long sentences, tests competing fills and verifies an adjacent name, repeated phrase or event anchor. A headline blank needs a confirming phrase in the body and a unique same-length fill at its cue. Answer exclusions and useful context words are separate. Exact masks preserve reported roles and wording, including any ambiguity in that wording. Capitalization is a heuristic for the name/common distinction.
2. [Archive replay](../../crossword/evidence_archive.py) screens one generated variant at a time. It checks ordered overlap, numbers, names, polarity, attribution and role signals against a single supporting sentence, allowing limited paraphrase. It does not rely on old reviewer votes or reject a sibling automatically. These checks cannot prove entailment or uniqueness. [Ledger](archive.json) includes the passage pilot, B2 including the original creator pilot and repairs, B3b, B4a, B4a.1 and January 2, plus 12 hand-fixture slots excluded from offers. Of 317 generated slots, 7 were empty, 10 failed shape, 6 were duplicates, 285 lacked sufficient independent support and 9 survived (5 direct, 4 indirect). An additional 14 B2 and 3 passage rejection records lacked original pair text. They were unavailable. No reconstruction or fresh call.
3. Only three direct and one indirect survivors matched a combined-pool candidate. Keep direct alternatives in the ledger and use one deterministic direct mask per entry. Only ACCESS added a second style, contrasting preferential access for goods with service-market access. Across 144 placements there were 144 masks and seven repetitions of that optional indirect clue. No automatic repair or fallback generation. The [older mask archive](../offline4/proposals.json) has 49 distinct proposals. Comparing exact source, answer and text after locking, the combined catalog reproduced 16/39 earlier passes and 0/10 earlier failures. This historical overlap is diagnostic only.
4. [Development harness](../../crossword/evidence_report.py) makes two seeded CSP draws each from headline-visible options, all options and a body-priority subset. The last keeps hidden answers, sources with no hidden alternative and common-word options. Base seeds 16122026, 16122027 and 16122026 respectively for the three packs, incremented by draw index. Each draw excludes earlier answer sets within its pool and has a 35,000-node cap. Second draws prefer an available indirect alternative. On the first pack's mixed draw 16122029 the cap was reached and the first already legal layout was retained. The [pool lock](pools.json) records all seeds, wording, source spans and outcomes. [Catalogs](catalogs.json) retain unused masks. Both scoring conditions used identical grids, so the masks-only comparison removes wording options on those grids. It is not a separate search without access to archive availability.
5. [Frozen](frozen.json) and [synthetic](synthetic.json) rankings use the same pool and reading-pack hashes and identical grid/style actions. Each calls the unchanged exact optimizer with seed 16122026. Minimize worst then mean expected distance from 5–6, then maximize mean target probability. Break ties by more adjustable entries, draw order and existing seeded style order. [Assessment](../../crossword/evidence_assessment.py) reads the locks only after scoring. No reranking from inspection.

## Decision for review

Keep the current learning formulation, priors, game and objective. **Do not deploy this extractor as tested.** The highest-value next batch would require a self-contained named subject or event for body masks, reject unresolved references and unclear reporting roles, and prefer the corroborated headline form when available. Keep individually supported generated variants optional. Test coverage and the number of distinct usable choices before committing to runner changes. No exception lists or retrospective substitution of the surviving grids.

The CSP and exact scorer already support the offline comparison. Official integration would change the experiment. The runner currently checkpoints one grid. It would need to lock the full bounded pool and evidence before selection, identify each arm's chosen board and styles on resume, compare both on the same pack and candidate set, and update only from the adaptive board actually played. This adds search, scoring and replay validation. It also changes the interpretation of the paired evaluation to combined answer and wording selection. No such change was made. Await approval for that scope separately from official training.

## Reproduction

Run from the project root with existing development records. The reports refuse to overwrite changed locks. The three semantic FAIL lines reflect the observed results. The offline suite passed 192/192 tests including seven new [synthetic checks](../../tests/test_evidence_pool.py).

~~~powershell
$env:TEMP = (Resolve-Path -LiteralPath .cache).Path
$env:TMP = $env:TEMP
& .\.venv\Scripts\python.exe -B -m crossword.evidence_report
& .\.venv\Scripts\python.exe -B -m crossword.evidence_assessment
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
~~~

News from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source URLs appear in the catalogs and clue audit. Adaptations comprise masked headlines and body sentences and archived generated paraphrases.
