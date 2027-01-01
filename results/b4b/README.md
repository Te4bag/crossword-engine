# Batch 4b · Offline learning and clue selection

**The learning mechanism works on synthetic rounds. Its benefit on real games remains unknown.** Both provisional models missed the joint target on the unrestricted development benchmark despite half of all assignments achieving it. Both selected eight direct clues. The one informative exception in this puzzle required indirect RANGBAAZ. Keep the small controller provisional and the [generation gate](../b4a1/README.md) closed.

[Benchmarks](development.json) · [All 512 ranked rows](rankings.csv) · [Matched features](features.csv) · [Five simulated updates](synthetic_log.json) · [Availability sensitivity](availability_sensitivity.csv) · [D07 sensitivity](d07_sensitivity.csv)

## What the archived attempts can tell us

The 24 labelled development states each have two recorded guesses, yielding 48 matched rows. Crossing patterns, access and referee state were held fixed. The [256 combinations](../b3b/assignments.csv) recombine those guesses and reuse the same evidence. No trajectory was replayed or fitted. A uniformly random draw has the following exact results over these finite sets.

| Eligible assignments | All three hit 5–6 | Sports hits | Entertainment hits | Current affairs hits | Mean distance | Both priors' top choice | Scores in reader order |
|---|---:|---:|---:|---:|---:|---|---|
| All 256 | 128 | 192 | 256 | 128 | 0.250 | DDDDDDDD | 6, 6, 7 |
| Four direct, four indirect (70) | 35 | 50 | 70 | 35 | 0.262 | DIDDIIDI | 5, 6, 6 |
| Best-balanced subset (24) | 12 | 18 | 24 | 12 | 0.250 | DDIDIIDI | 6, 6, 7 |

D and I indicate direct and indirect in ascending word ID order. With unrestricted random choice, scores range from 5–7, 6–6 and 6–7. Their standard deviations are 0.707, 0 and 0.500. Across draws the standard deviation of mean distance is 0.276. Expected worst distance is 0.5 in each set. Rankings used only the initial parameters and pre-play inputs before looking up outcomes. Each optimum was unique. The unrestricted and best-balanced choices missed the feasible optimum by 1 on worst distance and 0.333 on mean distance. Four–four had zero regret. One puzzle cannot justify imposing a new style quota.

Every indirect RANGBAAZ assignment succeeded and every direct one missed. With either ISRAR style exactly 64/128 succeeded. This separates **attainability** from the ability to rank a specific clue correctly. A shared directness coefficient can change placement decisions through crossing structure and the target objective. Its predicted direction at a given state is the same for every answer. Two RANGBAAZ changes favored direct wording for correctness, while ISRAR favored indirect. Neither feature set can represent both directions.

| Prior on the 48 observations | Brier | Log loss | Distinct vectors | Conflicting groups / rows | Minimum errors from collisions |
|---|---:|---:|---:|---:|---:|
| Availability | 0.1604 | 0.5031 | 16 | 4 / 12 | 4 |
| D07 | 0.1777 | 0.5426 | 26 | 2 / 6 | 2 |

D07 distinguishes more observed contexts. Availability has one fewer slope and lower loss here. The two access signals are highly redundant in this puzzle. A conflicting group contains identical model inputs with both outcomes. These are descriptive checks on one labelled puzzle, with correlated observations and three changes across two answers. They do not establish generalization to unlabelled play.

**Lexical overlap stays diagnostic.** Version 1 takes the proportion of unique clue tokens shared with evidence, case folded with numbers retained and a fixed stop list and the answer removed. Both styles use the same source context, the full article for legacy entries. Visible evidence includes the source headline and accessible passages. Creator-only evidence excludes tokens present anywhere in permitted reading. Empty contexts are missing. The [features](features.csv) separate title, passage, combined visible and creator-only values.

Higher visible overlap agrees with 2/3 changes, varies on 20/21 unchanged pairs and correlates 0.379 with directness. Removing RANGBAAZ leaves 0/1 correct. Removing ISRAR leaves 2/2 correct. Creator-only overlap is measurable in 16 pairs, disagrees with both changes and varies on 14 unchanged pairs. There is little evidence of extra discrimination beyond style. Keep topic and headline diagnostics and avoid fitting an interaction to these cases.

## How selection and updates work

- [Features and fit](../../crossword/learning.py) use pooled logistic regression. The availability model tests whole-word presence anywhere in permitted reading. D07 uses topic match and headline visibility. Both use directness and revealed fraction. The intercept starts at zero for neutral 50% reference odds. Availability doubles odds, D07 uses √2 per access signal, direct wording multiplies odds by 1.25 and a full unit of revealed fraction doubles them. These are provisional assumptions independent of the development scores.
- The fit minimizes summed binary log loss plus λ/2 times squared displacement from the starting coefficients, including the intercept. λ = 1 gives every log-odds parameter a unit prior standard deviation, keeping sparse or separated estimates finite while allowing the cumulative data to outweigh a fixed penalty. A deterministic Newton solver refits both models from the same prior and cumulative attempted rows.
- [Enumeration](../../crossword/optimizer.py) considers every shared assignment, 2 to the power of the number of adjustable entries. It branches on both outcomes at each reachable turn, recalculates crossing exposure, reveals only correct answers, resets streaks on hits and respects the 3/4/6 miss limits, topic priorities and seeded ties. It produces terminal score mass, hit probability, give-up probability and expected attempts for each reader. These are exact under the assumed probabilities.
- For score s the distance is max(5−s, 0, s−6). Minimize the largest reader-specific expected distance, then their mean, then maximize mean probability of scoring 5–6. Resolve ties by seed. The answer grid is an input. Only clue wording is optimized.
- [Round records](../../crossword/rounds.py) lock inputs, available wording, features, frozen and adaptive decisions and D07 predictions before play. Completion checks the supplied validator and replays the referee against submitted guesses. Only validated attempts enter a single atomic update. A pending plan resumes unchanged and duplicate completion adds no rows. Frozen weights stay at round zero. Development data are excluded. The journal provides hooks for a later authorized runner. No official state was created.

## Five synthetic rounds

The fixtures use invented example.org reports, the same eight invented entries with rotating topics and headline access, seed 16122026 and response seeds offset by round. The invented success probability is min(0.98, 0.32 + 0.56 × availability + 0.05 × direct + 0.10 × revealed fraction). It deliberately favors the availability predictor. There were 120 scored attempts. The comparison uses a single synthetic trajectory.

| Round | Styles changed vs frozen | Changed by latest update on this grid | Predicted worst-distance gain vs frozen | Predicted mean-distance gain vs frozen |
|---|---:|---:|---:|---:|
| 1 | 0 | 0 | 0 | 0 |
| 2 | 3 | 3 | 0.0668 | −0.0040 |
| 3 | 3 | 1 | 0.1136 | −0.0327 |
| 4 | 6 | 3 | 0.0553 | 0.0273 |
| 5 | 5 | 1 | 0.0277 | 0.0079 |

The latest-update comparison reranks the same candidate set with the immediately preceding parameters. Gains compare assignments under the current predictor. Positive means lower distance. The optimizer prioritizes the worst reader even when the mean worsens. No counterfactual guesses were generated. Predicted gains follow from the objective and cannot demonstrate actual improvement. Average pre-update log loss was 0.485 for availability and 0.529 for D07 under the invented response process.

### How much the priors still matter

Each sensitivity case reuses the same attempted labels and probes an unplayed next synthetic grid after each update. Five updates × seven configurations × two models give 70 comparisons. The last probe creates no sixth update.

| Availability case | Direct slope after five | Crossing slope after five | Max probability gap vs default at five | Next selection differences after updates 1–5 |
|---|---:|---:|---:|---|
| λ = 0.25 | 0.290 | 0.816 | 7.1 pp | 2, 2, 0, 0, 0 |
| λ = 1 | 0.169 | 0.614 | 0 | 0, 0, 0, 0, 0 |
| λ = 4 | 0.102 | 0.628 | 10.3 pp | 0, 1, 0, 0, 0 |
| Neutral direct and crossing priors | 0.132 | 0.007 | 2.2 pp | 1, 0, 0, 0, 0 |
| All centers zero | 0.110 | −0.011 | 4.3 pp | 0, 0, 0, 0, 0 |

The largest differences across all five updates reached 15.5 and 13.7 percentage points for weak and strong regularization. The intercept variants start at ±log(2). All availability cases chose the same next assignment from update three, despite persistent coefficient differences. D07 with strong regularization or zero centers still differed by one choice after five. Sensitivity is especially large for the crossing effect. Keep λ = 1 provisional and report uncertainty. There is no evidence here to tune the priors, add answer selection or change the player.

Run `python -B -m crossword.learning_report` with the local development snapshot to regenerate these offline artifacts. The test suite uses synthetic fixtures and requires no cache or credentials.
