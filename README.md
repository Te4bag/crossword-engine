# News crossword engine

The goal is to build a daily 9×9 crossword from Indian news and adapt the eight answers and their clues so that three simulated readers each solve five or six. Each reader gets full articles for their topic and headlines for the other topics.

**2 January 2027 · [Official training results](results/training/README.md)** — Five rounds, 120 attempts, five automatic updates and 7/15 games in the target range. [Generated improvement log](results/training/improvement.json) · [Frozen and learned models](results/training/final.json) · [Execution manifest](results/training/freeze.json). Feedback changed two grid choices. Comparative outcomes await paired evaluation.

**[Shared-pool offline verification](results/shared-pool/README.md)** — [Synthetic improvement log](results/shared-pool/improvement.json). Run `python -B -m crossword.runner` for the offline demonstration.

**2 January 2027 · [Earlier qualification](results/jan2/README.md)** — Both fresh grids fell short of eight usable entries. Preserve the [single-grid synthetic results](results/jan2/runner/improvement.json) and [evidence-first development report](results/evidence/README.md).

**1 January 2027 · Batch 4** — [Generation recovery](results/b4a1/README.md) improved review precision on comparable cases but left only six and seven usable entries in two legal layouts. [Offline learning](results/b4b/README.md) now supports exact clue selection, frozen comparisons and validated automatic updates. Only synthetic rounds were used for fitting. The [offline recovery and ranking audit](results/offline4/README.md) found three usable source masks and weak agreement between predicted and observed penalties. The [deterministic safeguards](results/guarded/README.md) recovered both archived layouts with two adjustable entries each. Unattended training remains blocked.

The [matched development comparisons](results/b3/README.md) reuse the 24 original guesses. Full news corrected four off-topic misses. Removing persona labels or masking the 17 exposed patterns changed no correctness outcomes. The approved unlabelled prompt retains reading restrictions.

The [same-answer wording experiment](results/b3b/README.md) found three correctness changes in 24 pairs. One clue determined whether all readers could hit the target on the saved states. [Automated review](results/b3b/reviewer.md) failed qualification.

## Development crossword

See the [grid, clue review and all three plays](results/b2/README.md), [puzzle JSON](results/b2/dev-1.json), [seeded assignment](results/b2/assignment.json), [candidate audit](results/b2/candidates.json) and [24 attempts](results/b2/traces.csv). Groq GPT-OSS-120B generated clue pairs. Cloudflare Gemma 4 26B A4B IT played each persona.

The published puzzle is independently checkable. Replaying the original API calls offline with `python -B -m crossword.baseline` requires the original local news snapshot and ignored run records. The optional `--live` flag allows missing provider calls. Development reviews are tied to exact clue text. A fresh generation needs a new review if the text changes. Never delete failed or pending attempts to reroll them.

## Run the offline checks

Use Python 3.12 and PowerShell from the repository root. Set up the environment once.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

After installation, these checks need no API keys, news cache or network access.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
New-Item -ItemType Directory -Force -Path .cache | Out-Null
$env:TEMP = (Resolve-Path -LiteralPath .cache).Path
$env:TMP = $env:TEMP
& $python -B -m pytest -v -p no:cacheprovider
& $python -B check_puzzle.py sample_puzzle.json
& $python -B check_puzzle.py results/b2/dev-1.json
~~~

Expect **202 passed** and a **PASS** for each puzzle. The suite also checks the original validator's SHA-256.

## What the pilot showed

Six answers from 16 December 2026 each had a direct and an indirect clue. The two Groq models attempted all 12 clues under each reading condition, without crossing letters.

| Correct / scorable guesses | GPT-OSS-20B | GPT-OSS-120B |
| --- | ---: | ---: |
| No news | 8/10 | 9/12 |
| Headlines only | 10/12 | 10/12 |
| Headlines plus in-topic articles | 12/12 | 12/12 |

Two 20B replies were unusable. On the 34 prompts where both models gave scorable replies, 20B solved 30 and 120B solved 29. Both solved every clue with in-topic articles, so this small pilot leaves open how well wording can control difficulty in a full game.

- [Trial table](results/b1/trials.csv) contains 72 Groq attempts and six failed NVIDIA requests. Item numbers follow [the six clue pairs](crossword/fixtures.py) starting at 1. An explicit PASS counts as a miss. A blank score with an error means no usable guess.
- [Groq comparison](results/b1/groq-comparison.json) records paired outcomes, latency and token usage. It omits the remaining account quota.
- The [feasibility review](feasibility.md) covers the 11 accepted stories, provider diagnostics and commands for live reproduction. The [decision log](decisions.md) explains the design and open questions.

## Repository guide

| Path | Purpose |
| --- | --- |
| [crossword/contracts.py](crossword/contracts.py) and [storage.py](crossword/storage.py) | Typed data, player visibility, configuration and local artifacts |
| [news.py](crossword/news.py) and [fixtures.py](crossword/fixtures.py) | Publication checks in Indian Standard Time, article replay and hand-written clues |
| [pilot.py](crossword/pilot.py), [inference.py](crossword/inference.py) and [report.py](crossword/report.py) | Controlled guesses, provider requests and offline reporting |
| [tests/](tests/) and [tools/](tools/) | Offline tests and a separate live NVIDIA diagnostic |
| [check_puzzle.py](check_puzzle.py) and [sample_puzzle.json](sample_puzzle.json) | Supplied validator and example |

Live runs can consume provider quota. Keep credentials in a local `.env` file. The news cache and request logs stay local in `.cache/` and `runs/`. The published results can be inspected offline. Rebuilding reports with the CLI requires local run files.

The pilot uses [AllIndia.news originals](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We removed numeric reference markers from the regular editions and wrote new clues from the reported facts. The [source table](feasibility.md#news-retrieval) links each answer to its article.
