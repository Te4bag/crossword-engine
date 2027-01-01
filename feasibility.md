# Batch 1 feasibility review · 31 Dec 2026 IST

**Both models solved every clue with full in-topic news.** On headlines alone, direct wording helped both models on two of six answers. Provider and model selection remain open until the 1 Jan review. No training or held-out puzzle generation.

## Batch 1b · Groq results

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
