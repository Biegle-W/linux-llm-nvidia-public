# Linux LLM NVIDIA — public reference

A home LLM server on native Linux with two consumer GPUs: an **RTX 3080 Ti (12 GB)** and an **RTX 3080 (10 GB)**, no peer-to-peer link between them, 92 GiB of RAM, an NVMe system drive and a SATA SSD for model weights. One authenticated, OpenAI-compatible router serves **nine text routes**, loading one at a time on demand. Large mixture-of-experts models run by keeping the busy parts on the GPUs and the rest in RAM or streamed from SSD. RAM, VRAM, swap, memory-pressure and temperature guards stop a worker when it starts to starve the machine. Engine updates are researched, installed and checked by hand before they are kept. ComfyUI and Tela MiniMax H3 add image and video generation.

This repository is the curated public export of the private operational repository. Everything here is kept current with the live server: models, engines, test results and the procedures used to produce them.

**Start here:** [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md) (what is live now) · [docs/WEBSITE-SUMMARY.md](docs/WEBSITE-SUMMARY.md) (tables read by the website) · [docs/README.md](docs/README.md) (all documents) · [docs/HISTORY.md](docs/HISTORY.md) (dated change log)

## Models on the router

DeepSeek Harness 0.3.0-rc.2 runs on its own Node.js 24.24.0. The system Node installation is unchanged.

Speeds are from the latest short check through the router: one real tool call from the web client, a 5.6-7K-token prompt, load time excluded. Generation is tokens per second while writing; prompt reading is tokens per second while reading the prompt.

| API id | Model and weights | Engine | Context | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---|---|---:|---:|---:|---:|
| `qwen27b-hyperqwen` | Qwen3.8 27B, AutoRound INT4 | HyperQwen (vLLM 0.34.0, `5db33c8`) | 86,016 | 2,201.0 | 2.66 | 63.7 |
| `qwen27b-sglang` | same weights | SGLang | 57,344 | 2,219 | 2.8 | 60.1 |
| `flash-next-strata` | Qwen3.8 Flash Next 125B-A6B, IQ3_XXS (default Flash-Next) | Strata 0.2.31 (control 0.1.80, Qwen engine 0.1.73) + MTP | 131,072 | 1,153.3 | 5.02 | 58.2 |
| `inkling-strata` | Inkling 2 Mini 26B, Strata SQ-10, both cards | Strata 0.2.31 (control 0.1.80, `strata-inkling` 0.1.73) | 131,072 | 2,136.7 | 3.32 | 65.5 |
| `qwen4-35b-strata` | Qwen4-35B-A3B, Unsloth UD-IQ4_XS, both cards | Strata 0.2.31 (`strata-q4-lite` 0.1.79 + control 0.1.80) + DFlash2 | 131,072 | 3,848.6 | 1.67 | 118.8 |
| `glm-maya` | GLM-5.3 Flash 320B-A18B, Maya-S24 | Maya 1.2.16 | 65,536 | 504.7 | 10.98 | 13.7 |
| `hy4-flash-strata` | Tencent Hy4-Flash 220B-A12B, SQ-96 | Strata 0.2.31 (control 0.1.80, Hy4 engine 0.1.67) | 131,072 | 212.8 | 26.53 | 22.4 |
| `deepseek-v4.1-flash-maya` | DeepSeek V4.1 Flash 1214, IQ1_M | Maya 1.2.16 | 32,768 | 317.5 | 20.98 | 10.3 |
| `deepseek-v4.1-flash-strata` | Same checkpoint | Strata 0.2.13 | 32,768 | 393.9 | 16.24 | 13.8 |

DeepSeek figures are single successful DSH checks with zero prompt-cache hits. DeepSeek Flash 1214 uses a read-only DS4 expert profile and a 32 GB expert store on Maya or 64 GB on Strata. The quality ranking predates this tuning.

Weights, drives and sizes per entry are in [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md); the registry itself is [config/maintained-profiles.json](config/maintained-profiles.json).

## Test results

The NVIDIA Hy4 Maya-L and both DeepSeek 1017 routes retired on December 14. The two DeepSeek API names now serve release 1214. Scores for 1017 are historical.

The rank coordinator requires idle GPUs and an idle router before each run. It checks the active route before requesting unload and stops if it cannot verify release or grading. Use a fresh output directory for each run.

**Main quality ranking.** Flash-Next scored 38/45. Both Qwen3.8-27B routes scored 37/45. The differences among these three were inconclusive after adjusting for multiple comparisons. DeepSeek Flash 1214 on Maya ranked fourth at 33/45, with 24/30 on the core. Strata scored 25/30 on the core and reached item 35 in 30 minutes, short of the 45 required for a rank. The shared rank tier counts strict correct answers on the first 45 frozen items, including the 30-item core. Ties share rank. Temperature 0, thinking off, 15 or 30 minutes after warm-up. Coverage varies across the 144 items. The other routes retain their December 4 and December 12–13 measurements. The tool-use scores for DeepSeek are from the retired 1017 checkpoint. [Full results](docs/WEBSITE-SUMMARY.md)

**Tool-calling ranking.** Single-turn accuracy on 40 items and the pass rate on nine shared multi-turn episodes each contribute half the score. Six additional episodes for larger models are excluded from the ranking. The 95% intervals use the normal approximation over both groups. The small episode count makes the order sensitive to a few answers.

| Rank | Model | Best route | Score (95% interval) | Single turn | Episodes | Other engines |
|---:|---|---|---:|---:|---:|---|
| 1 | DeepSeek-V4.1-Flash-1017 UD-IQ1_S | `deepseek-unsloth-strata` | 67.8 (50.4–85.2) | 32/40 | 5/9 | Maya UD-IQ1_S 57.9 (41.4–74.4) |
| 2 | Qwen3.8-27B AutoRound INT4 | `qwen27b-sglang` | 67.2 (50.3–84.1) | 36/40 | 4/9 | HyperQwen-vLLM AutoRound INT4 53.6 (38.9–68.3) |
| 3 | Inkling 2 Mini 26B SQ-10 | `inkling-strata` | 66.0 (49.0–83.0) | 35/40 | 4/9 | none |
| 4 | Tencent Hy4-Flash 220B-A12B SQ-96 | `hy4-flash-strata` | 54.2 (37.4–71.0) | 30/40 | 3/9 | Maya (Maya-L IQ4_XS) 52.4 (37.6–67.2) |
| 5 | GLM-5.3-Flash Maya-S24 | `glm-maya` | 49.3 (37.8–60.8) | 35/40 | 1/9 | none |
| 6 | Qwen3.8-Flash-Next IQ3_XXS | `flash-next-strata` | 48.6 (33.5–63.8) | 30/40 | 2/9 | none |
| 7 | Qwen4-35B-A3B UD-IQ4_XS | `qwen4-35b-strata` | 46.1 (30.8–61.4) | 28/40 | 2/9 | none |

**Mix quality test, not the ranking** (November 26; all ten routes live). 36 items for every model across knowledge, maths, code, following instructions, reasoning and tool calls, in 15 minutes for smaller models and 30 for larger. Every route finished inside its limit and scored 85.6-97.2 (Flash-Next 97.2, Hy4 on Strata 94.8, DeepSeek on Strata and Hy4 on Maya 94.4, DeepSeek on Maya 91.7, Inkling 89.7, Qwen 27B on SGLang 88.3, Kolibri 86.1 (retired December 5), GLM 86.0, Qwen 27B on HyperQwen 85.6), but no pair is separated: 24 of the 36 items were right on every route, so the form is too easy to rank these models. [Results](docs/evidence/MIX-TEST-LIVE-20261126.md) · [How it works](docs/QUALITY-MIX-TEST-PLAN.md)

**390-item quality test, archived (not the ranking)** (November 10-18; MMLU-Pro, AIME 2025, LiveCodeBench, BFCL single- and multi-turn; thinking off as served). Macro score: DeepSeek on Strata 73.0%, DeepSeek on Maya 72.4%, Qwen 27B on SGLang 68.1% and on HyperQwen 68.0%, Flash-Next UD-IQ4_XS 65.5% (entry retired November 24), Flash-Next IQ3_XXS 62.0%, GLM 57.2%. Entries added later have the short test only; the Inkling 2 Mini trial outside the router scored 60.0% with thinking on. [Full results](docs/evidence/QUALITY-BENCHMARK-20261111.md)

**Validation check on every engine update** (one entry at a time; since December 4):
- a short check through the web client before and after the swap: a real tool call and follow-up, with prompt-reading, first-token and generation speed, plus an owned unload.

**Quality tests (run on request only):** rank tier (main ranking), short tool-use test (tool-calling ranking), mix test, and the six gBench Golden Set chat-template and tool-call cases (`scripts/gbench_template_check.py`; all entries passed 6/6 at baseline, [details](docs/evidence/GBENCH-TEMPLATE-CHECK-20261123.md)).

A new version is kept unless it really breaks something: a failed load, check or unload, invalid output, less than half the speed or more than three times the wait for the first token. Smaller slowdowns are recorded as warnings. [Runbook](docs/ENGINE-UPDATE-RUNBOOK.md) · [update log](docs/DAILY-ENGINE-UPDATES.md)

## How it works

- **Router** (`network/`, port 10100 on loopback and Tailscale): authenticated OpenAI-compatible API (Chat Completions with streaming and tool calls). The model id selects model, weights and engine together. One request runs at a time, up to eight wait in order; a request for an unloaded model loads it first. When a client disconnects, the hub closes the pending worker connection and releases the queue slot. Idle models unload after 10 minutes. [network/README.md](network/README.md)
- **Engines:** HyperQwen (a patched vLLM) and SGLang for the dense Qwen 27B; Strata for Flash-Next, Inkling, Qwen4-35B-A3B (signed Strata 0.2.31 `strata-q4-lite` 0.1.79 + DFlash2), and Hy4. Maya serves GLM and DeepSeek 1214. DeepSeek also runs on a separate Strata 0.2.13 control. No entry runs on llama.cpp since Kolibri 1.1 was retired on December 5. Each engine version, binary hash and local patch is pinned in `config/`.
- **Memory layout:** Qwen 27B and Inkling 2 Mini fit entirely in VRAM across both cards. In the December 14 check, Qwen4-35B-A3B held 8,261 experts across both GPUs and the rest in host RAM. Both Qwen4 and Inkling load from SATA. The large MoE models keep attention and part of the experts on the GPUs and the rest in RAM or streamed from NVMe/SATA (`hy4-flash-strata` runs on the 12 GB card with all experts in RAM). Flash-Next uses a hand-tuned layer split between the 12 GB and 10 GB cards; other two-card entries use the engine's automatic split. No entry needs a GPU-to-GPU link.
- **Guards:** every worker runs in a systemd scope with a RAM budget (87.77 GiB soft, 89.77 GiB hard, 2 GiB host reserve). It is stopped on sustained swap writes, full memory pressure above the entry's limit (10-15%), too little free VRAM (per-entry floor, 256 MiB for most) or GPU temperature. [Swap and pressure policy](docs/INFERENCE-SWAP-POLICY.md)
- **GPU unlock health:** a boot and package-update service checks that the GPU unlock is still in place after kernel or driver changes. Inference work starts only when it reads VERIFIED. [GPU-UNLOCK-HEALTH.md](docs/GPU-UNLOCK-HEALTH.md)
- **Web client:** DeepSeek Harness (`dsh/`) lists the router's models. Selections of retired entries move to their replacement.
- **Storage:** Streamed weights default to NVMe. GPU/RAM-resident models load from SATA. Check each destination before downloading. `scripts/weights_tracker.py` reports what every file is used by. When a new model needs room, weights of retired entries go first. [STORAGE-POLICY.md](docs/STORAGE-POLICY.md)
- **Images and video:** ComfyUI entries for Qwen Image 2.1 Turbo, FLUX.3 Klein and MiniMax H3 Image, plus Wan 2.2 5B and LTX 2.3 video, and the **Tela MiniMax H3** (`tela serve`, RTX 3080 Ti with approved host-RAM streaming exception) desktop entry for H3 Image and FL2VA video with audio. Tela 0.5.20 starts one mode at a time. Open **Tela MiniMax H3** to select image or video, or use its right-click actions. Press Ctrl+C and wait for shutdown before switching. Generated samples are in [assets/samples/comfy](assets/samples/comfy/README.md).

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
