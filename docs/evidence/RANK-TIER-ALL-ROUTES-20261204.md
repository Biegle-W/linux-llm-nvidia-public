# Rank tier on all eleven NVIDIA routes, December 4, 2026

Owner, 12:39 UTC: "go", to run the shared rank tier ([benchmarks/shared/rank](../../benchmarks/shared/rank/README.md)) on the other ten enabled routes. `qwen4-35b-strata` ran it that morning ([QWEN4-QUALITY-20261204.md](QWEN4-QUALITY-20261204.md#rank-tier-main-quality-ranking-since-december-4)). Its settings were unchanged: temperature 0, thinking off, frozen order and token caps, small routes 15 minutes, large routes 30 minutes, counted after the warm-up.

**How it ran.** The routes ran one after another through the router (`http://127.0.0.1:10100`) under their shared API names, from 12:43 to 16:33 UTC. Each route was its own `scripts/rank_tier_run.sh` call, so a harness failure would skip only that route. None failed. Before each route the script checked `gpu-unlock-health` (VERIFIED), `data/GPU-LOCK` (absent) and the router (idle). After each route an owned unload brought both cards to 1 MiB. No engine, route or test setting changed. The only addition is ten entries in [config/rank-speeds.json](../../config/rank-speeds.json). The runner needs an entry for each route; it only sets the relative cost of items, from each route's latest DSH smoke rates. Classes follow the owner's brief: small = both Qwen3.8-27B routes, Flash-Next, Inkling, Kolibri; large = GLM, both DeepSeek, both Hy4-Flash.

## Ranking at the common checkpoint (75 items)

Every route answered at least 75 items (the fewest were both DeepSeek routes at 75), so 75 is the largest checkpoint all eleven share. The tests are exact paired McNemar tests over all 55 pairs, Holm-corrected at α = 0.05, by the same method and scorer (`score_rank.py`) as AMD. Routes that share a letter are not separated.

| Rank | Route | Class | Core /30 | /45 | **/75** | Group (75) | Items answered | Minutes |
|---:|---|---|---:|---:|---:|---|---:|---:|
| 1 | qwen3.8-27b-sglang | small | 25 | 37 | **62** | A | 82 | 14.9 / 15 |
| 1 | qwen3.8-27b-vllm | small | 28 | 39 | **62** | A | 77 | 14.6 / 15 |
| 1 | qwen3.8-flash-next-strata | small | 25 | 38 | **62** | A B | 111 | 14.6 / 15 |
| 4 | deepseek-v4.1-flash-strata | large | 25 | 36 | **60** | A | 75 | 30.0 / 30 |
| 5 | deepseek-v4.1-flash-maya | large | 22 | 33 | **58** | A B | 75 | 29.5 / 30 |
| 6 | kolibri-1.1-llamacpp | small | 21 | 32 | **56** | A B | 118 | 14.8 / 15 |
| 7 | hy4-flash-maya | large | 19 | 30 | **54** | A B | 118 | 30.0 / 30 |
| 7 | hy4-flash-strata | large | 19 | 30 | **54** | A B | 115 | 29.1 / 30 |
| 9 | qwen4-35b-strata | large | 21 | 32 | **53** | A B | 144 | 6.4 / 30 |
| 10 | glm-5.3-flash-maya | large | 16 | 24 | **44** | B C | 144 | 22.2 / 30 |
| 11 | inkling-2-mini-strata | small | 11 | 16 | **27** | C | 134 | 15.0 / 15 |

**Separated pairs at 75 (12 of 55).** Inkling is below every other route. GLM is below both Qwen3.8-27B routes and `deepseek-v4.1-flash-strata` (Holm p 0.039-0.041; Flash-Next against GLM is p 0.062, not separated). No other pair separates: the top nine routes (53-62 of 75) are statistically one group. At the 30-item core only 3 pairs separate, and at 45 items 7.

Per category, first 75 items (code 11, instructions 11, knowledge 19, maths 11, reasoning 10, tools 13): the Qwen3.8-27B routes and Flash-Next lead on reasoning (8/10, the rest 2-4). Inkling scores 0/11 on maths and 5/19 on knowledge, see below.

**Inkling's low score is mostly format.** 22 of its first 75 answers (43 of 134 overall, maths and knowledge) are malformed. The reply ends with two `ANSWER:` lines run together, for example `ANSWER: BANSWER: B` or `ANSWER: 4ANSWER: 16/5`, so the frozen grader cannot read a single answer and counts it as wrong. About half of its replies (63 of 134) also carry reasoning text although thinking is requested off. This is recorded as measured. Nothing was tuned, and the route stays as it is.

Other notes: `qwen3.8-27b-vllm` had 6 capped answers in the first 75 (`sglang` 3), counted wrong. `deepseek-v4.1-flash-strata` and `hy4-flash-maya` stopped at the deadline; the others stopped when the next estimate no longer fitted (Qwen4 and GLM finished all 144). The extended checkpoints (90-120) cover only the routes that reached them and are in the private ranking report.

Numbers: [benchmark-results/20261204-rank-tier-all-routes.json](benchmark-results/20261204-rank-tier-all-routes.json). The raw answers, grades and full ranking report (`data/rank-tier-20261204/`) are not committed.

Afterwards: router idle, both cards at 1 MiB, no GPU-LOCK.
