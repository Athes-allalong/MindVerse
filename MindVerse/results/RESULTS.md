# MindVerse results

A dash means not measured yet. Do not put estimates in its place.

## Table V

| Metric | Result |
| --- | --- |
| Lesson schema validity (%) | 100.0 |
| Game schema validity (%) | 93.3 |
| Generation time (s), mean ± SD | 34.7 ± 27.5 |
| Grading time (s), mean ± SD | 6.3 ± 16.1 |
| Evaluator agreement (%), key-derived labels only | 100.0 |
| Usability (SUS) | from the student study |

## Table VI

| Item | Value |
| --- | --- |
| Model | gemini/gemini-3.1-flash-lite |
| CrewAI / Python | 1.15.50 / 3.12.3 |
| Test topics | 5: Photosynthesis, Python loops, CPU scheduling in operating systems, Causes of World War II, Database normalization |
| Runs per topic and level | 1 |
| Total lessons generated | 15 with MindVerse, 45 including both baselines (load test not counted) |
| Graded submissions | 64 submissions, 192 gradings |
| Raters / students | fill in yourself |
| Machine, dates | Linux x86_64, 2 CPU cores; 2026-12-09 |

## Table VIII

| Stage | Beg. valid % | Int. valid % | Adv. valid % | Time (s) | Tokens |
| --- | --- | --- | --- | --- | --- |
| Teacher | 100.0 | 100.0 | 100.0 | 11.8 ± 13.1 | 1744 |
| Game Generator | 100.0 | 100.0 | 80.0 | 15.6 ± 19.4 | 4674 |
| Evaluator (key) | 100.0 | 100.0 | 80.0 | 7.3 ± 11.5 | 2036 |
| Full pipeline | 100.0 | 100.0 | 80.0 | 34.7 ± 27.5 | 8454 |

Games chosen: tiles 6.7%, blanks 73.3%, puzzles 20.0%. Failures (a lesson can have several): lesson 0, game 1, key 1.

## Table IX

| Metric | Single prompt | Two agents | MindVerse |
| --- | --- | --- | --- |
| Valid lesson, game and key (%) | 100.0 | 100.0 | 93.3 |
| Factual correctness (1–5) | – | – | – |
| Completeness (1–5) | – | – | – |
| Fit to level (1–5) | – | – | – |
| Game–lesson match (1–5) | – | – | – |
| Generation time (s) | 7.1 ± 8.8 | 43.4 ± 53.9 | 34.7 ± 27.5 |
| Tokens per lesson | 705 | 6544 | 8454 |
| API cost per lesson (USD) | – | – | – |

Ratings cover run 1 only, and only lessons with a valid lesson and game (44 items). Inter-rater agreement (quadratic weighted kappa, all four scores pooled): –. MindVerse lessons where at least one rater found a factual error: –% of 0; of those, repeated in the game or key: –%.

## Table X

| Submission type | n (labelled) | Rule % | LLM % | Same verdict on repeat % | Time (s) |
| --- | --- | --- | --- | --- | --- |
| Tiles | 0 | – | – | – | – |
| Puzzle | 9 | 100.0 | 100.0 | 100.0 | 6.0 ± 10.7 |
| Blanks, exact | 33 | 100.0 | 100.0 | 100.0 | 6.9 ± 18.0 |
| Blanks, reworded | 0 | – | – | 90.9 | 3.1 ± 4.3 |
| Blanks, partial or ambiguous | 0 | – | – | 100.0 | 8.0 ± 20.7 |

Each submission was graded 3 times; LLM % counts every grading. Rule % is 100 by construction for tiles, puzzles and exact blanks, because those labels come from the rule. Wrongly accepted: 0.0% of gradings of incorrect submissions. Wrongly rejected: 0.0% of gradings of correct ones. Gradings with no usable verdict: 0. Agreement between the two people: kappa = – on 0 answers; 0 where they disagreed are left out of the table.

## Table XII

| Simultaneous users | Requests | Median time (s) | 95th percentile (s) | Failed % |
| --- | --- | --- | --- | --- |
| 1 | 5 | 22.6 | 28.8 | 0.0 |
| 5 | 5 | – | – | 100.0 |

Times are for successful requests.

Load errors seen:
- {"detail":"Error: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: 
