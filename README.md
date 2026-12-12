# Linux LLM NVIDIA — public reference

A home LLM server on native Linux with two consumer GPUs: an **RTX 3080 Ti (12 GB)** and an **RTX 3080 (10 GB)**, no peer-to-peer link between them, 92 GiB of RAM, an NVMe system drive and a SATA SSD for model weights. One authenticated, OpenAI-compatible router serves **ten text models**, loading one at a time on demand. Large mixture-of-experts models run by keeping the busy parts on the GPUs and the rest in RAM or streamed from SSD. RAM, VRAM, swap, memory-pressure and temperature guards stop a worker when it starts to starve the machine. Engine updates are researched, installed and checked by hand before they are kept. ComfyUI and Tela MiniMax H3 add image and video generation.

This repository is the curated public export of the private operational repository. Everything here is kept current with the live server: models, engines, test results and the procedures used to produce them.

**Start here:** [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md) (what is live now) · [docs/WEBSITE-SUMMARY.md](docs/WEBSITE-SUMMARY.md) (tables read by the website) · [docs/README.md](docs/README.md) (all documents) · [docs/HISTORY.md](docs/HISTORY.md) (dated change log)

## Models on the router

Speeds are from the latest short check through the router: one real tool call from the web client, a 5.6-7K-token prompt, load time excluded. Generation is tokens per second while writing; prompt reading is tokens per second while reading the prompt.

| API id | Model and weights | Engine | Context | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---|---|---:|---:|---:|---:|
| `qwen27b-hyperqwen` | Qwen3.8 27B, AutoRound INT4 | HyperQwen (vLLM 0.34.0, `055c7de`) | 86,016 | 2,197 | 2.7 | 63.5 |
| `qwen27b-sglang` | same weights | SGLang | 57,344 | 2,219 | 2.8 | 60.1 |
| `flash-next-strata` | Qwen3.8 Flash Next 125B-A6B, IQ3_XXS (default Flash-Next) | Strata 0.2.29 (control 0.1.78, Qwen engine 0.1.65) + MTP | 131,072 | 1,274 | 4.5 | 69.0 |
| `inkling-strata` | Inkling 2 Mini 26B, Strata SQ-10, both cards | Strata 0.2.29 (control 0.1.78, `strata-inkling` 0.1.73) | 131,072 | 2,138 | 3.3 | 65.5 |
| `qwen4-35b-strata` | Qwen4-35B-A3B, Unsloth UD-IQ4_XS, both cards | Strata 0.2.29 (`strata-q4-lite` 0.1.77 + control 0.1.78) + DFlash2 | 131,072 | 3,567 | 1.7 | 148.9 |
| `glm-maya` | GLM-5.3 Flash 320B-A18B, Maya-S24 | Maya 1.2.14 | 65,536 | 542.6 | 10.22 | 13.9 |
| `deepseek-maya` | DeepSeek V4.1 Flash, Unsloth UD-IQ1_S | Maya 1.2.14 | 32,768 | 189.9 | 31.31 | 8.4 |
| `deepseek-unsloth-strata` | same weights | Strata 0.2.13 (frozen: later Strata dropped DeepSeek) | 32,768 | 87 (cold; 28 with prompt reuse) | 65.6 (6.0) | 11.9 |
| `hy4-flash-strata` | Tencent Hy4-Flash 220B-A12B, SQ-96 | Strata 0.2.29 (control 0.1.78, Hy4 engine 0.1.67) | 131,072 | 213 | 26.5 | 27.9 |
| `hy4-flash-maya` | Tencent Hy4-Flash, Maya-L, both cards | Maya 1.2.14 (Hy4 engine) | 131,072 | 139.5 | 39.77 | 21.6 |

Hy4 on Maya reports the repeat. The first matched run took 193.74 seconds to first token. See the [paired results](docs/evidence/MAYA-1214-20261212.md).

Weights, drives and sizes per entry are in [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md); the registry itself is [config/maintained-profiles.json](config/maintained-profiles.json).

## Test results

**Main quality ranking: rank tier** (shared with the AMD server since December 4; owner: "they should be the same"). 144 frozen public-suite items across knowledge, maths, code, instructions, reasoning and tool calls; a 30-item core for every route, then as many as fit in 15 minutes (smaller models) or 30 (larger); temperature 0, thinking off. All eleven routes enabled then ran it on December 4 (owner's request). At the common 75-item checkpoint: Qwen3.8-27B SGLang, Qwen3.8-27B vLLM and Qwen3.8-Flash-Next 62, DeepSeek-V4.1-Flash Strata 60 and Maya 58, Kolibri 1.1 56 (retired December 5), Hy4-Flash Maya and Strata 54, Qwen4-35B-A3B 53, GLM-5.3-Flash 44, Inkling 2 Mini 27 (mostly unreadable double answers). Paired McNemar/Holm: the top nine are not separated from each other; GLM is below both Qwen3.8-27B routes and DeepSeek on Strata; Inkling is below all. [Results](docs/evidence/RANK-TIER-ALL-ROUTES-20261204.md) · [How it works](benchmarks/shared/rank/README.md)

**Tool-calling ranking: short tool-use test** (the main quality ranking from November 24 to December 4; owner's choice, November 24; every enabled route rerun live November 24-25; `qwen4-35b-strata` added December 4 at the owner's request, [results](docs/evidence/QWEN4-QUALITY-20261204.md)). 49 tool-calling items for every model: 40 single-turn (parallel calls, cases where no tool fits, plain calls) and 9 multi-turn episodes; score = 50 × (single-turn accuracy + episode pass rate). One run is accurate to about ±17 points; read the order as a rough guide. [Rerun results](docs/evidence/SHORT-TEST-RERUN-20261124.md) · [How it works](docs/QUALITY-FAST-TEST-PLAN.md) · [table the website reads](docs/WEBSITE-SUMMARY.md)

| Rank | Model | Best route | Score (95% interval) | Single turn | Episodes | Other engines |
|---:|---|---|---:|---:|---:|---|
| 1 | DeepSeek-V4.1-Flash-1017 UD-IQ1_S | `deepseek-maya` | 70.3 (53.1–87.4) | 34/40 | 5/9 | Strata 67.8 (50.4–85.2) |
| 2 | Qwen3.8-27B AutoRound INT4 | `qwen27b-sglang` | 67.2 (50.3–84.1) | 36/40 | 4/9 | HyperQwen-vLLM 66.0 (49.0–83.0) |
| 3 | Tencent Hy4-Flash 220B-A12B SQ-96 | `hy4-flash-strata` | 58.5 (40.8–76.1) | 29/40 | 4/9 | Maya (Maya-L weights) 48.1 (36.4–59.7) |
| 4 | Qwen4-35B-A3B UD-IQ4_XS | `qwen4-35b-strata` | 56.2 (38.6–73.8) | 29/40 | 4/9 | none |
| 5 | GLM-5.3-Flash Maya-S24 | `glm-maya` | 49.3 (37.8–60.8) | 35/40 | 1/9 | none |
| 6 | Inkling 2 Mini 26B SQ-10 | `inkling-strata` | 47.5 (44.1–50.9) | 38/40 | 0/9 | retired llama.cpp UD-Q4_K_M 40.0 (2026-11-22, cut, 1 of 9 episodes reached) |
| 7 | Qwen3.8-Flash-Next IQ3_XXS | `flash-next-strata` | 40.6 (28.1–53.0) | 28/40 | 1/9 | retired UD-IQ4_XS-v31 47.4 (stored answers of 2026-11-10) |

**Mix quality test, not the ranking** (November 26; all ten routes live). 36 items for every model across knowledge, maths, code, following instructions, reasoning and tool calls, in 15 minutes for smaller models and 30 for larger. Every route finished inside its limit and scored 85.6-97.2 (Flash-Next 97.2, Hy4 on Strata 94.8, DeepSeek on Strata and Hy4 on Maya 94.4, DeepSeek on Maya 91.7, Inkling 89.7, Qwen 27B on SGLang 88.3, Kolibri 86.1 (retired December 5), GLM 86.0, Qwen 27B on HyperQwen 85.6), but no pair is separated: 24 of the 36 items were right on every route, so the form is too easy to rank these models. [Results](docs/evidence/MIX-TEST-LIVE-20261126.md) · [How it works](docs/QUALITY-MIX-TEST-PLAN.md)

**390-item quality test, archived (not the ranking)** (November 10-18; MMLU-Pro, AIME 2025, LiveCodeBench, BFCL single- and multi-turn; thinking off as served). Macro score: DeepSeek on Strata 73.0%, DeepSeek on Maya 72.4%, Qwen 27B on SGLang 68.1% and on HyperQwen 68.0%, Flash-Next UD-IQ4_XS 65.5% (entry retired November 24), Flash-Next IQ3_XXS 62.0%, GLM 57.2%. Entries added later have the short test only; the Inkling 2 Mini trial outside the router scored 60.0% with thinking on. [Full results](docs/evidence/QUALITY-BENCHMARK-20261111.md)

**Validation check on every engine update** (one entry at a time; since December 4):
- a short check through the web client before and after the swap: a real tool call and follow-up, with prompt-reading, first-token and generation speed, plus an owned unload.

**Quality tests (run on request only):** rank tier (main ranking), short tool-use test (tool-calling ranking), mix test, and the six gBench Golden Set chat-template and tool-call cases (`scripts/gbench_template_check.py`; all entries passed 6/6 at baseline, [details](docs/evidence/GBENCH-TEMPLATE-CHECK-20261123.md)).

A new version is kept unless it really breaks something: a failed load, check or unload, invalid output, less than half the speed or more than three times the wait for the first token. Smaller slowdowns are recorded as warnings. [Runbook](docs/ENGINE-UPDATE-RUNBOOK.md) · [update log](docs/DAILY-ENGINE-UPDATES.md)

## How it works

- **Router** (`network/`, port 10100 on loopback and Tailscale): authenticated OpenAI-compatible API (Chat Completions with streaming and tool calls). The model id selects model, weights and engine together. One request runs at a time, up to eight wait in order; a request for an unloaded model loads it first. Idle models unload after 10 minutes. [network/README.md](network/README.md)
- **Engines:** HyperQwen (a patched vLLM) and SGLang for the dense Qwen 27B; Strata for Flash-Next, Inkling, Qwen4-35B-A3B (pinned signed Strata 0.2.29 `strata-q4-lite` 0.1.77 + DFlash2), Hy4 and the frozen DeepSeek build; Maya for GLM, DeepSeek and Hy4. No entry runs on llama.cpp since Kolibri 1.1 was retired on December 5. Each engine version, binary hash and local patch is pinned in `config/`.
- **Memory layout:** Qwen 27B and Inkling 2 Mini fit entirely in VRAM across both cards. Qwen4-35B-A3B keeps 8,308 experts in VRAM across both cards with the rest memory-mapped from NVMe. The large MoE models keep attention and part of the experts on the GPUs and the rest in RAM or streamed from NVMe/SATA (`hy4-flash-strata` runs on the 12 GB card with all experts in RAM). Flash-Next uses a hand-tuned layer split between the 12 GB and 10 GB cards; other two-card entries use the engine's automatic split. No entry needs a GPU-to-GPU link.
- **Guards:** every worker runs in a systemd scope with a RAM budget (87.77 GiB soft, 89.77 GiB hard, 2 GiB host reserve; `hy4-flash-maya` has its soft cap at the hard limit). It is stopped on sustained swap writes, full memory pressure above the entry's limit (10-15%), too little free VRAM (per-entry floor, 256 MiB for most) or GPU temperature. [Swap and pressure policy](docs/INFERENCE-SWAP-POLICY.md)
- **GPU unlock health:** a boot and package-update service checks that the GPU unlock is still in place after kernel or driver changes. Inference work starts only when it reads VERIFIED. [GPU-UNLOCK-HEALTH.md](docs/GPU-UNLOCK-HEALTH.md)
- **Web client:** DeepSeek Harness (`dsh/`) lists the router's models. Selections of retired entries move to their replacement.
- **Storage:** weights live on the NVMe (streamed MoE models) or the SATA SSD. `scripts/weights_tracker.py` reports what every file is used by. When a new model needs room, weights of retired entries go first. [STORAGE-POLICY.md](docs/STORAGE-POLICY.md)
- **Images and video:** ComfyUI entries for Qwen Image 2.1 Turbo, FLUX.3 Klein and MiniMax H3 Image, plus Wan 2.2 5B and LTX 2.3 video, and the **Tela MiniMax H3** (`tela serve`, RTX 3080 Ti with approved host-RAM streaming exception) desktop entry for H3 Image and FL2VA video with audio. Generated samples are in [assets/samples/comfy](assets/samples/comfy/README.md).

## Using the API

Base URL `http://127.0.0.1:10100/v1` (or the server's Tailscale address), with `Authorization: Bearer <local key>`. `/v1/models` lists the enabled entries. The first request to an unloaded model waits for it to load (seconds for most, minutes for the largest), so use long client timeouts.

```python
import os
from openai import OpenAI

client = OpenAI(base_url="http://100.x.y.z:10100/v1", api_key=os.environ["LOCAL_LLM_API_KEY"], timeout=7200)
reply = client.chat.completions.create(model="flash-next-strata", messages=[{"role": "user", "content": "Hello"}])
print(reply.choices[0].message.content)
```

`POST /router/select {"model": "<id>"}` preloads a model; `POST /router/unload {}` unloads an idle one; `/health` shows in-flight and queued requests.

## Layout

| Path | Contents |
|---|---|
| `config/` | Model registry (`maintained-profiles.json`), engine and weight pins, engine-update and inference policy, gBench check settings |
| `scripts/` | Launchers, guards, runtime checks, engine-update tools, benchmarks, quality checks, public export |
| `network/` | Router, private model hub, worker manager, installer |
| `dsh/` | Web client registration and launcher |
| `tests/` | CPU unit tests: `python3 -m unittest discover -s tests -q` |
| `docs/` | Current state, policies, runbooks; one dated evidence file per piece of work in `docs/evidence/` |
| `patches/`, `tools/`, `tooling/`, `assets/` | Engine patches, small native tools, vendored tooling, icons and generation samples |

`data/`, `models/`, `runtimes/` and `logs/` hold weights, engines, keys and raw results; they stay on the server and are never committed or exported.

## Repositories

| Build | Private operational repository | Public reference |
|---|---|---|
| Linux NVIDIA | [linux-llm-nvidia](https://github.com/Biegle-W/linux-llm-nvidia) | [linux-llm-nvidia-public](https://github.com/Biegle-W/linux-llm-nvidia-public) |
| Linux AMD | [linux-llm-amd](https://github.com/Biegle-W/linux-llm-amd) | [linux-llm-amd-public](https://github.com/Biegle-W/linux-llm-amd-public) |
| Windows NVIDIA | [windows-llm-nvidia](https://github.com/Biegle-W/windows-llm-nvidia) | [windows-llm-nvidia-public](https://github.com/Biegle-W/windows-llm-nvidia-public) |
| Retired settings | [retired-llm-setting](https://github.com/Biegle-W/retired-llm-setting) | Private only |

Public references are curated exports with their own history; private history is never merged into them. See [docs/REPOSITORY-MAP.md](docs/REPOSITORY-MAP.md).
