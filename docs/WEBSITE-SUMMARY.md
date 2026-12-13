# NVIDIA LLM server results

Last updated: 2026-12-13

The December 13 audit verified storage for all ten NVIDIA routes. The benchmark coordinator now checks worker release between runs. The published scores retain their measurement dates. Tela 0.5.20 passed separate image and video launches. The desktop still uses 0.5.1.

This file supplies the NVIDIA tables on the biegle.ca test-results page. Since 2026-12-04 the main quality ranking on both servers is the shared **rank tier** (`benchmarks/shared/rank/`); the **short tool-use test** (shared item list since 2026-11-26) is the tool-calling ranking, and the 390-item test is archived. It is updated in the same commit as any change to the router or results.

## Enabled routes

| Route | Model | Quant | Engine | Engine version | Context (tokens) | Weight size (GB) | Disk | Placement |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen27b-hyperqwen | Qwen3.8-27B | AutoRound-INT4-fast-heads-INT8-embedding | HyperQwen-vLLM | vLLM 0.34.0 (HyperQwen b5f89fbe1ab5) | 86016 | 15.792 | SATA | VRAM only |
| qwen27b-sglang | Qwen3.8-27B | AutoRound-INT4-fast-heads-INT8-embedding | SGLang | d61ded5b9e2d | 57344 | 15.792 | SATA | VRAM only |
| flash-next-strata | Qwen3.8-Flash-Next | IQ3_XXS | Strata | 0.2.30 (control 0.1.79, Qwen 0.1.65 pinned) | 131072 | 75.840 | NVMe | streamed from SSD |
| glm-maya | GLM-5.3-Flash | Maya-S24 | Maya | 1.2.16 | 65536 | 94.702 | NVMe | streamed from SSD |
| deepseek-maya | DeepSeek-V4.1-Flash-1017 | UD-IQ1_S (Unsloth Dynamic3.1) | Maya | 1.2.16 | 32768 | 232.97960842 | NVMe | streamed from SSD |
| deepseek-unsloth-strata | DeepSeek-V4.1-Flash-1017 | UD-IQ1_S (Unsloth Dynamic3.1) | Strata | 0.2.13 (DSV4.1 0.1.59, frozen) | 32768 | 232.97960842 | NVMe | streamed from SSD |
| inkling-strata | Inkling 2 Mini 26B | SQ-10 | Strata | 0.2.30 (control 0.1.79, Inkling 0.1.73) | 131072 | 10.4715264 | SATA | VRAM only |
| qwen4-35b-strata | Qwen4-35B-A3B | UD-IQ4_XS (Unsloth) | Strata | 0.2.29 signed release (`strata-q4-lite` 0.1.77 + control 0.1.78), DFlash2 drafter, pinned | 131072 | 32.036540704 | SATA | partly in system memory |
| hy4-flash-strata | Tencent Hy4-Flash 220B-A12B | SQ-96 | Strata | 0.2.30 (control 0.1.79, Hy4 0.1.67) | 131072 | 158.096740352 | NVMe | partly in system memory |
| hy4-flash-maya | Tencent Hy4-Flash 220B-A12B | Maya-L | Maya | 1.2.16 | 131072 | 152.87284608 | SATA | streamed from SSD |

Weight sizes are decimal GB of served checkpoint files. The two dense Qwen routes share one checkpoint, as do the two DeepSeek routes (all five shards on one NVMe device). Hy4 on Strata uses the 3080 Ti with all experts in RAM and reads its Engram table from NVMe. Hy4 on Maya maps experts into the file cache, caches a fraction on both cards and reads table rows from SATA. Qwen4-35B-A3B keeps 8,308 experts in VRAM across the two cards and reads the rest from RAM after loading from SATA.

Strata 0.2.30 (Control 0.1.79) serves Flash-Next, Hy4 and Inkling. Flash-Next keeps its hash-verified Qwen engine 0.1.65. Qwen4 stays on 0.2.29 and DeepSeek stays on 0.2.13. Maya remains at 1.2.16.

Sources include config/maintained-profiles.json, config/daily-update-versions.json, config/sglang-runtime.json, docs/CURRENT-STATE.md, docs/DAILY-ENGINE-UPDATES.md, docs/evidence/QUALITY-BENCHMARK-20261111.md and the Hy4 trial records below.

## Speed (standard short tool-call check)

### Shared client validation (dsh-client-v1)

| API ID | Prompt / answer | Prompt / TTFT (tok/s) | First token (s) | Client decode (tok/s) | Cached tokens | Date |
|---|---:|---:|---:|---:|---|---|
| qwen3.8-27b-vllm | 5,825 / 39 | 2,102.8 | 2.77 | 83.4 | Unknown | 2026-12-12 |
| qwen4-35b-strata | 5,726 / 39 | 3,493.7 | 1.64 | 186.6 | 0 | 2026-12-12 |
| qwen3.8-flash-next-strata | 5,599 / 41 | 1,218.9 | 4.59 | 85.0 | 0 | 2026-12-12 |
| hy4-flash-strata | 5,532 / 29 | 208.0 | 26.59 | 39.3 | 0 | 2026-12-12 |
| inkling-2-mini-strata | 6,965 / 89 | 2,084.7 | 3.34 | 66.9 | 0 | 2026-12-12 |
| deepseek-v4.1-flash-maya | 5,703 / 59 | 200.8 | 28.40 | 9.0 | 0 | 2026-12-13 |
| deepseek-v4.1-flash-strata | 5,706 / 60 | 953.8 | 5.98 | 12.1 | 5,539 | 2026-12-12 |
| glm-5.3-flash-maya | 5,442 / 26 | 495.6 | 10.98 | 15.2 | 0 | 2026-12-13 |
| hy4-flash-maya | 5,523 / 26 | 29.0 | 190.25 | 24.8 | 0 | 2026-12-13 |

Hy4 on Maya uses the cold repeat with saved calibration. One strict DSH run per row, load excluded. Gross prompt rate includes any cache reuse. Client decode uses the first and last meaningful streamed deltas and can be distorted by buffering.

### Historical speed records

One short DSH web-client tool call on a roughly 5.6K–7K-token prompt, followed by the tool result, a follow-up and an owned unload. Rates and first-token time refer to the first call and exclude model load. Historical rows use engine timings where available. They are not interchangeable with client estimates. For new cross-server reports use dsh-client-v1 effective prefill, client first token and client decode, with cache state, prompt and answer counts, build, context and storage. Report the first valid run and label any repeat separately.

| Route | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Prompt tokens | Date | Engine version measured | Source | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen27b-hyperqwen | 2086.8 | 2.81 | 63.4 | not recorded | 2026-12-05 | vLLM 0.34.0 (ecec722) | docs/evidence/HYPERQWEN-ECEC722-HUMMING-20261205.md (ecec7220618a) | First load on vLLM 0.34 with int8 MLP activations through Humming; 62.7 on vLLM 0.33 the same morning. |
| qwen27b-sglang | 2219.46 | 2.785 | 60.135 | 6095 | 2026-11-05 | d61ded5b9e2d | docs/evidence/ALL-ENTRY-BENCHMARKS-20261105.md (d61ded5b9e2d) | Zero native cached tokens. |
| flash-next-strata | 1273.6 | 4.53 | 68.0 | not recorded | 2026-12-05 | 0.2.28 (control 0.1.75.0, Qwen 0.1.65) | docs/evidence/ENGINE-UPDATES-20261205-DAILY.md (e654c31512de) | Single run; 66.4 before the swap. |
| glm-maya | 504.7 | 10.98 | 13.7 | 5442 | 2026-12-13 | 1.2.16 | docs/DAILY-ENGINE-UPDATES.md (58ad9406b093) | Single run. Zero cached tokens. |
| deepseek-maya | 209.5 | 28.40 | 8.7 | 5703 | 2026-12-13 | 1.2.16 | docs/DAILY-ENGINE-UPDATES.md (58ad9406b093) | Single run. Zero cached tokens. |
| deepseek-unsloth-strata | 28.6 | 6.02 | 12.3 | not recorded | 2026-12-05 | 0.2.13 (DSV4.1 0.1.59, control 0.1.75.0) | docs/evidence/ENGINE-UPDATES-20261205-DAILY.md (e654c31512de) | Prompt reuse. |
| inkling-strata | 2137.9 | 3.32 | 65.7 | not recorded | 2026-12-05 | 0.2.28 (control 0.1.75.0, Inkling 0.1.73) | docs/evidence/ENGINE-UPDATES-20261205-DAILY.md (e654c31512de) | Single run on Inkling 5fc48465d8f7. |
| qwen4-35b-strata | 3566.9 | 1.70 | 148.9 | 5727 | 2026-12-10 | 0.2.29 signed release (`strata-q4-lite` 0.1.77 + control 0.1.78) | docs/evidence/QWEN4-STRATA-0229-20261210.md | Single run; DFlash2 spec 6 (+24.2% decode vs 119.9 tok/s before). |
| hy4-flash-strata | 212.7 | 26.45 | 26.4 | not recorded | 2026-12-05 | 0.2.28 (control 0.1.75.0, Hy4 0.1.67) | docs/evidence/ENGINE-UPDATES-20261205-DAILY.md (e654c31512de) | Single run on Hy4 4da72cca05cc. |
| hy4-flash-maya | 29.1 | 190.25 | 20.4 | 5523 | 2026-12-13 | 1.2.16 | docs/DAILY-ENGINE-UPDATES.md (58ad9406b093) | Cold repeat after calibration. Zero cached tokens. |

The SGLang token count comes from docs/evidence/validation-results/20261105-engine-refresh.json. On the frozen DeepSeek engine with earlier control, the first load after reboot measured 84.2 tok/s prefill, 67.81 s to first token and 11.7 tok/s decode on 2026-11-15 (docs/evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md).

## Retired or removed routes

| Route | Model / quant | Engine | Retired (date) | Replaced by | Weights kept or deleted | Source |
| --- | --- | --- | --- | --- | --- | --- |
| kolibri-llamacpp | Kolibri 1.1 / Q5_K_M | llama.cpp (PR 32891 build) | 2026-12-05 | qwen27b-hyperqwen (saved selections) | Deleted 2026-12-05 | docs/evidence/KOLIBRI-RETIRED-20261205.md |
| flash-next-iq4xs-strata | Qwen3.8-Flash-Next / UD-IQ4_XS-v31 | Strata | 2026-11-24 | flash-next-strata | Deleted 2026-11-25 | docs/evidence/FLASH-NEXT-IQ4XS-RETIRED-20261124.md |
| inkling-llamacpp | Inkling 2 Mini / UD-Q4_K_M | Unsloth llama.cpp | 2026-11-24 | inkling-strata | Deleted 2026-11-25 | docs/evidence/INKLING2-MINI-STRATA-ENTRY-20261124.md |
| bolt-llamacpp | Nemotron-3.5-Bolt-74B-A9B / native IQ2 | llama.cpp | 2026-11-23 | qwen27b-hyperqwen (saved selections) | Deleted | docs/CURRENT-STATE.md |
| inkling-strata (single-card 8K version) | Inkling 2 Mini / SQ-10 | Strata | 2026-11-23 | inkling-strata (two-card reintroduction 2026-11-24) | Original weights deleted | docs/evidence/INKLING2-MINI-STRATA-TRIAL-20261122.md |
| flash-next-iq1m-strata | Qwen3.8-Flash-Next / UD-IQ1_M | Strata | 2026-11-08 | flash-next-strata | Deleted | docs/evidence/FLASH-IQ1M-RETIREMENT-20261108.md |
| qwen27b-tensorfold | Qwen3.8-27B / EXL3-2.0bpw | TensorFold | 2026-11-06 | qwen27b-hyperqwen (saved selections) | Deleted | a1386c1 (README.md and dsh/configure.py) |
| bolt-vllm (native IQ2 version) | Nemotron-3.5-Bolt-74B-A9B / native IQ2 | llama.cpp | 2026-11-06 | bolt-llamacpp (rename) | Kept at rename, deleted 2026-11-23 | docs/evidence/BOLT-ID-RENAME-20261106.md |
| flash-next-iq1s-llamacpp | Qwen3.8-Flash-Next / UD-IQ1_S | llama.cpp | 2026-11-05 | flash-next-iq1m-strata | Deleted, shared table retained for IQ1_M | docs/evidence/IQ1S-WEIGHT-REMOVAL-20261105.md |
| bolt-vllm (AWQ INT4 version) | Nemotron-3.5-Bolt-74B-A9B / AWQ INT4 | vLLM | 2026-11-04 | bolt-vllm (native IQ2) | Deleted | docs/evidence/BOLT-AWQ-REMOVAL-20261104.md |
| deepseek-strata | DeepSeek-V4.1-Flash-1017 / Maya-S | Strata | 2026-11-01 | deepseek-unsloth-strata | Deleted | docs/evidence/MAYA-UNSLOTH-20261101.md |
| super-vllm | Nemotron-3.5-Super-VL-120B-A12B / W4A16-Merlin | vLLM | 2026-11-01 | qwen27b-hyperqwen (saved selections) | Deleted | docs/evidence/NEMOTRON-SUPER-REMOVAL-20261101.md |
| super-strata-trial | Nemotron-3.5-Super-VL-120B-A12B / UD-Q4_K_XL | Strata | 2026-11-01 | qwen27b-hyperqwen (saved selections) | Deleted | docs/evidence/NEMOTRON-SUPER-REMOVAL-20261101.md |
| qwen27b-llama | Qwen3.8-27B / IQ4_XS | llama.cpp | 2026-10-27 | qwen27b-hyperqwen | Deleted | docs/evidence/QWEN27B-GPU-ONLY-20261026.md |

## Main quality ranking: rank tier (shared with the AMD server)

| Rank | Route | Correct /45 | Core /30 | Items answered in budget |
|---:|---|---:|---:|---:|
| 1 | `qwen3.8-flash-next-strata` | 38 | 25 | 113 |
| 2 | `qwen3.8-27b-sglang` | 37 | 25 | 82 |
| 2 | `qwen3.8-27b-vllm` | 37 | 26 | 93 |
| 4 | `deepseek-v4.1-flash-maya` | 36 | 25 | 75 |
| 4 | `deepseek-v4.1-flash-strata` | 36 | 25 | 75 |
| 6 | `hy4-flash-maya` | 31 | 20 | 117 |
| 6 | `qwen4-35b-strata` | 31 | 21 | 144 |
| 8 | `hy4-flash-strata` | 29 | 18 | 114 |
| 9 | `glm-5.3-flash-maya` | 23 | 17 | 144 |
| 10 | `inkling-2-mini-strata` | 16 | 11 | 134 |

Flash-Next and the two Qwen3.8-27B routes were statistically indistinguishable at the 45-item checkpoint. The shared rank tier counts strict correct answers on the first 45 frozen items, including the 30-item core. Ties share rank. Temperature 0, thinking off, 15 or 30 minutes after warm-up. Coverage varies across the 144 items. Eight routes ran on December 12–13. Qwen3.8-27B SGLang and DeepSeek Strata retain their December 4 main scores and November 24 tool scores.

## Quality ranking (short tool-use test)

| Rank | Model | Quant | Engine | Route | Score | 95% interval | Single turn | Parallel calls | No tool fits | Plain calls | Multi-turn episodes | Other engines/quants (with scores) | Tie note | Date | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | DeepSeek-V4.1-Flash-1017 | UD-IQ1_S | Strata | deepseek-unsloth-strata | 67.8 | 50.4–85.2 | 32/40 | 13/15 | 10/15 | 9/10 | 5/9 | Maya UD-IQ1_S 57.9 (41.4–74.4) | single run, intervals overlap | 2026-11-24 | stored November 24 run |
| 2 | Qwen3.8-27B | AutoRound INT4 | SGLang | qwen27b-sglang | 67.2 | 50.3–84.1 | 36/40 | 13/15 | 14/15 | 9/10 | 4/9 | HyperQwen-vLLM AutoRound INT4 53.6 (38.9–68.3) | single run, intervals overlap | 2026-11-24 | stored November 24 run |
| 3 | Inkling 2 Mini 26B | SQ-10 | Strata | inkling-strata | 66.0 | 49.0–83.0 | 35/40 | 14/15 | 13/15 | 8/10 | 4/9 | none | single run, intervals overlap | 2026-12-12 | December 12–13 refresh |
| 4 | Tencent Hy4-Flash 220B-A12B | SQ-96 | Strata | hy4-flash-strata | 54.2 | 37.4–71.0 | 30/40 | 10/15 | 13/15 | 7/10 | 3/9 | Maya (Maya-L IQ4_XS) 52.4 (37.6–67.2) | single run, intervals overlap | 2026-12-13 | December 12–13 refresh |
| 5 | GLM-5.3-Flash | Maya-S24 | Maya | glm-maya | 49.3 | 37.8–60.8 | 35/40 | 13/15 | 12/15 | 10/10 | 1/9 | none | single run, intervals overlap | 2026-12-12 | December 12–13 refresh |
| 6 | Qwen3.8-Flash-Next | IQ3_XXS | Strata | flash-next-strata | 48.6 | 33.5–63.8 | 30/40 | 10/15 | 11/15 | 9/10 | 2/9 | none | single run, intervals overlap | 2026-12-12 | December 12–13 refresh |
| 7 | Qwen4-35B-A3B | UD-IQ4_XS | Strata 0.2.29 DFlash2 | qwen4-35b-strata | 46.1 | 30.8–61.4 | 28/40 | 8/15 | 13/15 | 7/10 | 2/9 | none | single run, intervals overlap | 2026-12-13 | December 12–13 refresh |

Single-turn accuracy on 40 items and the pass rate on nine shared multi-turn episodes each contribute half the score. Six additional episodes for larger models are excluded from the ranking. The 95% intervals use the normal approximation over both groups. The small episode count makes the order sensitive to a few answers. One row per model shows its highest-scoring route. Eight routes ran on December 12–13. Qwen3.8-27B SGLang and DeepSeek Strata retain their December 4 main scores and November 24 tool scores.

## Mix quality test (not the ranking)

| Route | Tier | Overall | Knowledge | Maths | Code | Instructions | Reasoning | Tools | Wall (min) | Limit (min) | Date | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| flash-next-strata | small | 97.2 | 5/6 | 6/6 | 5/5 | 7/7 | 6/6 | 6/6 | 3:35 | 15 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| hy4-flash-strata | large | 94.8 | 6/6 | 6/6 | 5/5 | 6/7 | 5/6 | 6/6 | 9:05 | 30 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| deepseek-unsloth-strata | large | 94.4 | 6/6 | 6/6 | 5/5 | 7/7 | 4/6 | 6/6 | 9:51 | 30 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| hy4-flash-maya | large | 94.4 | 5/6 | 6/6 | 5/5 | 7/7 | 5/6 | 6/6 | 17:59 | 30 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| deepseek-maya | large | 91.7 | 5/6 | 6/6 | 5/5 | 7/7 | 4/6 | 6/6 | 10:55 | 30 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| inkling-strata | small | 89.7 | 5/6 | 6/6 | 5/5 | 5/7 | 5/6 | 6/6 | 1:25 | 15 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| qwen27b-sglang | small | 88.3 | 5/6 | 6/6 | 4/5 | 7/7 | 5/6 | 5/6 | 4:54 | 15 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| kolibri-llamacpp (retired 2026-12-05) | small | 86.1 | 5/6 | 6/6 | 5/5 | 7/7 | 2/6 | 6/6 | 4:48 | 15 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| glm-maya | large | 86.0 | 5/6 | 5/6 | 4/5 | 6/7 | 5/6 | 6/6 | 4:34 | 30 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |
| qwen27b-hyperqwen | small | 85.6 | 5/6 | 6/6 | 4/5 | 7/7 | 4/6 | 5/6 | 6:17 | 15 | 2026-11-26 | docs/evidence/MIX-TEST-LIVE-20261126.md |

A broad short test asked for by the owner and built by the council: 36 items, the same for every route (6 knowledge and 6 maths from MMLU-Pro, 5 easy LiveCodeBench, 7 IFEval, 6 BIG-Bench Hard, 6 BFCL single-turn tool calls), with a 15-minute limit for smaller models and 30 minutes for larger ones. Overall = mean of the six category accuracies. All ten enabled routes ran live through the router on 2026-11-26, one at a time; every route finished inside its limit and scored all 36 items.

This test does **not** rank the models: no pair of routes is separated (smallest paired p = 0.125 before adjustment; the 95% interval is about ±23 points), because 24 of the 36 items were right on all ten routes. The main ranking is the shared rank tier above, and the tool-calling ranking is the short tool-use test. Design: docs/QUALITY-MIX-TEST-PLAN.md.

## Archived: 390-item test (not the ranking)

| Rank | Model | Quant | Engine | Score (macro %) | 95% interval | MMLU-Pro | AIME 2025 | LiveCodeBench | BFCL single | BFCL multi | Other engines/quants (with scores) | Tie note | Date |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | DeepSeek-V4.1-Flash-1017 | UD-IQ1_S (Unsloth Dynamic3.1) | Strata | 73.0 | 67.3–78.4 | 86.7% | 76.7% | 55.0% | 90.0% | 56.7% | Maya 72.4% | Tied with Maya and Qwen 27B | 2026-11-11 |
| 2 | Qwen3.8-27B | AutoRound-INT4-fast-heads-INT8-embedding | SGLang | 68.1 | 62.3–73.9 | 85.7% | 66.7% | 50.0% | 91.7% | 46.7% | HyperQwen-vLLM 68.0% | Tied with HyperQwen, DeepSeek and Flash-Next | 2026-11-12 |
| 3 | Qwen3.8-Flash-Next | IQ3_XXS | Strata | 62.0 | 56.5–67.5 | 85.2% | 73.3% | 58.3% | 73.3% | 20.0% | Strata UD-IQ4_XS-v31 65.5% (retired) | Tied with IQ4_XS, Qwen 27B and GLM | 2026-11-11 |
| 4 | GLM-5.3-Flash | Maya-S24 | Maya | 57.2 | 52.1–62.3 | 86.2% | 6.7% | 55.0% | 91.7% | 46.7% | None | Tied with Flash-Next IQ3_XXS | 2026-11-11 |

Kept for reference only; the main ranking is the shared rank tier and tool-calling is ranked by the short tool-use test above. Rank orders the best enabled route for each scored model. Dates identify the dated results. The first five routes ran over 2026-11-10 to 2026-11-11. Qwen on SGLang and DeepSeek on Maya ran on 2026-11-12. The larger Flash-Next quant ran over 2026-11-17 to 2026-11-18.

Each route answered the same 390 items with thinking off as served and one generation per item. The macro score weights five benchmarks equally. MMLU-Pro contributed 210 items, AIME 2025 contributed 30, LiveCodeBench contributed 60, and BFCL v4 contributed 60 single-turn items and 30 multi-turn episodes.

A tie means the paired 95% interval includes zero. No adjacent entries in the original ranking separated. Neither same-checkpoint engine pair separated on any individual benchmark. DeepSeek exceeded both Flash-Next quants and GLM. The two Flash-Next quants tied (paired difference −2.0 to +8.9 points).

Inkling 2 Mini on inkling-strata and Hy4-Flash on both routes are **not tested** on this benchmark. The separate Inkling llama.cpp trial used thinking on. Sources are docs/evidence/QUALITY-BENCHMARK-20261111.md and docs/CURRENT-STATE.md.

## Trials (not router entries)

| Model | Quant | Engine | Date | Status | Key results | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Nemotron-3.5-Bolt-74B-A9B | AWQ INT4 | vLLM and SGLang startup trials | 2026-10-31 | trial, not for the website | see source | docs/evidence/NEMOTRON-INT4-OFFLOAD-20261031.md |
| Nemotron-3.5-Super-VL-120B-A12B | W4A16-Merlin | vLLM and SGLang startup trials | 2026-10-31 | trial, not for the website | see source | docs/evidence/NEMOTRON-INT4-OFFLOAD-20261031.md |
| Nemotron-3.5-Bolt-74B-A9B | AWQ INT4 | vLLM pageable offload | 2026-10-31 | trial, not for the website | see source | docs/evidence/GPU-PAIR-AUX-OPTIMIZATION-20261031.md |
| Nemotron-3.5-Bolt-74B-A9B | AWQ INT4 | vLLM compact prefetch | 2026-10-31 | trial, not for the website | see source | docs/evidence/BOLT-MAYA-RELIABILITY-20261031.md |
| Nemotron-3.5-Bolt-74B-A9B | native IQ2 | llama.cpp 11909 offload screen | 2026-11-04 | trial, not for the website | see source | docs/evidence/BOLT-NATIVE-IQ2-20261104.md |

The two Nemotron startup screens ended before inference. Super used dummy weights. The pageable Bolt trial hit its reserve guard. The isolated compact-prefetch run measured 0.452 tok/s decode. Native IQ2 with a 384 MiB fit target later reached 67.49 tok/s decode. The retirement table records the eventual router deployments.

## Hardware and measurement conditions

| Component | Results measured on | Source |
| --- | --- | --- |
| CPU | Intel Core i9-13900KS | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |
| Motherboard | MSI MPG Z690 Carbon WiFi DDR5 (MS-7D30) | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |
| Installed RAM | 96 GB DDR5 | docs/evidence/RAM96-RESTORATION-20261104.md |
| Usable RAM | 91.76984787 GiB | docs/evidence/RAM96-RESTORATION-20261104.md |
| GPU 0 | NVIDIA GeForce RTX 3080 Ti 12 GB | README.md |
| GPU 1 | NVIDIA GeForce RTX 3080 10 GB | README.md |
| PCIe links | PCIe 4.0 x8 per GPU | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |
| GPU transport | Host-staged, no P2P | docs/HISTORY.md |
| System drive | NVMe | README.md |
| SATA drive | Samsung SSD 870 QVO | docs/STORAGE-POLICY.md |
| OS | Ubuntu 26.04 | docs/evidence/VALIDATION-20261026.md |
| Kernel | 7.0.0-44-generic | docs/HISTORY.md |
| NVIDIA driver | 615.71.09 (stock signed open modules) | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |

| Date | Change in measurement conditions | Source |
| --- | --- | --- |
| 2026-10-26 | Original i5-13600KF host with 64 GB DDR5 and NVIDIA 595.99.02 | docs/evidence/BENCHMARK-20261026.md |
| 2026-10-26 | Both GPUs tensor-unlocked on kernel 7.0.0-38-generic | docs/evidence/BENCHMARK-UNLOCK-20261026.md |
| 2026-10-27 | GPU-resident dense weights moved to SATA, SSD-streaming profiles kept on NVMe | docs/STORAGE-POLICY.md |
| 2026-10-28 | One DIMM removed, leaving 45.55 GiB usable | docs/evidence/REDUCED-RAM-20261028.md |
| 2026-10-29 | 64 GB restored, 61.3013 GiB usable on kernel 7.0.0-42-generic | docs/evidence/FULL-RAM-RESTORATION-20261029.md |
| 2026-10-31 | NVIDIA 615.71.09 with a custom P2P driver and an external switch | docs/HISTORY.md |
| 2026-10-31 | Unlock 2.0.0 verified on both RTX 3080-series GPUs and the RTX 3060 | docs/evidence/UNLOCK-V2-BENCHMARK-20261031.md |
| 2026-11-01 | RTX 3060 permanently removed, switched pair P2P verified | docs/evidence/P2P-PERMANENT-PAIR-20261101.md |
| 2026-11-02 | Headless configuration adopted a 256 MiB free-VRAM floor per GPU | docs/evidence/HEADLESS-VRAM256-20261102.md |
| 2026-11-03 | Z690 and i9-13900KS installed with temporary 32 GB RAM and UHD 770 desktop | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |
| 2026-11-03 | Switch and Crucial NVMe removed, stock signed 615.71.09 restored on direct x8/x8 without P2P | docs/evidence/Z690-13900KS-MIGRATION-20261103.md |
| 2026-11-04 | 96 GB RAM qualified with verified early GPU unlock and host-staged transport | docs/evidence/RAM96-RESTORATION-20261104.md |
| 2026-11-09 | Launchers enforce host staging and clear the native P2P flag | docs/HISTORY.md |
| 2026-11-12 | Reboot onto kernel 7.0.0-43, GPU unlock verified again | docs/HISTORY.md |
| 2026-11-26 | Reboot onto kernel 7.0.0-44-generic, GPU unlock verified again | docs/CURRENT-STATE.md |
