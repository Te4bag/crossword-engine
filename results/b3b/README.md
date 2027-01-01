# Batch 3b · How much can wording control difficulty?

**One clue can put this grid in range, but the directness label is a weak predictor.** Only three of 24 matched attempts changed correctness. Every assignment reaching the three-reader target on the saved states relied on the same indirect RANGBAAZ clue. There is enough evidence to keep a clue-only benchmark. Reliable control across dates remains unproven.

**Unattended review failed qualification.** One reviewer admitted 18 of 27 rejected pairs. The stricter version admitted none of the ten approved pairs. Neither produced a usable grid from the available historical decisions and repairs.

[Matched guesses](matched.csv) · [All 256 shared assignments](assignments.csv) · [New player usage](player_usage.csv) · [Review metrics](qualification.json) · [Generation probe](generation.csv)

## Matched wording experiment

On the [16 December development puzzle](../b2/README.md), we verified the [recorded reviews](../b2/review.json) against the complete original candidate groups and confirmed all eight selected entries had two approved clues. We reproduced all 24 labelled A request signatures, reused their original replies and sent one alternative per state. Only the clue text changed. The label, permitted reading, clue topic, date, length, revealed letters and provider settings stayed fixed. No other guesses, state transitions or retries were requested.

The table reads **indirect → direct**, regardless of which wording was originally played. Availability means a case-insensitive whole-word match in any headline or body actually supplied to that reader.

| Answer in permitted reading | Indirect | Direct | Gain | Loss | Both correct | Both wrong | Net change |
|---|---:|---:|---:|---:|---:|---:|---:|
| Present | 16/18 | 17/18 | 2 | 1 | 15 | 0 | +5.6 pp |
| Absent | 2/6 | 2/6 | 0 | 0 | 2 | 4 | 0 pp |
| All | 18/24 | 19/24 | 2 | 1 | 17 | 4 | +4.2 pp |

**Six guesses changed. Three changed correctness (12.5%).** The other 18 guesses were identical. In the separate original → alternative comparison, original wording scored 20/24 and the complete swap scored 17/24. All three flips were losses in that direction. The original mix already contained the easier wording for both responsive entries.

| Reader and turn | Answer | Pattern | Indirect guess | Direct guess | Answer present |
|---|---|---|---|---|---|
| Sports 2 | KANT | `___T` | DATT | DIET | No |
| Sports 4 | RANGBAAZ | `R_______` | RANGOON | **RANGBAAZ** | Yes |
| Sports 5 | ISRAR | `___A_` | **ISRAR** | SIRAJ | Yes |
| Entertainment 3 | KANT | `___T` | DATT | DIET | No |
| Entertainment 5 | ISRAR | `___A_` | KHAN | SHAMI | No |
| Current affairs 8 | RANGBAAZ | `R_______` | RAJNIKANTH | **RANGBAAZ** | Yes |

RANGBAAZ's direct clue names ZEE5 and the premiere date. Its indirect clue refers to a cult franchise. Both off-topic readers missed that wording despite headline exposure. ISRAR's indirect clue names Abbottabad and 91 runs. Its direct clue mentions three early wickets without naming the match. Even the in-topic reader gave SIRAJ. These edits changed identifying details as well as the assigned style. The intervention controls for the answer but cannot isolate a universal directness effect.

### Attainable scores with the states held fixed

We enumerated one common clue per answer across all readers. The other six entries never changed correctness, so two choices account for every distinct score vector.

| RANGBAAZ | ISRAR | Sports | Entertainment | Current affairs | All in range | All splits | Four–four | Best balanced |
|---|---|---:|---:|---:|---|---:|---:|---:|
| Direct | Indirect | 7 | 6 | 7 | No | 64 | 20 | 6 |
| Direct | Direct | 6 | 6 | 7 | No | 64 | 15 | 6 |
| Indirect | Indirect | 6 | 6 | 6 | Yes | 64 | 15 | 6 |
| Indirect | Direct | 5 | 6 | 6 | Yes | 64 | 20 | 6 |

Sports ranged from **5 to 7**, entertainment stayed at **6**, and current affairs ranged from **6 to 7**. Total scores ranged from **17 to 20**. All three reached 5–6 in 128/256 assignments, 35/70 four–four splits and 12/24 splits tied under Batch 2's headline-first, topic-second balancing rule. These are counts of possible assignments using observed answers. They are neither independent games nor a forecast of success for an unseen puzzle.

A changed solve could remove a later crossing, alter ordering or cause an earlier stop. For example, sports saw the A in ISRAR after solving RANGBAAZ. Keeping that A after a hypothetical RANGBAAZ miss makes the limitation concrete. No alternative trajectory was played. This experiment used the original label. The approved unlabelled renderer reproduced all 24 archived [condition B](../b3/README.md) signatures on the original clues. Alternate wording under that renderer remains unobserved.

## Difficulty representation

| Headline visible | In topic | In reading | States | Direct | Indirect | Both styles pooled |
|---|---|---|---:|---:|---:|---:|
| Yes | Yes | Yes | 5 | 5/5 | 5/5 | 10/10 |
| Yes | No | Yes | 10 | 10/10 | 8/10 | 18/20 |
| No | Yes | Yes | 3 | 2/3 | 3/3 | 5/6 |
| No | No | No | 6 | 2/6 | 2/6 | 4/12 |

- Literal availability separated **33/36** from **4/12** across both variants. The original 18/18 fell to 15/18 with alternative wording. The absent successes were MODI twice per style. Presence does not guarantee retrieval and absence still permits prior knowledge.
- Headline visibility alone separated 28/30 from 9/18. Topic match separated 15/16 from 22/32. Topic is a proxy for access, and personal familiarity was never measured. A headline mention, an incidental body mention and a passage with the identifying fact can differ in usefulness.
- Here availability equals **headline visible OR in topic** on all 24 states. Including all three predictors would implicitly fit an interaction because OR = H + T − H×T for binary H and T. A fourth H×T term would be exactly redundant here. On other dates an off-topic answer could occur in an unrelated accessible body. Compute availability from the actual pack, without adding it to the player's prompt.
- In Batch 3, direct clues appeared 66.7 points better on hidden answers. With same-answer comparisons, visible answers scored 15/15 direct versus 13/15 indirect (+13.3 points), and hidden answers 4/9 versus 5/9 (−11.1 points). The earlier pattern did not survive matching on this puzzle. Each difference comes from one entry. The [earlier pilot](../../decisions.md) used different players and prompts on the same date.

**Learning recommendation, pending review.** Keep a regularized pooled model and an unchanged D07 reference. Compare a smaller model replacing headline and topic with one actual-availability indicator, retaining directness and revealed fraction. Log all three access measures, source of the match and clue specificity. Shrink directness and crossing effects toward zero without imposing a positive sign. Defer interaction and proper-name terms. A maximum of 40 distinct training entries makes additional slopes expensive. Compare predictions made before each training update using log loss or Brier score and target distance by date. Do not train on these diagnostic replies or select features on the held-out dates.

**Selection recommendation.** Keep shared fixed grids and clue-only optimization for the first comparison. Check the predicted minimum and maximum reachable scores over shared assignments each date, alongside realized scores and the number of entries driving changes. Prefer specific, fair clues even if vague clues happen to lower scores. Revisit constrained answer selection if feasible wording repeatedly misses the target or has negligible range across dates despite adequate reviewed alternatives. Preserve topic, grounding, diversity and grid constraints in any such comparison. This single grid provides no matched evidence about switching answers.

## Player and reproducibility

The Cloudflare preflight used 2,622.35 recorded project neurons plus a 1,324.81 stress allowance for 24 new requests, below the [10,000 daily allowance](https://developers.cloudflare.com/workers-ai/platform/pricing/). All 24 parsed. The provider reported **40,628 input tokens, 194 output tokens and 374.64 neurons**, bringing recorded project use to 2,996.99 neurons. Other account usage is unknown. Gemma 4 26B A4B IT used temperature zero, thinking requested off, the original 1,024 output cap, JSON guess schema and 90-second timeout. Seed 16122026 shuffled the alternative calls. The new reviewer output allowance applies only to Groq.

See [automated review, generation and budget evidence](reviewer.md). With the original private development snapshot and run files, these commands rebuild the tables offline. They require no fresh inference.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m crossword.intervention
& $python -B -m crossword.qualification
& $python -B -m crossword.qualification --evidence
& $python -B -m crossword.qualification_report
& $python -B -m crossword.generation_check
~~~

The last command reports the preserved automated review failure and exports unscored rows. Raw replies stay in ignored project logs. [Source articles and evidence](../b2/candidates.json) derive from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reference markers were removed. Clues were generated and reviewed against the articles.
