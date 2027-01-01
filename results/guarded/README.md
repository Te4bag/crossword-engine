# Batch 4a.1 follow-up · Deterministic safeguards

**Offline implementation complete. Qualification still fails.** Automatic selection filled both archived grids without consulting the source-audit labels. Both have two adjustable entries, six fixed entries and four assignments. The original gate requires eight valid pairs per build. Eight historical judgments are still unavailable.

[Metrics](summary.json) · [37 historical decisions](history.json) · [69 earlier objects](legacy.json) · [Grid 1 and retained wording](fresh1.json) · [Grid 2 and retained wording](fresh2.json)

## What changed

[Safeguards](../../crossword/safeguards.py) apply to both clues, including approved text and repairs. The existing creator and reviewer remain in place. For the local generator, the code reconstructs the cited sentences from the matching article, verifies their IDs, topic, source and answer, then checks each clue for unsupported numbers, names, family relationships, certainty, definitions, actor/character errors, ambiguous or incorrect name parts, missing context, units and leakage. A rival exclusion must be supported by that clue or independently resolved by a specific source phrase or name position. A number borrowed from a sibling clue fails the check. The original historical reviewer read the full article, so the historical replay uses its complete sentence index.

Both generated styles are kept when independently usable and sufficiently distinct. Otherwise keep the valid singleton. A full-grid check removes clues exposing another answer as a whole word. Self-leakage also checks substrings after stripping punctuation and obvious singular stems. Missing, malformed or infrastructure responses remain unavailable and cannot themselves trigger repair or fallback.

For a new build, a single repair pass can address defective styles from at most three stories, with empty entries first. Each repair receives the original outcome and the retained sibling. The same checks run after repair. The offline replay uses the actual archived repair history and generates no replacements by inference. Future repair choices may differ.

If no generated style survives and both outcomes are evaluable, [one source mask](../../crossword/masking.py) can be used. It must reconstruct a verified sentence, pass the length, readability, context, competing-fill and leak checks, and share the answer plus an adjacent content token with the headline. Failure of that first proposal ends recovery. A mask has separate provenance and occupies only the fixed direct slot. No player saw it and it contributed no learning observation.

## Archived results

| Comparison | Before safeguards | After safeguards |
|---|---:|---:|
| Historical known negatives accepted, complete cases | 8/21 | 0/21 |
| Historical positives retained, complete cases | 8/8 | 7/8 |
| Historical pair acceptance precision | 8/16 | 7/7 |
| Historical unavailable pairs | 8/37 | 8/37 |
| Earlier 4a judged negative pair records accepted | 9/11 | 0/11 |
| Earlier 4a judged positive pair records retained | 9/9 | 6/9 |
| 4a.1 defective final generated clues accepted | 10/10 | 0/10 |
| 4a.1 fair final generated clues retained | 20/20 | 17/20 |

**Historical set.** Of 37 pairs, seven kept both clues and eleven retained one machine-approved clue. Eleven complete pairs kept neither and eight were unavailable, including six known negatives. The indirect TRAILER clue lost approval because the reviewer used the direct clue's 71.2 million figure to distinguish it. The two missing positives are ROHIT and ISRAR. At least one must survive, and all six missing negatives must be rejected, for the original threshold of at least 8/10 positives and 0/27 false accepts. A singleton or mask cannot rescue a historical pair decision.

**Earlier 4a builds.** All 69 raw records were accounted for. Five had invalid word shape, 30 other structural exclusions remained excluded, 14 had no reviewer judgment and 20 had a pair decision. Old decisions lack per-clue rival fields. The deterministic checks on these records use the cited sentences and never infer missing individual approvals. Three valid pairs were lost, EUROPEAN, MULDER and IST, because their wording went beyond locally cited numbers or names, or lacked shared source anchors. Records can recur across builds. Do not pool these results with the 37-pair benchmark.

**4a.1 layouts.** All 30 nonempty final variants were reviewed positively upstream. Two final abstentions remained distinct. The three earlier replaced texts included two structural failures and one semantic rejection and are traced separately. All ten known defective approvals were blocked. Three additional source-fair direct clues revealed a different answer on that grid, so the 17/20 retention includes three layout exclusions. TRAILER revealed KHAN, FINAL revealed RUNS and SQUAD revealed AFRICA. Every remaining generated clue passed the prior source audit. Each mask matched a previously audited source, answer and sentence fingerprint.

| Measure | Grid 1 | Grid 2 |
|---|---:|---:|
| Fair coverage before recovery | 6/8 | 7/8 |
| Generated variants retained | 8/16 | 9/14 |
| Entries supplied by generated wording | 6 | 7 |
| Fixed masks | KHAN, RUNS | AFRICA |
| Final audited coverage | 8/8 | 8/8 |
| Adjustable entries | ACCESS, FINALE | EETHA, FILM |
| Fixed entries | 6 | 6 |
| Legal assignments checked | 4/4 | 4/4 |

KHAN had ambiguous name parts and an unsupported relationship, RUNS confused a unit with the quantity and leaked its stem, and AFRICA described a whole region. All three received masks despite prior reviewer approval. The original two layouts retain eight distinct sources, answers and connectivity with at least two entries per main topic. The supplied validator checked all eight assignments using empty in-memory play fixtures. These are layout checks only.

**Limits.** This is a retrospective regression check. The known examples informed the rules, including checks for unsupported clauses, compounds, ambiguous name parts and exclusions that cite a different clue. No fresh accuracy estimate follows from zero observed false acceptances. Exact-word checks miss paraphrased contradictions and can reject good paraphrases. All three masks contain answer context visible in headlines and may be easy. Two choices per grid give just four assignments versus 256 for a fully adjustable grid. No gameplay, prior adjustment or optimiser change was made.

## January 2 qualification procedure for review

No live execution is authorized by this report. The January 1 saved balance remains five Groq requests and 10,752 tokens under the project ledger. Before any later authorized run verify actual provider windows and unrelated usage. Protect **80 calls and 160,000 tokens** for five training dates and keep Cloudflare unused during qualification. Use a fresh qualification ledger after replenishment. Do not remove, reset or count old responses as fresh. See the [previous budget](../offline4/readiness.md).

The earlier full 4a builds took 15 + 14 = **29 requests**. Repeating them would exceed 20. The reduced 4a.1 route took 8 + 6 for generation and review, while its full historical audit added nine more. This plan reuses the 29 complete judgments, rechecks only two malformed groups, and uses the existing locally selected, eight-entry generation path.

| Phase | Maximum calls | Phase token ceiling | Prior calls / billed tokens | Prior peak reservation |
|---|---:|---:|---:|---:|
| Missing groups 1 and 2 | 2 | 10,000 | 2 / 5,869 | 9,425 |
| Development build 1 | 8 | 16,000 | 8 / 12,343 | 14,981 |
| Development build 2 | 8 | 16,000 | 6 / 10,830 | 13,276 |
| Combined | **18 planned** | **40,000 hard cap** | **16 / 29,042** | |

Phase ceilings share the 40,000-token limit. Two of the 20 available calls remain unallocated. The prior 8,000-token historical plan could not admit the second call. Its reservation was 6,567 after a 2,858-token first bill. Reserve 10,000 for history and initially 15,000 per build. Unused history capacity can cover up to 1,000 extra per build without exceeding the global cap. The replay fits the changed limits, with 10,958 tokens of projected headroom. Billed usage may differ when the repair targets change.

1. **Preflight and lock.** Run the offline checks. Verify the provider's remaining request allowance and the current-day ledger. Use the protected [budget check](../../crossword/budget.py) with the [phase limits and reservation replay](../../crossword/guard_report.py). Charge prior usage and missing bills conservatively. Require that a new reservation leaves the training allocation untouched. Pace at the recorded 10 requests and 8,000 tokens per minute or the lower current limit. A minute counter cannot establish daily token availability.
2. **Complete historical coverage first.** Reissue only the eight unavailable pairs in their two original groups, preserving the answer, article, clues and reviewer criteria. Require nonempty rival fields with the existing NONE convention. Retain the old failures separately. Stop on another missing verdict, any accepted negative, fewer than eight accepted positives or a changed decision protocol that would invalidate reuse. Do not spend build quota on a failed history gate.
3. **Lock both new development layouts before generation.** Stay on the cached 16 December corpus. Use the two recorded seeds and the local shortlist. Precheck eight distinct sources, topic mix, legal grids, cross-leakage risks and the availability of genuinely new generation requests. Exclude exact archived generation requests from fresh qualification. If fresh layouts are unavailable within the same bounded pool, stop. No best-of selection.
4. **One guarded build at a time.** Use the existing two batches of four entries, selective batched review and at most one batched repair for up to three stories. Count every generation, review, repair and repair review against the same eight-call phase cap. Stop before a request would breach any ceiling. If more than three entries already need repairs to provide pairs, the original qualification gate is unreachable within the permitted repair bound. Do not buy further repairs or a second build after a definitive gate failure.
5. **Audit after locking.** Require eight valid two-style entries on each grid with all original constraints. Report fixed entries separately. Check all assignments and source evidence. Preserve unavailable rows and all failures. Stop for approval before any training freeze or use of official dates, even if both builds pass.

## Reproduce offline

The command below uses the cached development corpus, archived responses and local metering records. It has no live flag. A successful process means the report was computed. See the separate qualification fields in [summary.json](summary.json).

~~~powershell
& .\.venv\Scripts\python.exe -B -m crossword.guard_report
~~~

The complete offline suite passed 143 tests including 19 new checks and a synthetic generator/reviewer integration run. The original sample and development checker fixtures passed. Sources are [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Individual article links and the retained generated or masked wording are recorded in the grid files.
