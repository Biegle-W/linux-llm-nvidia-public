# Qwen4-35B-A3B (`qwen4-35b-strata`): quality test, December 4, 2026

Owner, December 4: "run quality test for qwen 4 on both server, and add it to ranking". The route ran the shared quality tests ([benchmarks/shared](../../benchmarks/shared/README.md#tests)) live through the router (`http://127.0.0.1:10100`) under its shared API name `qwen4-35b-strata`. Before the run `gpu-unlock-health` was VERIFIED, `data/GPU-LOCK` was absent and the router was idle. Engines and settings are as in [the entry](QWEN4-35B-A3B-STRATA-ENTRY-20261204.md) (Strata PR #7774 build, UD-IQ4_XS, MTP spec 2, both cards, experts beyond 7,478 in RAM). Another session was checksumming model files read-only at low priority at the same time; the load took 29 s.

## Short tool-use test (larger tier: experts in RAM)

`quality/fast/fast.sh qwen4-35b-strata large`, run ID `qwen4-20261204` (item data not committed). BFCL v4, the shared 55 items, seed 20261122, temperature 0.6, top-p 0.95, 2,048 tokens, thinking as served (off), one request at a time.

| Score (49 items) | 95% interval | Single turn | Parallel | No tool fits | Plain | Episodes (9) | Larger tier (15 episodes) | Item time | Load |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **56.2** | 38.6–73.8 | 29/40 | 7/15 | 13/15 | 9/10 | 4/9 | 6/15 | 4.0 min | 29 s |

Coverage: all 40 single-turn items and all 15 episodes scored, no item timeouts. Episodes by kind (of 5): base 4, missing parameter 1, missing function 1. Across all 55 items: 35 correct, 17 wrong, 2 malformed tool calls, 1 without an answer.

**Rank: 4 of 8 models**, between Hy4-Flash (58.5) and GLM-5.3-Flash (49.3). One run is about ±18 points; it is not separated from any other model.

The model stayed loaded about 20 s after the runner finished, as in the November 24 rerun; the driver's unload cleared both cards to 1 MiB.

## gBench template and tool cases

`scripts/gbench_template_check.py --model qwen4-35b-strata`: **6 of 6 passed** (both chat-template pairs healthy), warm-up 17.6 s, gBench 4.5 s, owned unload. The pinned Qwen4 tokenizer revision (`849378c8db0d`) keeps its Hugging Face-format files in `tokenizer-compat/`. The standard files at the repository root are a custom tiktoken tokenizer, so `--setup` fetched only the configs. The five `tokenizer-compat/` files from the same revision were placed in `models/tokenizers/Qwen__Qwen4-35B-A3B/849378c8db0d/` (not committed).

Afterwards: both cards at 1 MiB, router idle, no GPU-LOCK.

## Rank tier (main quality ranking since December 4)

Owner, 12:15 UTC: "they should be the same" (the main quality rankings of the two servers). AMD's rank tier is now shared in [`benchmarks/shared/rank`](../../benchmarks/shared/rank/README.md) and runs here through the router with the local API key: `scripts/rank_tier_run.sh OUT qwen4-35b-strata:large` (guards: `gpu-unlock-health` VERIFIED, no GPU-LOCK, router idle; the sandbox check passed; owned unload afterwards). Speed file: [config/rank-speeds.json](../../config/rank-speeds.json). The items file (public-suite items with gold answers, sha256 `9c7929bf…117de`, the same as AMD's) is in `data/rank-pub/`, not committed. Large class (30 minutes), temperature 0, thinking off.

**All 144 items in 6.4 minutes**, no errors or capped answers, 2 answers the frozen grader could not read. Correct: **21 of the 30-item core, 32 of 45, 101 of 144** ([numbers](benchmark-results/20261204-rank-tier-qwen4.json)).

| Checkpoint | 30 | 45 | 60 | 75 | 90 | 105 | 120 | 135 | 144 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Correct | 21 | 32 | 44 | 53 | 66 | 75 | 89 | 95 | 101 |

First 45 items by category: code 3/6, instructions 5/7, knowledge 11/11, math 7/7, reasoning 1/6, tools 5/8. The AMD server's run of the same route the same morning: 23/30, 31/45, 99/144 (seventh of eleven AMD routes at 45 items).

**Rank: the only NVIDIA route on this test so far.** The other ten enabled routes have not run it. That is about 3.5-4 hours one route after another, and the owner has not asked for it yet. Until they run, the full order on this server is the short tool-use test above, now the tool-calling ranking.
