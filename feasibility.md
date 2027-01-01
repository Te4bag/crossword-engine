# Batch 1 feasibility review · 1 Jan 2027 IST

## B1c.6 · Role validation

**Verdict.** The measured workloads fit the projected free budgets for the full experiment. The evidence supports a development baseline with Groq as creator and Cloudflare as player. It does not establish flawless output formatting or consistently fair generation. Batch 2 has not started.

**Creator.** Groq GPT-OSS-120B returned six JSON completions, with temperature 0, low reasoning effort and a 1,024-token output ceiling. The three source articles were the first per topic in the verified 16 December snapshot. The second prompt used those same articles to test whether citing a paragraph would improve grounding. These are six calls on three stories, not six independent stories.

| Evidence request | Input | Completion | Of which reasoning | Total | Valid candidates by sports / entertainment / current affairs |
|---|---:|---:|---:|---:|---|
| Verbatim quote | 2,085 | 958 | 202 | 3,043 | 3 / 2 / 2 |
| Numbered passage | 2,238 | 1,437 | 845 | 3,675 | 3 / 3 / 0 |
| Combined | 4,323 | 2,395 | 1,047 | 6,718 | 13 of 18 generated |

These are API-reported usage counts. Reasoning is already included in completion tokens. No separate bill or cache discount was reported. The six calls took 0.95–1.30 seconds each, excluding pacing. Headers confirmed 100 requests/day and 8,000 tokens/min. At the observed quote mean of 1,014.3 tokens per article, the 72 training and 44 final creator slots in the reserve scenario below would use about 73,032 and 44,631 tokens respectively. Even at 1,342 tokens, the largest observed call, 72 slots use 96,624 tokens. Running both approaches for every article would risk exceeding the request quota.

**Quality review.** The quote prompt produced a grounded pair for ROHIT using [the 179 runs and 11 sixes](https://allindia.news/news/rohits-179-helps-india-beat-sri-lanka-by-96-runs-and-level/). KANT connected [the chief justice's remarks and role on the bench](https://allindia.news/news/supreme-court-moves-to-remove-madras-high-court-remarks-on-christianity/). Two candidates failed exact quotation. Even among the seven accepted, BURJ's indirect clue introduced fireworks absent from [the Dubai story](https://allindia.news/news/shah-rukh-khan-to-promote-king-in-dubai-with-burj-khalifa-song/), REEL's indirect clue was generic and GILL's indirect clue was ambiguous. The passage prompt removed quote-copying errors but all three court entries leaked their answers. BENGALURU's clue used the 397/8 score from another paragraph. Prefer the quote prompt for the baseline, retain source review, and do not use contract acceptance alone as a quality score.

**Player.** Cloudflare [Gemma 4 26B A4B IT](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/) completed all six frozen indirect prompts, with [thinking requested off](https://huggingface.co/google/gemma-4-26B-A4B-it/blob/main/chat_template.jinja) via `chat_template_kwargs.enable_thinking=false`. The prompt hashes matched B1c.2. There were no retries. Median latency was 0.711 s.

| Answer | Access | Guess | Input | Output | Reported neurons |
|---|---|---|---:|---:|---:|
| ARCHERY | Headlines | SQUASH | 393 | 4 | 3.6818 |
| ARCHERY | Permitted | ARCHERY | 1,377 | 3 | 12.6000 |
| BRUSSELS | Headlines | PASS | 397 | 2 | 3.6636 |
| BRUSSELS | Permitted | BRUSSELS | 1,263 | 4 | 11.5909 |
| COLORS | Headlines | Rejected | 390 | 4 | 3.6545 |
| COLORS | Permitted | COLORS | 2,399 | 2 | 21.8636 |
| **Total** | | **5/6 usable** | **6,219** | **19** | **57.0545** |

The API reported 6,238 tokens, zero cached tokens and 57.0545 neurons including the rejected output. The [price-based estimate](https://developers.cloudflare.com/workers-ai/platform/pricing/) was 57.0551 neurons. The request ceiling was 1,024 output tokens, but actual output was 2–4 per call, averaging 3.17. No reasoning text was returned. Cloudflare did not report separate reasoning counts, so the totals above include all reported output without assuming a zero reasoning count.

The two complete pairs both changed from a miss to a solve. SQUASH was the wrong length and PASS was an explicit miss. The COLORS headline response failed the parser and was excluded from scoring. With permitted articles, all three were correct. These three deliberately selected body-only answers cannot predict full-game accuracy or format reliability.

**Updated capacity.** Use the measured permitted-article mean of 15.3515 neurons per call for gameplay, since actual players also receive their own topic articles for off-topic clues. The table keeps the 20% call reserve from B1c.3. The last column uses the observed verbatim-quote creator mean. Rounded up per day.

| Work | Player slots | Neurons at permitted mean | Neurons at largest observed call | Creator slots | Creator tokens |
|---|---:|---:|---:|---:|---:|
| Development and crossing check | 58 | 891 | 1,269 | 15 | 15,215 |
| Five training rounds | 144 | 2,211 | 3,149 | 72 | 73,032 |
| Paired finals | 173 | 2,656 | 3,783 | 44 | 44,631 |

Count today's six player and six creator probes separately from those slots. Including them gives about 948 neurons and 21 creator calls for development day. At 3,000 input tokens and four output tokens per guess, 173 final slots cost about 4,737 neurons against the 10,000 daily allowance. The largest creator day uses 72 of 100 requests and around 73,032 of 200,000 tokens. The projection assumes the same pack size, one generation strategy per article, the planned daily split and no unrelated quota consumption. Check actual usage before freezing. The six probes do not establish sustained service availability.

With the local snapshot, run `python -B -m crossword.development creator` or append `--numbered` to replay the follow-up. The latter reports a failed coverage check on the recorded current-affairs story. Use `python -B -m crossword.development player` for player records. Adding `--live` contacts the selected provider for missing observations only. Keep the [Workers AI credentials](https://developers.cloudflare.com/workers-ai/get-started/rest-api/) in the ignored local environment as `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_KEY`. Logs and evidence remain local under `runs/b1c6/`.

## B1c.1 NVIDIA retry

The authenticated model catalog returned HTTP 200 and listed all five models. One sequential streaming request per model asked for exactly `Hello`, without news. All five connected over TLS 1.3. Times are seconds from request start. A dash means the event was never observed.

| Model | Limit | Connected | Headers | First visible token | Elapsed | Result |
|---|---:|---:|---:|---:|---:|---|
| [GLM-5.3 Flash](https://build.nvidia.com/z-ai/glm-5-3-flash) | 90 | 0.235 | — | — | 90.000 | Timeout before headers |
| [Nemotron 3.5 Bolt E4B](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b) | 90 | 0.219 | — | — | 90.000 | Timeout before headers |
| [MiniMax M3.1 Flash](https://build.nvidia.com/minimaxai/minimax-m3.1-flash) | 240 | 0.203 | — | — | 240.000 | Timeout before headers |
| [Qwen4 35B A3B](https://build.nvidia.com/qwen/qwen4-35b-a3b) | 90 | 0.172 | 0.578 | 0.578 | 0.625 | HTTP 200, exact greeting, stop |
| [Gemma 3 12B IT](https://build.nvidia.com/google/gemma-3-12b-it) | 90 | 0.125 | 0.250 | — | 0.250 | HTTP 404 |

Qwen responded despite its public page showing no free endpoint. That establishes access during the test only. There were no usable numeric quota headers. [NVIDIA's FAQ](https://forums.developer.nvidia.com/t/nvidia-nim-faq/300317) describes model- and demand-dependent limits. Qwen's success rules out a total inability to reach authenticated inference during this run. The cause of the other timeouts remains unknown.

## B1c.2 · Matched crossword checks

Only Qwen qualified. The six prompt hashes matched both archived Groq runs. All three answers were absent from every headline. Each pair used the same indirect clue, once with headlines and once with permitted articles. Values below are **headlines → permitted**. “Rejected” means the single-word parser raised `ValueError`. The underlying text was not retained. No retries, no new Groq calls and no training or final dates.

| Model | ARCHERY | BRUSSELS | COLORS | Usable | Median seconds | Input / output tokens |
|---|---|---|---|---:|---:|---:|
| NVIDIA Qwen4 | Rejected → ARCHERY | BRUSSELS → Rejected | Rejected → Rejected | 2/6 | 1.672 | 6,451 / 147 |
| Groq 20B, 31 Dec | ARCHERY → ARCHERY | NEWDELHI → BRUSSELS | PASS → COLORS | 6/6 | 0.813 | 6,376 / 831 |
| Groq 120B, 31 Dec | SHOOTING → ARCHERY | NEWDELHI → BRUSSELS | COLORS → COLORS | 6/6 | 0.711 | 6,376 / 463 |

Qwen returned six HTTP completions. Both usable guesses were correct, but **zero of three pairs** had two usable responses. No estimate of the effect of adding news is possible for Qwen. Do not treat the four rejections as misses or relax the parser post hoc. Avoid Qwen as the fixed player under the current contract. Its ability to generate structured clues remains untested.

**Reproduction.** The screen used `tools.probe_nvidia.probe` in `MODELS` order. Select from `crossword.pilot.design(replay())` in its seeded order, retaining items 2, 4 and 6 with style `indirect` and conditions `headlines` or `permitted`. Use `run_one` with the existing Qwen options, thinking requested off, temperature 0, maximum 1,024 completion tokens and 90 s timeout. The local records are under `runs/b1c/`. The 11 requests used five greetings and six guesses out of a maximum of 17.

## B1c.3 Free inference budget

**One Groq free model cannot cover the scheduled worst case.** The [published limits](https://console.groq.com/docs/rate-limits) for either GPT-OSS model are 100 requests/day, 10/min, 200,000 tokens/day and 8,000/min. The 31 Dec headers confirmed requests/day and tokens/min. Both models remain listed. Neither today's model list nor yesterday's completions establish today's remaining capacity. Groq applies limits at organization level.

| Work | Player requests | Estimated tokens at the 120B pilot mean |
|---|---:|---:|
| One development puzzle | 24 | 41,578 |
| Masked crossings, upper bound | 24 | 41,578 |
| Five training rounds | 120 | 207,890 |
| Three paired finals | 144 | 249,468 |
| Total | 312 | 540,514 |

These estimates use 20,789 tokens across 12 permitted 120B guesses. Request counts assume all three personas attempt eight entries. Miss streaks may shorten games. A free plan must cover full games without relying on early exits, skipping the frozen comparison or switching players. The daily request shortfalls alone are 20 in training and 44 in evaluation.

### Original planning assumptions before B1c.6

- **Player.** Groq GPT-OSS-120B had the best pilot response record (36/36 scorable, including three wrong lengths). Keep it as a reference. The initial budget used Cloudflare's [chat endpoint](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/) for the fixed player.
- **Creator.** Budget one common pool per date for both final arms. Check evidence spans, distinct fair clues, absence of answer leakage, topic coverage and enough usable candidates for a connected grid.

The following is a **budget scenario**, not a change to the engine. Reserve 20% extra calls per role per day, rounded up, for validation and recovery. Never reroll a scored guess. Each player request is budgeted at 3,000 input and 1,024 output tokens. [Cloudflare pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) gives 9,091 and 27,273 neurons per million respective tokens, or 55.20 neurons per request. The free allowance is 10,000 neurons per day, resetting at 05:30 IST. Assume no other use. For generation allow 12 requests per news date, each at 1,200 input and 1,024 output tokens. The pilot had 11 stories. These numbers are planning assumptions, not permission to trim news or drop stories.

| IST | Player calls with reserve | Neurons, rounded up | Creator calls with reserve | Creator tokens | Serial time at 90 s per slot |
|---|---:|---:|---:|---:|---:|
| 1 Jan development | 58 | 3,202 | 15 | 33,360 | 1 h 50 min |
| 2 Jan training | 144 | 7,949 | 72 | 160,128 | 5 h 24 min |
| 3 Jan paired finals | 173 | 9,550 | 44 | 97,856 | 5 h 26 min |

**Schedule, subject to approval and measured capacity.** Verify both roles and complete development on 1 Jan. Target 07:30 IST on 2 Jan for the five-round command after freezing the player and passing offline checks. Target 13:30 IST on 3 Jan for paired finals after checking both available budgets, leaving over 24 hours from the projected end of training. Reserve 20:00–23:59 for submission issues. At 20 seconds per player slot and 30 seconds per creator slot, training takes 84 minutes and finals about 80 minutes. At 90 seconds per slot, finals finish near 18:56. These are inference-only scenarios. Retrieval, grid search, throttling and validation add time. The existing network timeout does not guarantee a wall-clock deadline.

Check actual quota windows before each run. Two budgeted creator calls per minute use 4,448 tokens/min. Three player calls per minute are below the [default Workers AI throughput](https://developers.cloudflare.com/workers-ai/platform/limits/). At the output cap the final-day allowance is exhausted above about 3,286 mean input tokens across 173 calls. Confirm account access, measure the new tokenizer and generation costs, and recompute the budget before freezing. If the estimates fail, return for a provider or scope decision.

## B1c.4 · Difficulty and answer selection

Both Groq models solved all six headline-only prompts where the answer appeared in a title. For the three answers absent from **every** title, each solved 3/3 direct and 1/3 indirect clues with headlines. Full topic access produced 12/12 on both models. Even without news they solved 8/10 and 9/12. A clue such as “Belgian capital” can be answered from general knowledge. A correct answer alone cannot show that the player used the article.

Each original trial used the in-topic persona without crossings. During real play an off-topic reader also gets unrelated full articles. Under a 3/3/2 topic split, five or six of each reader's eight entries would be off-topic. Test that setting and inspect give-ups, headline visibility, directness and revealed letters before estimating interactions from just three answers per visibility group. Keep the grid fixed for the first comparison. Revisit answer selection only if fair wording leaves scores too high and the candidate pool supports alternative connected grids.

## B1c.5 · Verification

**PASS** on 1 Jan for all 34 original cases, four new model-specific greeting cases and the supplied sample validator. The suite also checked the original checker checksum and rejection of nonnumeric quota headers. No player, creator or provider configuration was changed.

## Batch 1b · Groq results · 31 Dec 2026

Same six 16 Dec answers, two clue styles and three information conditions for both models. All 72 prompt hashes verified against the frozen design. Temperature 0 requested, low reasoning effort, separate reasoning omitted, 1,024 completion tokens, 90 s timeout. Fresh calls, no crossings. Each answer goes to its in-topic persona. The five other articles in the 11-story pack are distractors. Results are descriptive, with six distinct answers from one day.

| News access | 20B direct | 20B indirect | 120B direct | 120B indirect |
|---|---:|---:|---:|---:|
| None | 5/5 | 3/5 | 5/6 | 4/6 |
| Headlines | 6/6 | 4/6 | 6/6 | 4/6 |
| Headlines and permitted bodies | 6/6 | 6/6 | 6/6 | 6/6 |

Denominators count usable guesses, including explicit passes. The two unavailable 20B outputs were both in the no-news condition. Overall accuracy was 30/34 for 20B and 31/36 for 120B. On the **same 34 scorable prompts** the scores were 30 and 29. Both were correct on 26, both missed one, 20B alone solved four and 120B alone solved three. A one-answer difference is weak evidence for choosing a player.

### What changed on matched clues?

Values are gains / losses / unchanged. Each comparison uses only complete pairs. Wording comparisons hold the answer and evidence fixed. News comparisons hold the wording fixed.

| Change | 20B | 120B |
|---|---:|---:|
| Indirect → direct, no news | 2 / 0 / 2 | 2 / 1 / 3 |
| Indirect → direct, headlines | 2 / 0 / 4 | 2 / 0 / 4 |
| Indirect → direct, permitted | 0 / 0 / 6 | 0 / 0 / 6 |
| None → headlines | 1 / 0 / 9 | 2 / 1 / 9 |
| Headlines → permitted | 2 / 0 / 10 | 2 / 0 / 10 |
| None → permitted | 2 / 0 / 8 | 3 / 0 / 9 |

**Saturation and control.** Both models reached the ceiling with permitted bodies. All four gains over headlines were on indirect clues whose answers were absent from their source titles. Both switched from NEWDELHI to BRUSSELS with article access. On the other two gains, 20B recovered COLORS from a pass and 120B recovered ARCHERY from SHOOTING. This supports testing wording as a difficulty control for headline-only play. It provides no evidence that changing wording alone can make these six fully informed guesses harder.

**Information access.** The players could often solve clues without news (8/10 and 9/12). This may reflect clue specificity or pretraining. Headlines sometimes misled the player. On the indirect trade-deal clue, 120B went from BRUSSELS with no news to NEWDELHI with headlines, then back to BRUSSELS with the article. A single isolated observation per cell cannot establish how reproducible each change is.

**Implication for 1 Jan.** Retain a shared candidate pool. Review whether to test answer selection if saturation persists across the real mix of topics. Full-puzzle scores, crossing effects, off-topic play, learning gains and human enjoyment remain unmeasured. Adding crossings could make the ceiling more pronounced.

### Reliability and cost

| Metric | GPT-OSS-20B | GPT-OSS-120B |
|---|---:|---:|
| HTTP completions / scheduled | 36/36 | 36/36 |
| Scorable / scheduled | 34/36 | 36/36 |
| Explicit passes / wrong-length guesses | 1 / 0 | 0 / 3 |
| Median / p95 / max request seconds | 0.680 / 1.250 / 1.609 | 0.696 / 1.047 / 1.187 |
| Elapsed including pacing | 214.78 s | 214.07 s |
| Prompt / completion tokens | 27,679 / 3,723 | 27,679 / 3,343 |
| Total reported tokens | 31,402 | 31,022 |
| 429s / transport failures / retries | 0 / 0 / 0 | 0 / 0 / 0 |

Latency includes all 36 calls per model, excluding throttle sleep. The 20B direct ROHIT response hit the token cap. The indirect COLORS response failed the single-word parser. Both were excluded without rerolling and their token costs retained. The 120B model guessed SHOOTING twice for seven letters and DELHI for six. These are valid single-word attempts scored as misses. Excluding two 20B failures may bias its observed accuracy upward.

The [Groq limits page](https://console.groq.com/docs/rate-limits) lists 10 requests/min, 100/day, 8,000 tokens/min and 200,000 tokens/day for each model. Live headers confirmed the requests/day and tokens/min values. Each model received one preliminary connectivity check and 36 pilot requests. The checks added 94 and 97 tokens respectively outside the matched experiment. The 20B check returned a completion that did not exactly match the requested greeting. Neither check was used to change prompts.

The full-news trials averaged about 1,731 and 1,732 tokens per guess. At those rates, 120 training guesses would use about 208,000 tokens and 144 paired final guesses about 249,000, before creator calls. These are planning estimates for the same pack size. The worst-case request counts also exceed a 100/day single-model allowance. Do not assume a multi-day run fits a single day's free quota or silently switch models to finish it.

The [comparison](results/b1/groq-comparison.json) preserves matched counts, incomplete observations and operational costs. The [trial table](results/b1/trials.csv) includes both the Groq pilot and the six initial NVIDIA attempts. See reproduction commands below.

## News retrieval

| Candidate | Actual observation | Disposition |
|---|---|---|
| [GDELT DOC](https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts//) | Two requests for Indian English cricket coverage returned 429. Its article list also requires separate publisher extraction. | Avoid depending on it. |
| [PIB archive](https://www.pib.gov.in/allRel.aspx?reg=3&lang=1) | The date form worked. One sports ministry release and no clear entertainment coverage in the index. [PIB policy](https://www.pib.gov.in/content/3604_2_CopyrightPolicy.aspx?lang=1&reg=6) permits credited reuse of its own material. | Possible supplement. |
| [Akashvani](https://newsonair.gov.in/2026/12/16/) | Dated page worked. Public WordPress API returned 100 metadata rows on its first page. [Reuse policy](https://newsonair.gov.in/copyright-policy/) limits uses beyond personal non-commercial access. | No body ingestion for the pilot. |
| RSS | AllIndia.news had two items dated 16 Dec, neither a first-party /news/ story. PIB yielded no usable publication dates and Akashvani timed out. | Unsuitable as sole historical source. |
| [AllIndia.news archive](https://allindia.news/2026/12/16/) | Sports, entertainment and India sections linked 25, 13 and 31 distinct /news/ pages respectively within each section. Checked the first seven of each. | Feasible for this pilot. Other dates untested. |

**11/21 matched the publication day**, with 3 sports, 6 entertainment and 2 current-affairs articles. 10 were excluded on published timestamp. Accepted regular editions contained 143–367 words. Retrieval took 11.33 s. The local snapshot reloaded in under 0.01 s. No exact duplicates survived, but three entertainment stories concerned the same film. Do not equate story count with independent events. The India section is broad, so confirm subject classification before future persona filtering.

All six selected originals matched their public HTML headline, timestamp and evidence. The regular edition is extracted between explicit Markdown headings, avoiding HTML boilerplate, student editions and reference lists. This checks traceability, not independent truth. Avoid disputed details. Attribution applies to [AllIndia.news original work](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Numeric reference markers were removed. Clues were newly written from the linked facts. Third-party feed summaries and quoted material are outside that licence.

| Topic | Answer in headline | Answer only in body |
|---|---|---|
| Sports | [ROHIT](https://allindia.news/news/rohits-179-helps-india-beat-sri-lanka-by-96-runs-and-level/) | [ARCHERY](https://allindia.news/news/five-india-favourite-sports-added-to-2030-commonwealth-games/) |
| Entertainment | [DUBAI](https://allindia.news/news/shah-rukh-khan-to-promote-king-in-dubai-with-burj-khalifa-song/) | [COLORS](https://allindia.news/news/bigg-boss-20-finale-set-for-20-december-voting-trends-focus/) |
| Current affairs | [MADRAS](https://allindia.news/news/supreme-court-moves-to-remove-madras-high-court-remarks-on-christianity/) | [BRUSSELS](https://allindia.news/news/india-and-eu-sign-free-trade-pact-97-of-indian-goods-get/) |

## Matched player experiment

Six manually fixed answers × two clue styles × three information conditions = 36 independent guesses per model. Shuffle order once with seed 16122026. Hold the clue and length constant across conditions. Use no crossings, the in-topic persona and a common 11-story pack. Compare no news, headlines and headlines with permitted bodies. Score exact guesses. A deliberate PASS is a miss. Errors are unavailable observations.

### Initial NVIDIA attempt

| NVIDIA model | Expected usable guesses | Actual | Initial requests |
|---|---:|---:|---|
| Qwen4 35B A3B | 36 | 0 | Two timeouts at 90.33 s with thinking disabled in the request |
| MiniMax M3.1 Flash | 36 | 0 | Two timeouts at 90.25 s with low reasoning requested |
| Gemma 3 12B IT | 36 | 0 | Two HTTP 404 responses at 0.34 s |

The NVIDIA pilot stopped each model after two failures. The 4B Gemma check also returned 404. NVIDIA's earlier GPT-OSS-20B availability check returned 410. No token counts were returned. NVIDIA performance and the reason for the timeouts remain unknown. Baseline, crossing ablation, training and final gameplay together require at most 312 additional guesses plus generation and failures.

## MiniMax diagnosis

The configured NVIDIA model catalog responded, with no conflicting environment values or HTTPS proxy. The key matched the expected prefix and contained no whitespace. Catalog visibility alone does not prove inference entitlement.

| Control | Observed |
|---|---|
| MiniMax without key | 401 in 0.56 s |
| With key, streamed request and `enable_thinking=false` | TLS 1.3 in 0.20 s, then no HTTP headers within 90 s |
| OpenAI SDK, default reasoning, streaming, no retries | Read timeout after 90.19 s |
| Separate Qwen request without articles | Timeout after 90.16 s |

These results make a malformed key, crossword prompt length or a single client bug less likely. Neither service load nor account-specific provisioning can be confirmed from these responses. [NVIDIA's MiniMax card](https://build.nvidia.com/minimaxai/minimax-m3.1-flash/modelcard) documents five effort levels. [MiniMax's API reference](https://platform.minimax.io/docs/api-reference/text-openai-api) says M3.1 Flash requires thinking. The timed-out flag experiment cannot establish whether NVIDIA honors that switch.

Keep the existing NVIDIA settings. Retry on 1 Jan before deciding on the final model. Groq was used only for the approved temporary comparison.

### Direct streaming recheck · 31 Dec 2026

Both models appeared in the authenticated catalog (HTTP 200, 0.25 s). Used [MiniMax](https://build.nvidia.com/minimaxai/minimax-m3.1-flash) and [Nemotron Bolt](https://build.nvidia.com/nvidia/nemotron-3.5-bolt-e4b) example payloads with just `Reply with only "Hello"`. One raw POST per model without an SDK, project adapter, retries or article data. All times in seconds. DNS, TCP and TLS are phase durations. Other measurements run from request start. A dash means never observed.

| Model | DNS | TCP | TLS | Connected | Headers | First token | First visible answer | Completed | Timeout elapsed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| MiniMax M3.1 Flash | .093 | .141 | .109 | .343 | — | — | — | — | 240.015 |
| Nemotron 3.5 Bolt E4B | .016 | .062 | .063 | .141 | — | — | — | — | 90.016 |

Both connected via verified TLS 1.3 over IPv4. WinHTTP reported direct access. No environment or Python proxy, manual Windows proxy, configured PAC URL or matching hosts-file override was found. Neither returned an HTTP status. This locates the delay after sending but cannot establish queueing, account provisioning, upstream network or service failure. Keep the existing key.

The independent script `tools/probe_nvidia.py` takes one explicit model ID and stores timing metadata in `runs/nvidia-probes.jsonl`. Diagnostic timeouts do not affect gameplay.

### Free alternatives checked against provider documentation

- [Groq GPT-OSS-20B](https://console.groq.com/docs/model/openai/gpt-oss-20b) has [published free limits](https://console.groq.com/docs/rate-limits) of 10 requests/min, 100/day, 8K tokens/min and 200K/day. A 36-call pilot fits by request count. Pace for both request and token limits. Five training days could require 120 guesses and paired finals 144. Check actual quotas before locking.
- [Cloudflare Workers AI](https://developers.cloudflare.com/workers-ai/platform/pricing/) offers 10,000 neurons/day. The [catalog](https://developers.cloudflare.com/workers-ai/models/) lists Gemma 4 26B A4B IT. Avoid the Llama 3.1 8B FP8 Fast pricing row because the model page redirects to unavailable.
- [Cerebras](https://inference-docs.cerebras.ai/support/rate-limits) requires a verified payment method for time-limited trial credit. Lower priority given access requirements.

Only Groq was subsequently tested. Alternate inference requires explicit provider and model selection plus isolated provider settings. Never use the NVIDIA key on an alternative endpoint.

## Reproduction in PowerShell

Offline checkpoint on 31 December: **PASS 34/34 tests**. The original validator passed the sample. Its SHA-256 remained `f58904bcb1d9f8ab0527a071b03c24d5f310ffdf72af5cc2318b51d5abd18d1b`. Synthetic matched outcomes test only the report calculations. Live results exclude synthetic fixtures.

Use Python 3.12 with the pinned requirements in a project-local virtual environment. Keep `LLM_BASE_URL`, `LLM_API_KEY` and `LLM_MODEL` in the ignored local .env. Do not publish the local caches or logs.

```powershell
$python = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path .cache | Out-Null
$env:TEMP = (Resolve-Path -LiteralPath .cache).Path
$env:TMP = $env:TEMP
& $python -B -m pytest -vv -p no:cacheprovider
& $python -B check_puzzle.py sample_puzzle.json
& $python -B -m crossword.news --live
& $python -B -m crossword.news
& $python -B -m crossword.pilot --model qwen/qwen4-35b-a3b
& $python -B -m crossword.report
```

To reproduce the development comparison, set only the additional `GROQ_API_KEY` locally. The two live commands issue requests only for uncached cells. Check quotas before running. Comparison itself is offline. Do not retry capped outputs to improve the result.

```powershell
& $python -B -m crossword.pilot --provider groq --model openai/gpt-oss-20b --live
& $python -B -m crossword.pilot --provider groq --model openai/gpt-oss-120b --live
& $python -B -m crossword.report --compare b476cf6a4de33777 d5448356992a549a
```

The news command reuses an existing snapshot. Archive order can drift on a fresh fetch. Pilot dry runs require all six matched sources. Use `--live` on the pilot only for actual inference and `--retry-errors` to resume failed probes. Scored answers are retained. See `runs/pilot/<id>/` for local manifests, per-trial results, usage logs and summaries. The comparison command above uses the original run IDs. If your IDs differ, use the two IDs printed by your pilot commands in 20B, 120B order. The development snapshot SHA-256 is `a1db0b0e6638088efdb9bb7b2da98292b8358e840e5e3bf3058dfdba160735ca`.
