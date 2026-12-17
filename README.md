# Local LLM benchmarks · RTX 3080 Ti + RTX 3080

[Set up the same hardware](docs/LOCAL-SETUP.md) · [All benchmark tables](docs/WEBSITE-SUMMARY.md) · [Compare your results](docs/BENCHMARK-REPORTING.md) · [Documentation](docs/README.md)

What can two unequal Ampere cards run together? These measurements come from **one Linux machine** with a 12 GB RTX 3080 Ti, a 10 GB RTX 3080, an i9-13900KS and 96 GB DDR5. The cards exchange data through host memory with GPU peer access off. One model runs at a time.

| If you want… | Start with | Why |
|---|---|---|
| A small first download | [Inkling 2 Mini on Strata](docs/LOCAL-SETUP.md#2-stage-inkling-on-sata) | One 10.47 GB file, automatic split across both cards |
| Fast replies | Qwen4 35B on Strata | 144.4 tokens/s with DFlash2, 1.67 s to first token after load |
| The highest measured quality score | Flash-Next on Strata | 38/45, one answer ahead of both Qwen 27B engines |
| A large model streamed from NVMe | [DeepSeek Flash 1214](docs/LOCAL-SETUP.md#larger-models) | Two engines share one 231.47 GB checkpoint |

## Speed and storage

December 17, 2026 snapshot. Each row is a short DeepSeek Harness (DSH) tool call with roughly 5,400–7,300 prompt tokens. **Prefill** measures prompt processing. **First token** measures the wait once the worker is loaded. **Decode** measures generation. The table uses engine rates, rounded for readability. [Client streaming rates, cache counts and measurement dates](docs/WEBSITE-SUMMARY.md#speed-standard-short-tool-call-check) are recorded separately.

| Model / quant | Engine | Prefill (tok/s) | First token (s) | Decode (tok/s) | Context (tokens) | Weights (GB) | Drive |
|---|---|---:|---:|---:|---:|---:|---|
| **GPU resident** | | | | | | | |
| Inkling 2 Mini SQ-10 | Strata | 2,066.7 | 3.58 | 65.1 | 131,072 | 10.47 | SATA |
| Qwen3.8 27B AutoRound INT4 | HyperQwen / vLLM | 2,201.0 | 2.66 | 63.7 | 86,016 | 15.79 | SATA |
| Qwen3.8 27B AutoRound INT4 | SGLang | 2,219.5 | 2.79 | 60.1 | 57,344 | 15.79 | SATA |
| **GPU and host RAM** | | | | | | | |
| Qwen4 35B-A3B UD-IQ4_XS | Strata + DFlash2 | 3,859.4 | 1.67 | **144.4** | 131,072 | 32.04 | SATA |
| **Reads from NVMe during generation** | | | | | | | |
| Qwen3.8 Flash-Next IQ3_XXS | Strata + MTP | 1,097.4 | 5.58 | 54.6 | 131,072 | 75.84 | NVMe |
| Hy4-Flash SQ-96 | Strata | 222.5 | 26.79 | 25.7 | 131,072 | 158.10 | NVMe |
| GLM-5.3 Flash Maya-S24 | Maya | 509.4 | 11.54 | 13.9 | 65,536 | 94.70 | NVMe |
| DeepSeek V4.1 Flash 1214 IQ1_M | Maya | 297.1 | 22.25 | 13.1 | 32,768 | 231.47 | NVMe |
| DeepSeek V4.1 Flash 1214 IQ1_M | Strata | 393.9 | 16.24 | 13.8 | 32,768 | 231.47 | NVMe |

- **Disk planning.** Sizes are decimal GB of base weights. Count each Qwen 27B and DeepSeek pair once. Qwen4 takes 57.33 GB with its packs. Hy4 keeps experts in RAM and reads Engram rows from NVMe.
- **Measurement limits.** These are single runs. SGLang was measured November 5, HyperQwen and DeepSeek Strata December 14 and the six remaining routes December 17. Context is the configured limit. These prompts exercise only part of it.
- **Reproduction.** See [engine builds and paths](docs/CURRENT-STATE.md#nine-enabled-text-routes-v1models), [weight placement](docs/STORAGE-POLICY.md#current-placement) and [machine-readable settings](config/maintained-profiles.json).

## Quality ranking

The [rank tier](benchmarks/shared/rank/README.md) uses 144 questions in a fixed order. Ranking compares the **first 45** strict grades, including the 30-question core. The last column shows how far each route got after warm-up in 15 minutes for small models or 30 minutes for large ones. A larger attempt count indicates more coverage.

| Rank | API model ID | Correct / 45 | Core / 30 | Attempted / 144 |
|---:|---|---:|---:|---:|
| 1 | `qwen3.8-flash-next-strata` | 38 | 25 | 113 |
| 2 | `qwen3.8-27b-sglang` | 37 | 25 | 82 |
| 2 | `qwen3.8-27b-vllm` | 37 | 26 | 93 |
| 4 | `deepseek-v4.1-flash-maya` | 33 | 24 | 47 |
| 5 | `qwen4-35b-strata` | 31 | 21 | 144 |
| 6 | `hy4-flash-strata` | 29 | 18 | 114 |
| 7 | `glm-5.3-flash-maya` | 23 | 17 | 144 |
| 8 | `inkling-2-mini-strata` | 16 | 11 | 134 |
| — | `deepseek-v4.1-flash-strata` | — | 25 | 35 |

The top three scores were statistically indistinguishable. DeepSeek 1214 on Strata reached item 35, so it has a core score only. Both DeepSeek runs preceded the expert-cache tuning shown in the speed table. No new rank is inferred from faster generation.

**Tool calling** has a [separate ranking](docs/WEBSITE-SUMMARY.md#quality-ranking-short-tool-use-test) based on 40 single turns and nine multi-turn episodes. The DeepSeek scores there belong to retired release 1017. A successful short DSH speed check establishes that the tool exchange works.

## Build and compare

1. [Check your hardware and bring up one model](docs/LOCAL-SETUP.md). The public checkout contains code, settings and measurements. Supply your own runtimes, model files and local credentials.
2. [Send a first request](docs/LOCAL-SETUP.md#5-check-the-api) through the OpenAI-compatible router. Use the API IDs above. [Name mapping](benchmarks/shared/models.json) connects them to internal profile names.
3. [Record a comparable run](docs/BENCHMARK-REPORTING.md). Keep model loading, prompt processing and generation separate.

For other workloads, browse the [image and video samples](assets/samples/comfy/README.md). For implementation details, see the [router](network/README.md), [benchmark code](benchmarks/shared/README.md), [operating guides and evidence](docs/README.md) or [change history](docs/HISTORY.md).
