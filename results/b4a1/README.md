# Batch 4a.1 · Recovery qualification, 1 January 2027

**FAIL for unattended training.** Both automatic layouts met the geometry and budget requirements. Neither contained eight answers with at least one fair clue each. The original [4a report](../b4a/README.md), thresholds and artifacts remain unchanged. No player inference or official dates were used.

[Metrics and gate checks](summary.json) · [Requests](usage.json) · [Historical review](history.json) · [Fresh 1](fresh1.json) · [Fresh 2](fresh2.json) · [Post-lock source audit](fresh_audit.json)

## Casing first, offline

We uppercased whole ASCII words of 3–9 letters before structural validation, then checked evidence, duplicates and clue text. We inspected every restored object against its article before requesting more inference. [Audit by original row](casing_audit.csv) · [Recovery map](normalized.json)

| Original build | Raw objects | Recovered | Both fair | One fair | Neither | Fair clues | Stories with fair pairs before → after |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 38 | 14 | 5 | 6 | 3 | 16 | 5 → 8 |
| 2 | 31 | 8 | 1 | 5 | 2 | 7 | 5 → 6 |

The six recovered pairs cover only **three distinct source–answer combinations** across builds, MAHESH, BENGALURU and HUSSAIN. In a retrospective search over original plus restored source-approved pairs, neither pool gave a legal eight-story grid under the original topic, mix and crossing requirements. Neither search hit the node limit. These audit labels were excluded from generation.

## Historical reviewer comparison

Groq GPT-OSS-120B saw the source and proposed answer, with separate support, rival, exclusion and uniqueness fields for each clue. Local checks flag missing source anchors, list references and some ambiguous name parts. No recorded decisions entered the prompt. Both variants had to pass for a positive pair decision.

| On the same 29 complete pairs | Correct accepts | False accepts | Correct rejects | False rejects | Acceptance precision |
|---|---:|---:|---:|---:|---:|
| 4a | 8 | 17 | 4 | 0 | 32% |
| 4a.1 | 8 | 8 | 13 | 0 | 50% |

The false acceptance rate fell from 17/21 to 8/21 on shared negatives. Retention stayed 8/8 on shared positives. Across all 37 pairs, usable positives fell from 10/10 to 8/10. **Eight pairs were unavailable**, including two positives and six negatives. Sixteen clue rows supplied empty rival fields. These were malformed responses, with no infrastructure failures. Excluding them can bias the comparison. The original gate requires complete coverage, zero false accepts among 27 negatives and at least eight of ten positives retained.

| Historical negative category | False accepts | Correct rejects | Unavailable |
|---|---:|---:|---:|
| Ambiguous | 2 | 4 | 1 |
| Unsupported or outside fact | 3 | 3 | 5 |
| Role or entity | 2 | 1 | 0 |
| Quantity, scope or certainty | 1 | 4 | 0 |
| Repetition | 0 | 1 | 0 |

Of 74 individual decisions, 42 passed, 11 failed uniqueness alone, three failed support alone, two failed both tests and 16 were malformed. Ten rejected pairs retained one machine-approved clue. Historical labels concern whole pairs, so they cannot certify those individual clues. The judge still accepted JITENDRA for the actor despite the character distinction, and unsupported meanings for ZEN and ANAND. Both clues were visible together, allowing a detail from one to influence its sibling. The test changed several components and reused familiar material. It cannot isolate the effect of rival checking.

## Two fresh builds

The disjoint 16 December development pools used the original 11 stories and the cached 18-story expansion. Seeds were 16122026 and 16122027. Local extraction ranks repeated or headline tokens and keeps up to one name and one common word per story, binding each to one or two exact source sentences. Name classification is heuristic. The first seeded connected layout fixes the answers before any wording request. The model supplies clues only. One fact can support distinct routes.

Each search allows 35,000 nodes and preserves at least two entries per topic, mixed word types and unique answers. Eight sources take precedence. A separate fallback permits one second answer from one story with disjoint evidence, no reciprocal answer mentions and different named or numeric anchors. This approximates fact separation and still needs semantic verification. Neither build needed that fallback. The original eight-source qualification gate remains in effect.

| Measure | Build 1 | Build 2 |
|---|---:|---:|
| Local shortlist / stories considered | 21 / 11 | 33 / 18 |
| Selected stories | 8 | 8 |
| Automated adjustable / fixed | 8 / 0 | 6 / 2 |
| Automated assignments | 256 | 64 |
| Audited adjustable / fixed / missing | 4 / 2 / 2 | 3 / 4 / 1 |
| Usable sources by sports / entertainment / current affairs | 1 / 3 / 2 | 2 / 2 / 3 |
| Fully fair assignments | 0 | 0 |

The original checker accepted each layout with both style preferences and empty in-memory play fixtures. No gameplay was claimed. The implementing assistant inspected 33 nonempty texts against the sources after locking outputs, with verdicts omitted from the audit sheet. This is a single assessment without independent human adjudication. Both pools share one date.

The reviewer accepted **20 fair and 10 defective clues**. Five false accepts were ambiguous, four asked for the wrong role or answer part, and one used outside information. It correctly rejected one additional clue and falsely rejected none of the judged clues. Two original answer leaks failed structural screening before review. No fresh reviewer responses were malformed. The three bounded repairs preserved the other wording. RUNS still gave away its stem and asked for a quantity. The DHARNA and AFRICA replacements abstained. KHAN still competed with RUKH and relied on an unsupported family relationship. The remaining AFRICA wording asked for a region instead of a word in the team name.

Allowing singletons raises audited coverage from 7/16 complete pairs to 13/16 entries with a clue. Original 4a had 8/16 complete pairs on different candidates. The surviving subsets offer only 16 and 8 partial assignments. Every fixed entry halves the possible choices and removes its within-entry style contrast. A missing entry invalidates the whole grid. This prototype repairs one time per affected story, at most three stories per layout, and does not automatically replace exhausted entries. Reviewer failures never trigger quality repairs.

## Cost and decision

| Phase | Calls | Billed tokens including reasoning | Reasoning included | Cap, calls / tokens |
|---|---:|---:|---:|---:|
| History | 9 | 22,829 | 3,774 | 10 / 40,000 |
| Fresh 1 | 8 | 12,343 | 2,424 | 16 / 32,000 |
| Fresh 2 | 6 | 10,830 | 2,059 | 16 / 32,000 |
| Total | 23 | 46,002 | 8,257 | |

Preflight left 28 calls and 56,754 tokens under the project limits, including prior failure reserves. The cumulative ledger now stands at 95/100 calls and 189,248/200,000 tokens. The remaining **5 calls and 10,752 tokens** cannot cover another full qualification. Provider counters vary by window and do not certify that daily token balance. Five builds at the higher observed cost project to 40 calls and 61,715 tokens before any further recovery. Capacity fits the 80-call, 160,000-token design ceiling at that volume. Reliability fails.

**Recommendation for review.** Keep the gate. Encode absent rivals explicitly, require an exclusion grounded in the individual clue and validate the requested name part or unit. Prequalify a bounded reserve of interchangeable candidates before committing a layout. Retest against fresh material before authorizing unattended runs. Adding stories alone cannot catch false approvals.

## Offline reproduction

With the original ignored news cache and local request records, run these commands from the project root. None requires a live flag. The published files above contain the scored outcomes.

~~~powershell
$python = ".\.venv\Scripts\python.exe"
& $python -B -m crossword.normalization
& $python -B -m crossword.clue_review
& $python -B -m crossword.repair41
& $python -B -m crossword.recovery_report
~~~

Source excerpts and derived clues use [AllIndia.news](https://allindia.news/LICENSE.txt) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Individual source links accompany each entry. Reference markers were removed.
