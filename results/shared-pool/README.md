# January 2 · Five-round training readiness

**Implementation and offline verification passed. Awaiting approval for official training.** No provider requests or official updates were made. Previous [historical and fresh failures](../jan2/README.md) and [development inspection](../evidence/README.md) stand. No new qualification campaign was performed.

## What is ready

The [daily builder](../../crossword/daily_pool.py) derives one-word answers and reconstructible masks from same-day reporting, checks context and rivals, then screens optional variants individually before CSP search. A valid singleton is playable. Masks use the answer length. The builder favors body wording and uses a headline blank only with corresponding body evidence. Optional natural wording may replace a direct mask or add an indirect route. Candidate selection has no access to scores, model weights or historical judgments.

Up to 12 seeded searches per article pack use the existing CSP, with 35,000 nodes per draw. They vary visibility, including one draw favoring highly available answers. Source, topic and word-type diversity are preferences. The relaxed search permits a second entry from one story only for separate facts. Partial boards prune cross-clue leakage. Duplicated answer sets are discarded. The first retained grid favors source coverage, topic balance, word mix, fewer headline blanks, crossings and adjustability. Further choices maximize their minimum differences from already selected answer sets and reader availability counts, with quality breaking ties. The final pool contains one to six grids. No complete grid triggers a single same-day expansion. If that fails, the run stops before play.

The [selection code](../../crossword/pool_selection.py) calls the existing exact optimizer for every grid and wording assignment. The objective, priors, regularization, game, reader permissions and fixed player are unchanged. Tied objectives favor more adjustable entries and then deterministic order. The [runner](../../crossword/runner.py) locks the entire pool, pack, source evidence and pre-play selections. The [journal](../../crossword/rounds.py) commits one validated update per round from adaptive play alone. No manual adjustment between dates.

## Offline verification

**202/202 tests passed.** All five synthetic puzzles, the supplied sample and the existing development puzzle passed the original checker. Replaying the synthetic command left both published JSON files byte-identical. [Integration tests](../../tests/test_shared_pool.py) also drove the candidate-first path on five invented dates using fake generation, checked single-grid fallback and expansion, stopped optional spending at the protected quota, and rejected mutation of an unplayed alternative.

The published [synthetic log](improvement.json) uses two invented answer sets per date, each with eight adjustable entries, to exercise 512 choices per round. It is a separate fixture from the candidate-first integration tests. [Synthetic final state](final.json) records five updates and 120 simulated attempts.

| Round | Latest update changed selection on this pack | Versus frozen, answers replaced | Versus frozen, shared answers reworded |
|---|---|---:|---:|
| 1 | No previous update | 0 | 0 |
| 2 | Yes | 0 | 5 |
| 3 | Yes | 1 | 6 |
| 4 | No | 0 | 1 |
| 5 | Yes | 0 | 3 |

The previous model is the model just before the latest update, applied to today's identical pool. Frozen always uses the initial prior. This distinguishes the influence of the last update from cumulative decisions and from changes in news. Frozen and previous predictions are counterfactuals during training. Only the selected adaptive puzzle receives actual play. Synthetic results verify the mechanism and cannot establish improvement on real news.

## Execution after approval

From the project root in PowerShell, the exact official command is

~~~powershell
& .\.venv\Scripts\python.exe -B -m crossword.runner --training --live
~~~

The five dates are December 21–25, 2026 in chronological order, with seed 16122026. The runner writes its configuration, journal, per-date inputs, choices, attempts and puzzles under `runs/training/`. It updates `improvement.json` after each committed round and produces `final.json` after round five. Use the same command to resume an interrupted run with intact checkpoints. Missing, uncertain or malformed player responses must never be treated as misses or rerolled. A pending player request requires investigation. No argument defaults to live mode.

For the synthetic demonstration only, run

~~~powershell
& .\.venv\Scripts\python.exe -B -m crossword.runner
~~~

## Budget and limitations

| Provider | Bound for five dates | Basis |
|---|---|---|
| Groq GPT-OSS-120B | Up to 20 optional requests, 80,000 planned token cap | Four requests and 16,000 tokens per date, up to four candidates per request. No review or repair calls. |
| Cloudflare Gemma 4 26B A4B IT | 65–120 attempts for five complete dates | Three readers, stopping at 3/4/6 successive misses or eight attempts each. No extra frozen games in training. |

The local January 2 Groq ledger shows 9 earlier requests and 19,191 tokens. The last header reported 80 remaining requests. The new ceilings are within the protected 80 requests and 160,000 tokens. The client checks estimated reservations before requests and reconciles reported charges and limits. Unavailable optional wording ends that date's optional generation. At 3,000 input tokens and 1,024 output tokens per call, the player stress estimate is 6,624 neurons for 120 calls or 7,949 including 20% sizing headroom. The actual call cap remains 120. The runner checks the rendered prompt size and reconciles reported usage against 10,000 neurons. Larger reading packs can cost more. Both local credential settings were present. No live authentication, quota or freshness claim was verified.

Source reconstruction cannot guarantee every clue will read well. The number of eligible grids and optional variants, actual forecast spread, provider reliability and learning effects on real play are unknown until execution. A single fixed grid offers no choice that day. Its scored attempts still inform later dates. Report these limitations in the final evaluation.
