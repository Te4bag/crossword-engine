# Batch 4a · Autonomous pipeline qualification

**FAIL for unattended training.** In the historical audit the claim verifier retained all ten approved pairs but also accepted 21 of 27 rejected pairs. The known-negative threshold was zero. All 37 decisions were complete, so reviewer failure to identify defects explains the miss on this gate.

[Historical verdicts](history.json) · [Fresh build 1](build1.json) · [Fresh build 2](build2.json) · [Source audit](source_audit.json) · [Metrics](summary.json) · [Metered requests](usage.json)

## Historical audit

| Recorded decision | Approved by pipeline | Rejected by pipeline | Unavailable |
|---|---:|---:|---:|
| Approved (10) | 10 | 0 | 0 |
| Rejected (27) | 21 | 6 | 0 |

False acceptance was **77.8%**, false rejection **0%** and acceptance precision **32.3%**. The 26 original objects yielded 7 true accepts, 14 false accepts and 5 true rejects. The 11 repairs yielded 3 true accepts, 7 false accepts and 1 true reject. The [recorded review](../b2/review.json) used the earlier standard on shared facts. Under the revised standard only paraphrases without meaningfully different routes fail for repetition. Removing the one repetition negative from the denominator still leaves 20/26 false accepts.

| Primary human defect | False accepts | Example |
|---|---:|---|
| Ambiguity or missing context | 7/7 | GILL was among multiple run scorers. |
| Unsupported or outside facts | 8/11 | ARCHERY adds a definition absent from the report. |
| Quantity, scope or certainty | 4/5 | CBAM turns a concern about regulations collectively into a claim about one mechanism. |
| Role or entity | 1/3 | JITENDRA names the character. The judge correctly identified the actor as Mohit Raina and still approved the pair. |
| Repeated fact | 1/1 | KIRAN uses the same marriage to identify the answer twice. |

The answer-aware judge often explained how the answer related to the story without testing whether each clue uniquely identified it. The earlier blind filter made 18 false accepts and 3 false rejects. Prompt, tasks and grouping changed, so this comparison cannot isolate the effect of exposing the answer.

The original 15 structural exclusions are separate. The one surviving rejected object reproduced the KING substring leak. Fourteen retained only their reasons. No missing candidate text was reconstructed.

**Historical selective simulation.** Reusing the full audit decisions for provisional layouts required nine pair lookups and no repairs. Five of eight entries on the resulting legal grid were historical negatives. Layout search used source casing to approximate missing type tags for legacy objects. This simulation illustrates the risk of relying on geometric feasibility. It does not measure the decisions a different batch composition would produce.

## Method

Only 16 December 2026 articles were eligible. Story grouping used locked seeds 16122026 and 16122027. We numbered local source sentences and resolved evidence IDs back to exact character offsets. A single cited fact was eligible. Generation requested the answer and fact IDs before clue wording within one structured call per story group. The pipeline verified references, whole-word presence, schema, length, leakage, distinct text and duplicates. It flagged quantities, modality and name parts for the judge. A valid offset establishes a real source span, not entailment of every claim.

The seeded backtracker required eight different answers from eight distinct sources, at least two per main topic, names and common words, connectivity and legal crossings. A provisional grid triggered review in groups of up to three new pairs. The judge received the proposed answer, clues and full source text. Reference decisions and player outcomes were withheld. A rejection removed that pair and prompted a new search. Recovery allowed one targeted repair per deficient story, at most three repair calls, and one same-day expansion of up to four additional articles. A 35,000-node limit distinguished exhausted search from infeasibility.

A malformed, incomplete or failed request leaves its affected candidates unavailable. It cannot produce a semantic rejection or a quality repair on that basis. Skipped reviews and budget or grid failures are reported separately. Actual calls are cached by signature. No gameplay was requested.

## Fresh candidate qualification

Both builds ran to completion without intervention. Both used all three repair slots and one same-day expansion of four stories. The order of the initial eleven stories differed. One original generation request and one pair judgement were reused across builds. They are related samples of one day.

| Metric | Build 1 | Build 2 |
|---|---:|---:|
| Stories attempted including expansion | 15 | 15 |
| Objects generated / stories represented | 38 / 15 | 31 / 13 |
| Passed structure / stories represented | 15 / 8 | 19 / 11 |
| Structural retention | 39.5% | 61.3% |
| Pairs with an automated verdict | 10 | 10 |
| Approved / rejected / skipped | 9 / 1 / 5 | 9 / 1 / 9 |
| Reviewer failures | 0 | 0 |
| Creator request failures | 0 | 1 |
| False accepts on judged negatives | 4/5 | 5/6 |
| False rejects on judged positives | 0/5 | 0/4 |
| Passed post-lock source audit, including skipped pairs | 7/15 | 6/19 |
| Distinct acceptable sources (sports, entertainment, current affairs) | 5 (2, 1, 2) | 5 (2, 1, 2) |
| Legal connected grid | Yes | Yes |
| Selected pairs that passed source audit | **4/8** | **4/8** |
| Feasible eight-story grid using audited passes only | **No** | **No** |

**How to read the fresh labels.** I checked all 33 unique structurally eligible pairs against their articles after their build locked, with the reviewer verdicts and selected status hidden. I counted a shared fact as acceptable when it supported sufficiently distinct routes. This is a separate qualitative audit by the implementing assistant, without a second human annotator. It is weaker evidence than the recorded reference labels. [The reasons](source_audit.json) are keyed to the exact candidate hashes. The same MOHIT pair occurred twice, so the 20 judged rows correspond to 19 unique decisions. Eight of ten unique audited negatives were approved. Two valid but unreviewed alternatives per build contributed to the pool checks. Skips did not count as rejections.

### Selected entries

| Build | Passed source check | Failed source check |
|---|---|---|
| 1 | MULDER, JAWAN, KANT, MODI | MUMBAI asks for a whole franchise. WRESTLING invents a definition. QAZI has several rivals. MOHIT and RAINA both fit the five-letter slot. |
| 2 | IST, NDTV, DUTY, GONDIA | KING adds royal-rank wordplay. SUPREME turns planned action into completed action. TEXTILES shares both identifiers with other sectors. ISRAR adds an unsupported bowling classification. |

The original validator accepted both layouts with either set of clue texts using empty in-memory play fixtures for geometry checks. No play data was written or simulated as evidence. The generator also labelled MUMBAI and GONDIA as common words. The latter's clues are grounded but its type is wrong. Track type separately from clue correctness before relying on the vocabulary mix.

### Why candidate supply fell short

- **Format loss.** The two builds had 30 invalid-answer exclusions, four answer leaks and one missing answer in the cited facts. Offline, converting single ASCII words of valid length to uppercase and repeating the other per-object checks would recover 14 and 8 structurally eligible objects respectively, adding six and two sources. Some are repeated proposals. Their semantic quality is unknown. Nothing was reinserted into either grid.
- **Grounding loss.** Even counting the unreviewed alternatives, only five sources per build had an acceptable pair. A perfect filter on these pools would still fall short by three stories, including one entertainment story. The generated words sometimes name the reporting outlet or a fragment of an organization. Requiring two facts would discard acceptable material too. Four passing rows over the two builds used a single cited sentence, which can itself contain multiple facts.
- **Review loss.** The judge checked supporting associations but often missed rival answers, unsupported modifiers and the requested entity. Historical GILL and fresh QAZI show the same problem. Both fresh semantic rejections agreed with the source audit. Correct rejections were too rare.
- **Operational loss.** One Build 2 creator repair returned HTTP 400. No candidate or verdict was attributed to it. Two expansion stories in that build returned empty lists. These are abstentions. The first response was retained in every case.

## Cost and capacity

Before live execution, a metadata GET provided no limit counters. The previous inference header had 81 requests left. Counting all 34 prior requests against the published 100, with 64,546 known tokens and 8,000 reserved for an earlier unmetered failure, left 66 calls and an estimated 127,454 tokens before other account activity. The 4a ceiling was 42 calls and 104,000 tokens. The first and last live headers showed 85 and 48 daily requests remaining. These counters replenish over time. Groq's remaining token header describes the minute window. There was no account-wide daily token balance.

| Workload | Requests | Reported tokens | Reasoning included | Budget incl. missing usage reserve | API seconds |
|---|---:|---:|---:|---:|---:|
| All 37 historical pairs | 9 | 17,494 | 2,557 | 17,494 | 13.44 |
| Build 1 | 15 | 26,085 | 4,315 | 26,085 | 22.30 |
| Build 2 | 14 | 23,403 | 4,804 | 27,121 | 22.93 |
| **Total** | **38** | **66,982** | **11,676** | **70,700** | **58.67** |

The unmetered repair has a 3,718-token reservation. This is an estimate, not a bill. The live span including pacing and intervening work was about 9.5 minutes. No Cloudflare calls were made.

Selective review used four requests per build, consuming 7,693 and 6,698 tokens respectively. At three pairs per request, fully packed review of all eligible rows would require five and seven requests before reuse. Selection and caching together saved about four review requests across the builds. This comparison holds the generated pools fixed and assumes ideal packing.

**Capacity is conditional.** A five-date projection at the larger observed per-build request count and reserved token volume is 75 calls and 135,605 tokens, before allowing for cold caches and different article lengths. The approved hard planning envelope remains 80 calls and 160,000 tokens, leaving 20 calls and 40,000 tokens under the [published Groq limits](https://console.groq.com/docs/rate-limits) in an otherwise unused window. Verify actual remaining capacity before future execution. Even sufficient quota would not fix the quality failure. No training or evaluation data was opened.

## Targeted corrections for review

1. **Recover avoidable formatting losses first.** Uppercase only a single ASCII word of legal length before full validation. Preserve the raw object, deduplicate after normalization, and log how many additional *distinct* candidate sources survive semantic review. Never truncate or silently split a multiword answer.
2. **Improve the input to review.** Supply a local list of eligible article words with sentence references, rank by ability to form a grid and prioritize missing topics and common vocabulary. Require an event anchor and a stated name part where a rival fits. Keep the approved single-fact exception. Verify source support for specific modifiers, reported uncertainty and numerical scope before review.
3. **Test rivals directly.** Require the reviewer to identify the strongest competing answer for each clue and the reported detail that rules it out. Check named-person tokens of the same length, lists and team fragments locally. Do not treat the judge repeating a claim as evidence. Preserve the full historical and fresh failures as regression cases. Requalify against unseen development examples before deployment. Do not increase the current inference ceiling to compensate.

## Reproduction

The [historical audit](../../crossword/audit4.py), [builder](../../crossword/build4.py) and [offline report](../../crossword/report4.py) require the local development snapshot, existing project ledgers and cached replies for offline reproduction. The report uses the locked source audit as evaluation input only. The builder preserves completed builds. The following commands make no new requests.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m crossword.audit4
& $python -B -m crossword.build4
& $python -B -m crossword.report4
~~~

Articles are [AllIndia.news originals](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source URLs accompany the candidates. Reference markers were removed and clue variants generated from the reports.
