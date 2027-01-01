# First development crossword · 16 December 2026

**PASS** — The supplied validator accepted [dev-1.json](dev-1.json). All three readers played this same puzzle once. One reader reached the five-to-six target. The other two each solved one word above it.

| Reader | Solved | Attempts | Misses | Gave up | Target | Neurons |
|---|---:|---:|---|---|---|---:|
| Sports | 7 | 8 | 5A | No | Above | 102.83 |
| Entertainment | 6 | 8 | 5A and 7A | No | Hit | 177.36 |
| Current affairs | 7 | 8 | 7A | No | Above | 94.47 |

## Puzzle and assignment

~~~
##TRAILER
###A####O
M##N####H
O##G####I
D##B#KANT
ISRAR#L##
###A#KING
###Z##A##
#########
~~~

| ID | Start (row, col) | Answer | Style | In any headline | Clue |
|---|---|---|---|---|---|
| 1A | 1, 3 | TRAILER | Indirect | Yes | Short preview clip released on YouTube ahead of a film's launch |
| 2D | 1, 4 | RANGBAAZ | Direct | Yes | New crime series season debuting on ZEE5 on December 18 |
| 3D | 1, 9 | ROHIT | Direct | Yes | Player who scored 179 runs in the Bengaluru ODI. |
| 4D | 3, 1 | MODI | Direct | No | Indian prime minister who attended the signing in Brussels |
| 5A | 5, 6 | KANT | Indirect | No | Surname of the Supreme Court head who led the three‑judge bench. |
| 6D | 5, 7 | ALIA | Indirect | Yes | The star who shared the story with Harper's Bazaar India |
| 7A | 6, 1 | ISRAR | Indirect | No | Batsman who made 91 in Abbottabad's second innings |
| 8A | 7, 6 | KING | Direct | Yes | Title of the movie being promoted on the Burj Khalifa |

The first legal grid in seeded search order used eight distinct stories, including two about the same film. Seven answers are names or titles and one is a common noun. Once the grid was fixed, all 70 four–four assignments were compared. The first criterion minimized the difference in headline-visible counts across the groups. Five visible answers forced a 3–2 split. The second minimized total absolute topic-count differences. Each group had two entertainment, one sports and one current-affairs clue. Seed **16122026** selected among 24 tied assignments in sorted word-ID order. See the [assignment record](assignment.json).

## Complete plays

Each cell shows **word · visible letters · guess**. A bold guess is incorrect. Each reader started with a fresh board. Correct guesses alone revealed letters. Order used the highest fraction revealed, then topic match, then seeded order. No reader reached their consecutive miss limit of 3, 4 or 6.

| Turn | Sports | Entertainment | Current affairs |
|---:|---|---|---|
| 1 | 3D `_____` ROHIT | 1A `_______` TRAILER | 4D `____` MODI |
| 2 | 5A `___T` **DATT** | 3D `R____` ROHIT | 7A `I____` **ISHANT** |
| 3 | 1A `______R` TRAILER | 5A `___T` **DATT** | 5A `____` KANT |
| 4 | 2D `R_______` RANGBAAZ | 2D `R_______` RANGBAAZ | 6D `A___` ALIA |
| 5 | 7A `___A_` ISRAR | 7A `___A_` **KHAN** | 8A `_I__` KING |
| 6 | 4D `___I` MODI | 8A `____` KING | 3D `____T` ROHIT |
| 7 | 8A `____` KING | 6D `__I_` ALIA | 1A `______R` TRAILER |
| 8 | 6D `__I_` ALIA | 4D `____` MODI | 2D `R_______` RANGBAAZ |

[All 24 trace rows](traces.csv) include the clue, pattern, answer, guess, streak, running score, access, token counts, reported neurons and elapsed seconds. Gemma 4 26B A4B IT on Cloudflare returned 24 valid structured replies in 24 calls with thinking requested off. There were no rerolls, parser failures or transport failures. KHAN and ISHANT were valid single words with the wrong length, scored as misses. Gameplay used 40,628 input tokens, 195 output tokens and 374.66 reported neurons. A separate synthetic format check used 44 tokens and 0.62 neurons.

## Candidate review and recovery

Groq GPT-OSS-120B generated quote-backed pairs for all 11 stories. Three original calls came from B1c.6. Eight new calls plus four repairs used 14,269 tokens. Across all 15 original and repair calls, consumption was 17,312 tokens including 2,726 reasoning tokens.

| Stage | Structurally valid pairs | Rejected at review | Kept | Structural rejections |
|---|---:|---:|---:|---:|
| Original | 26 | 19 | 7 | 14 |
| Repair | 11 | 8 | 3 | 1 |

The 10 eligible pairs covered nine stories. NARANG and DUBAI remained eligible but were not chosen by the grid search. The four repairs received the original article, the available rejected pairs and reasons. No further articles were needed.

| Story | Original exclusions after structural checks | Repair exclusions |
|---|---|---|
| Bengaluru ODI | GILL could refer to several scorers. SIRAJ lacks identifying match context. | — |
| Commonwealth Games | ARCHERY, BADMINTON and WRESTLING use definitions outside the report. | SHOOTING and SQUASH do not distinguish the returning sports clearly enough. |
| Silver Division final | WHITES asks for the team but gives only part of its name. | — |
| Dubai promotion | BURJ adds fireworks. REEL uses an unrelated spool definition. | KHAN treats a tentative venue as certain. |
| Overseas sales | ANAND adds an unsupported surname meaning. | ANAND repeats that issue. CANADA miscounts markets. KING failed the substring check in “bookings”. |
| Trailer record | KHAN adds an unsupported claim about titles. | — |
| Crime series | JITENDRA confuses actor and character. BABA attributes variant spelling to the wrong word. | — |
| Bhatt interview | KIRAN repeats the same fact. RANBIR makes an unsupported city claim. | — |
| Reality finale | BIGG lacks context. SCOUTOP and YUNG have several plausible alternatives. | SALMAN adds a franchise. COLORS generalizes beyond one broadcast. LAKH misstates the amount. |
| Court judgment | ZEN introduces an outside description of meditation. | — |
| EU trade | CBAM attributes a broader regulatory concern to one measure. | — |

The first generator retained only reasons for 14 structurally rejected items, including eight malformed objects, three non-verbatim quotes, two answer leaks and one missing answer in evidence. Their original text is unavailable. All repairs were preserved. The [candidate audit](candidates.json) includes both clue variants where available, source links, evidence, review decisions, costs and rejection reasons. [Development review labels](review.json) are keyed to the exact generated pairs. The review was performed before play. New wording requires a new review.

Article facts and evidence excerpts come from [AllIndia.news originals](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reference markers were removed and clues generated from the reports. Source dates were checked in Indian Standard Time.
