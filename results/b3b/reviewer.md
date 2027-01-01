# Autonomous review qualification

**Decision for review — do not deploy either version.** The first accepted too many weak pairs. The second rejected everything, including the only approved common word. Neither can support an unattended five-round run on current evidence.

[First verdicts](review.csv) · [Evidence revision](evidence.csv) · [Scored breakdown](qualification.json) · [First costs](review_usage.csv) · [Revised costs](evidence_usage.csv) · [Generation trial](generation.csv) · [Contract exclusions](generation_contract.json) · [Trial usage](generation_usage.csv)

## Method and limits

The existing checks excluded 15 of 52 objects before semantic review. We tied all remaining 37 pairs to their exact [development review groups](../b2/review.json), including 26 initial and 11 repair pairs. Each version used five Groq GPT-OSS-120B requests, at most four stories and nine pairs per request. Initial and repair stages stayed separate. The judge saw numbered article paragraphs, titles, shuffled IDs, lengths and both clues. Proposed answers, selected evidence, creator rationale, player guesses and human verdicts were withheld. It could see answers within the articles, and it could see the companion clue. Using the creator model again can reproduce creator errors.

An initial JSON-mode request returned HTTP 400 without usage or judgement. The failure was saved. Both measured versions used [strict structured output](https://console.groq.com/docs/structured-outputs), low reasoning effort, temperature zero and a reviewer-only 3,072-token output cap. Each version preserved its first replies. The first required two matching solutions, a positive quality code, two valid paragraph references and an answer occurrence in at least one cited paragraph. The revision additionally required two distinct exact phrases in their cited paragraphs and a critique. Missing coverage or invalid fields stop the batch.

All labels came from one development date and informed the design of the rubric. The second version followed inspection of first-version errors. These are calibration results on reused examples. There was no independent generalization test. The 37 decisions measure pair acceptance, including archived repairs even where a reviewer would have kept the first response.

| Outcome | First | Evidence revision |
|---|---:|---:|
| Approved pairs retained | 7/10 | 0/10 |
| False rejections | 3/10 (30%) | 10/10 (100%) |
| Rejected pairs excluded | 9/27 | 27/27 |
| False acceptances | 18/27 (66.7%) | 0/27 (0%) |
| Precision among accepted | 7/25 (28%) | Undefined |
| Input / output tokens | 9,198 / 5,921 | 10,133 / 8,691 |
| Reasoning included in output | 3,962 | 4,640 |
| Total billed tokens reported | 15,119 | 18,824 |

### Error analysis

| Primary human rejection reason | Pairs | False accepts, first | False accepts, revised |
|---|---:|---:|---:|
| Outside facts and definitions | 11 | 5 | 0 |
| Ambiguous or underspecified | 7 | 7 | 0 |
| Quantity, scope or certainty | 5 | 4 | 0 |
| Role, entity or name part | 3 | 1 | 0 |
| Repeated fact | 1 | 1 | 0 |

The first version admitted 12/19 initial and 6/8 repair negatives. It rejected KANT, TRAILER and ISRAR, all from the eight-pair batch that uniformly returned “repeat”. It also labelled the film or series titles KING and RANGBAAZ as common words. A successful blind guess does not establish unique identification, fact support or correct word type.

The evidence version issued positive codes for 7 valid and 15 invalid pairs before verification. Its final zero yield has specific failure modes. All nine first-batch rows used the word length for both paragraph fields. Seven repair decisions copied clue text into the solution fields. These were blocked as mismatches and count as failures of the automated filter, not proof of semantic flaws. Even an offline check ignoring citation numbers and looking for two distinct exact quotes anywhere in the body, while requiring both solves and a positive code, would retain only RANGBAAZ plus two false accepts, BABA and CANADA. No policy was changed to use this diagnostic.

### Recovery and capacity

We simulated only the reviewer’s choice of which archived repairs to use. For each story with an accepted original we excluded all repairs. Otherwise only the single archived repair could contribute. No additional repair was generated. The first version would request four repairs, three for stories without archived repairs. Available rows yielded 19 accepted pairs across eight stories but no legal grid. Just five stories had an accepted pair also approved by the original review. The revision would request all 11 repairs, seven unavailable, and accepted zero pairs. Missing counterfactual repairs leave eventual recovery unknown.

The [Groq free limits](https://console.groq.com/docs/rate-limits) are 100 requests/day, 200,000 tokens/day, 10 requests/minute and 8,000 tokens/minute. Live replies confirmed 100 requests/day and 8,000 tokens/minute. Using the historical 11 initial calls and four repairs per puzzle (17,312 tokens), plus one version's measured five batches, gives the following five-date projections.

| Scenario | Daily calls | Daily tokens | Spare calls |
|---|---:|---:|---:|
| Historical generation alone | 75 | 86,560 | 25 |
| Generation plus first reviewer | 100 | 162,155 | 0 |
| Generation plus evidence reviewer | 100 | 180,680 | 0 |

These are conditional scenarios. Actual review decisions change recovery demand. If every original is rejected, 11 generations plus 11 repairs on five dates already requires 110 calls before review or expansion. A single extra review batch per date puts the historical scenario at 105. On the player side, 120 training turns at 3,000 input and 1,024 output tokens would require about 6,624 neurons. Today's alternative guesses used 374.64 neurons for 24 calls. Future pack sizes and unrelated account activity remain unknown.

**Capacity verdict — insufficient margin for unattended use.** Retain one repair per failed story and the existing single bounded same-day expansion. Budget the remaining dates before spending on recovery. Stop on missing review coverage, projected exhaustion or lack of a legal grid. Do not relax quality gates or silently change models. Resolve review quality and request headroom before training.

## Generator investigation

For the four stories with no originally approved pair, we separately tested one revised initial request each. This isolated development experiment used no prior rejected outputs, retries, repairs or expansion. It asked for two reported facts, competing-entity checks, precise roles, units and uncertainty, explicit name parts and no outside definitions. No generated candidate entered the original puzzle.

The old four responses contained 9 structurally valid objects out of 19, including eight schema errors in one response. The revision produced 10/12 structurally valid objects. HOCKEY had a nonverbatim quote and KING leaked in “bookings”. Differences in object counts and selecting only previous failures limit the comparison.

A separate source check found no pair I would approve as written. This judgement is qualitative and separate from the 37 recorded labels.

| Story | Structurally valid answers | Reason to withhold |
|---|---|---|
| Commonwealth Games | ARCHERY, BOXING | Targets, rings and punches are outside the report. |
| Dubai promotion | KHAN, BURJ, REEL | KHAN drops the Bollywood and year qualifiers from the rankings. BURJ asks for the whole landmark. Both REEL clues rely on the same venue report. |
| Overseas bookings | ANAND, DUNE | The report gives no action-sequel credit for ANAND. DUNE adds a genre and the date alone leaves two competing releases. |
| Reality finale | KHAN, COLORS, GULLU | Outside Bollywood description, unsupported colour claim and fruit wordplay. One of five finalists is ambiguous. |

The automated follow-up stopped on the first eight-pair batch. GULLU returned a blank indirect solution instead of a word or question mark. All eight verdicts remain unavailable. Two further pairs were never sent. There was no reroll. Four generation calls used 5,329 tokens and the stopped review used 4,287. Across both calibrations and the trial, 15 successful Groq API responses reported 43,559 tokens. The initial HTTP 400 was an additional request of unknown cost.

**Next design to test, subject to approval.** Select two distinct source facts first, give each an immutable passage ID, and let the generator write only from those facts. Allow abstention when a story lacks a second identifying detail. Check names, numbers, units and source references deterministically. Derive citation locations from source text instead of asking the model to reproduce offsets. Send only viable finalists for a compact independent ambiguity and factual audit. Require measured false-accept and false-reject rates, legal-grid yield and recovery capacity on separate development stories before a freeze. The trial shows that a longer instruction alone does not solve grounding.

[Back to matched results](README.md). Article material comes from [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Numeric references were removed and new clues generated.
