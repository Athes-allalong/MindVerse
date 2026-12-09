# MindVerse results

A dash means not measured yet. Do not put estimates in its place.

## Table V

| Metric | Result |
| --- | --- |
| Lesson schema validity (%) | 100.0 |
| Game schema validity (%) | 26.7 |
| Generation time (s), mean ± SD | 9.8 ± 1.4 |
| Grading time (s), mean ± SD | 1.0 ± 0.2 |
| Evaluator agreement (%), key-derived labels only | 100.0 |
| Usability (SUS) | from the student study |

## Table VI

| Item | Value |
| --- | --- |
| Model | gemini/gemini-3.5-flash-lite |
| CrewAI / Python | 1.15.50 / 3.12.3 |
| Test topics | 5: Photosynthesis, Python loops, CPU scheduling in operating systems, Causes of World War II, Database normalization |
| Runs per topic and level | 1 |
| Total lessons generated | 15 with MindVerse, 45 including both baselines (load test not counted) |
| Graded submissions | 14 submissions, 42 gradings |
| Raters / students | fill in yourself |
| Machine, dates | Linux x86_64, 2 CPU cores; 2026-12-09 |

## Table VIII

| Stage | Beg. valid % | Int. valid % | Adv. valid % | Time (s) | Tokens |
| --- | --- | --- | --- | --- | --- |
| Teacher | 100.0 | 100.0 | 100.0 | 3.3 ± 0.6 | 1677 |
| Game Generator | 20.0 | 20.0 | 40.0 | 3.5 ± 0.9 | 4534 |
| Evaluator (key) | 20.0 | 20.0 | 40.0 | 3.1 ± 0.7 | 3128 |
| Full pipeline | 20.0 | 20.0 | 40.0 | 9.8 ± 1.4 | 9339 |

Games chosen: tiles 73.3%, blanks 6.7%, puzzles 20.0%. Failures (a lesson can have several): lesson 0, game 11, key 11.

## Table IX

| Metric | Single prompt | Two agents | MindVerse |
| --- | --- | --- | --- |
| Valid lesson, game and key (%) | 93.3 | 40.0 | 26.7 |
| Factual correctness (1–5) | – | – | – |
| Completeness (1–5) | – | – | – |
| Fit to level (1–5) | – | – | – |
| Game–lesson match (1–5) | – | – | – |
| Generation time (s) | 2.4 ± 0.4 | 6.4 ± 0.7 | 9.8 ± 1.4 |
| Tokens per lesson | 842 | 6010 | 9339 |
| API cost per lesson (USD) | – | – | – |

Ratings cover run 1 only, and only lessons with a valid lesson and game (24 items). Inter-rater agreement (quadratic weighted kappa, all four scores pooled): –. MindVerse lessons where at least one rater found a factual error: –% of 0; of those, repeated in the game or key: –%.

## Table X

| Submission type | n (labelled) | Rule % | LLM % | Same verdict on repeat % | Time (s) |
| --- | --- | --- | --- | --- | --- |
| Tiles | 0 | – | – | – | – |
| Puzzle | 9 | 100.0 | 100.0 | 100.0 | 1.1 ± 0.2 |
| Blanks, exact | 3 | 100.0 | 100.0 | 100.0 | 0.9 ± 0.2 |
| Blanks, reworded | 0 | – | – | 100.0 | 0.8 ± 0.1 |
| Blanks, partial or ambiguous | 0 | – | – | 100.0 | 0.8 ± 0.0 |

Each submission was graded 3 times; LLM % counts every grading. Rule % is 100 by construction for tiles, puzzles and exact blanks, because those labels come from the rule. Wrongly accepted: 0.0% of gradings of incorrect submissions. Wrongly rejected: 0.0% of gradings of correct ones. Gradings with no usable verdict: 0. Agreement between the two people: kappa = – on 0 answers; 0 where they disagreed are left out of the table.

## Table XII

| Simultaneous users | Requests | Median time (s) | 95th percentile (s) | Failed % |
| --- | --- | --- | --- | --- |
| 1 | 5 | 9.0 | 9.0 | 80.0 |
| 5 | 5 | – | – | 100.0 |
| 10 | 10 | – | – | 100.0 |

Times are for successful requests.

Load errors seen:
- incomplete or invalid lesson/game
- {"detail":"Error: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: 
