# Current state — December 12, 2026

Seven underlying models and nine shared API names match AMD. The tenth NVIDIA route is a second Hy4 engine. Run `python3 benchmarks/shared/check_shared.py --server nvidia --peer` during maintenance to check both live catalogs and both shared trees. Replace facts here when they change; dated detail goes in evidence docs and [HISTORY.md](HISTORY.md).

## Ten enabled text routes (`/v1/models`)

| API id | Model / quant | Engine | Context | Weights (location, size) |
|---|---|---|---:|---|
| `qwen27b-hyperqwen` | Qwen3.8-27B AutoRound INT4 (fast heads, INT8 embedding) | HyperQwen-vLLM (vLLM 0.34.0) | 86,016 | `models/engine-tests/qwen38-27b-hyperqwen-fast`, SATA, 16 GB (shared with SGLang) |
| `qwen27b-sglang` | same checkpoint | SGLang | 57,344 | same as above |
| `flash-next-strata` | Qwen3.8-Flash-Next GSQ-RCO IQ3_XXS | Strata 0.2.30 (control 0.1.79, Qwen engine 0.1.65 in `runtimes/strata-qwen/`, pinned) + MTP; layers 0-28 on the 3080, 29-47 + head on the 3080 Ti, stage-trimmed | 131,072 | `models/strata/models/IQ3_XXS`, NVMe, 76 GB |
| `glm-maya` | GLM-5.3-Flash Maya-S24 | Maya 1.2.14 | 65,536 | `models/maya/Maya-S24`, NVMe, 98 GB |
| `deepseek-maya` | DeepSeek-V4.1-Flash-1017 UD-IQ1_S (Unsloth Dynamic3.1) | Maya 1.2.14 | 32,768 | `models/unsloth/deepseek-v41-1017-dynamic31-8a6ec9cf/UD-IQ1_S`, all five shards on one NVMe device, 233 GB total (shared) |
| `deepseek-unsloth-strata` | same checkpoint | Strata 0.2.13 (engine 0.1.59, DSV4.1 build); frozen, later Strata versions do not run DeepSeek | 32,768 | same as above |
| `inkling-strata` | Inkling 2 Mini 26B SQ-10 | Strata 0.2.30 (control 0.1.79, `strata-inkling` 0.1.73), both cards with automatic layer split | 131,072 | `models/strata/models/inkling-2-mini`, SATA, 10.5 GB |
| `qwen4-35b-strata` | Qwen4-35B-A3B UD-IQ4_XS (Unsloth) | Strata 0.2.29 (signed `strata-q4-lite` 0.1.77 CUDA 13 + control 0.1.78; pinned) + DFlash2 drafter (Q8 pack, block-input tap, spec 6); both cards with automatic layer split, int8 K/V, 8,308 experts in VRAM; thinking off by default | 131,072 | `models/strata/models/qwen4-35b-a3b`, SATA, 57.33 GB (32.04 GB source GGUF) |
| `hy4-flash-strata` | Tencent Hy4-Flash 220B-A12B SQ-96 | Strata 0.2.30 (control 0.1.79), separate Hy4 engine 0.1.67 | 131,072 | `models/strata/models/hy4-flash`, NVMe, 158.10 GB |
| `hy4-flash-maya` | Tencent Hy4-Flash 220B-A12B Maya-L | Maya 1.2.14, separate Hy4 engine on both cards | 131,072 | `models/maya-hy4/hy4-flash-maya-l`, SATA SSD, 152.87 GB served (162.5 GB installed) |

Every entry runs under 87.77 GiB soft / 89.77 GiB hard worker RAM with 2 GiB host reserve, except `hy4-flash-maya`, whose soft cap equals its 89.77 GiB hard limit (owner-approved). ComfyUI image (Qwen Turbo, FLUX3 Klein, MiniMax H3 Image) and video (Wan 2.2 5B, LTX 2.3 Mesh) entries run from desktop launchers; see [COMFY-VIDEO-HD-ENTRIES-20261105.md](evidence/COMFY-VIDEO-HD-ENTRIES-20261105.md).

**Tela MiniMax H3** (desktop launcher "Tela MiniMax H3", added December 7): Tela v0.5.1 `tela serve` on `127.0.0.1:8765`, RTX 3080 Ti only (`--vram-budget 10gb`). It serves H3 Image text-to-image (INT4 W4A8, 6-step) and FL2VA text-to-video with audio (INT4 plus the lightx2v 8-step turbo LoRA). Weights are in `models/tela-h3` (SATA, 44.8 GB); pins and request templates are in `config/tela-runtime.json`. It runs under the same guards, GPU-LOCK and 600 s idle stop as the ComfyUI entries. **RAM exception (owner-approved December 7, this entry only):** Tela streams part of its DiT and its 13.95 GB text encoder from host RAM; every other model keeps the all-on-GPU checks. Short validation: 1024² image and 512x288x39 clip with audio pass, both cards back at 1 MiB. [TELA-H3-ENTRY-20261207.md](evidence/TELA-H3-ENTRY-20261207.md)

Last long-prompt speeds for `flash-next-strata` (Nov 7 on Strata 0.2.11, no cache reuse; later engines have short-check figures only): ~5.7K-token tool prompt 1,243 prefill / 146 decode tok/s; ~24K prompt 2,375 / 108; writing ~124 tok/s. Strata 0.2.12 qualification (Nov 8, single short ~5.6K-token DSH tool call, old to new): `flash-next-strata` 934 to 1,046 prefill, 68 to 86 decode tok/s, TTFT 6.5 to 5.5 s; `deepseek-unsloth-strata` 83 to 86 prefill, 11.8 to 11.7 decode tok/s, TTFT 68 to 66 s (DeepSeek speed not strictly comparable: prompt cache reuse). Both answered a router smoke check correctly afterwards. Other entries: [ALL-MODELS-RERUN-20261105.md](evidence/ALL-MODELS-RERUN-20261105.md).

## Main quality ranking: rank tier

**Main quality ranking.** Both servers use strict correct answers on the first 45 items of the frozen 144-item rank tier. The first 30 are the core. Temperature 0, thinking off, 15 minutes for smaller models and 30 for larger ones. On December 4, Qwen3.8-27B vLLM scored 39/45, Flash-Next 38/45 and Qwen3.8-27B SGLang 37/45. These are raw counts. [Full ranking](WEBSITE-SUMMARY.md) · [Original results and 75-item analysis](evidence/RANK-TIER-ALL-ROUTES-20261204.md)

## Tool-calling ranking: short tool-use test

Tool-calling ranking (shared item list with AMD since November 26; main ranking from November 24 to December 4 before rank tier became the main ranking): scored on the same 49 items for every model (40 single-turn, 9 multi-turn episodes). Every enabled route was rerun live through the router on November 24-25 at the owner's request; `qwen4-35b-strata` ran on December 4 at the owner's request ([results](evidence/QWEN4-QUALITY-20261204.md)). One run is within about ±17 points. [Rerun results](evidence/SHORT-TEST-RERUN-20261124.md) · [QUALITY-FAST-TEST-PLAN.md](QUALITY-FAST-TEST-PLAN.md) · [WEBSITE-SUMMARY.md](WEBSITE-SUMMARY.md)

| Rank | Model | Best route | Score (95% interval) | Other engines |
|---:|---|---|---:|---|
| 1 | DeepSeek-V4.1-Flash-1017 UD-IQ1_S | `deepseek-maya` | 70.3 (53.1–87.4) | Strata 67.8 (50.4–85.2) |
| 2 | Qwen3.8-27B AutoRound INT4 | `qwen27b-sglang` | 67.2 (50.3–84.1) | HyperQwen-vLLM 66.0 (49.0–83.0) |
| 3 | Tencent Hy4-Flash 220B-A12B SQ-96 | `hy4-flash-strata` | 58.5 (40.8–76.1) | Maya (Maya-L weights) 48.1 (36.4–59.7) |
| 4 | Qwen4-35B-A3B UD-IQ4_XS | `qwen4-35b-strata` | 56.2 (38.6–73.8) | none |
| 5 | GLM-5.3-Flash Maya-S24 | `glm-maya` | 49.3 (37.8–60.8) | none |
| 6 | Inkling 2 Mini 26B SQ-10 | `inkling-strata` | 47.5 (44.1–50.9) | retired llama.cpp UD-Q4_K_M 40.0 (2026-11-22, cut, 1 of 9 episodes reached) |
| 7 | Qwen3.8-Flash-Next IQ3_XXS | `flash-next-strata` | 40.6 (28.1–53.0) | retired UD-IQ4_XS-v31 47.4 (stored answers of 2026-11-10) |

## Archived: 390-item test (November 10–18, not the ranking)

390 public-benchmark items per entry, thinking off as served, one generation per item. The eight text entries available by November 18 were measured; `flash-next-iq4xs-strata` was added on November 18 from its trial run outside the router. No entry is separated from the one next to it; the two Qwen 27B engines score the same, and so do the two DeepSeek engines. Full result list with speeds and guards: [QUALITY-BENCHMARK-20261111.md](evidence/QUALITY-BENCHMARK-20261111.md).

| Rank | API id | Macro (95% interval) | MMLU-Pro | AIME 2025 | LiveCodeBench | BFCL single | BFCL multi |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | `deepseek-unsloth-strata` | 73.0% (67.3–78.4) | 86.7% | 76.7% | 55.0% | 90.0% | 56.7% |
| 2 | `deepseek-maya` | 72.4% (66.8–77.9) | 88.6% | 80.0% | 51.7% | 88.3% | 53.3% |
| 3 | `qwen27b-sglang` | 68.1% (62.3–73.9) | 85.7% | 66.7% | 50.0% | 91.7% | 46.7% |
| 4 | `qwen27b-hyperqwen` | 68.0% (62.3–73.7) | 81.9% | 60.0% | 40.0% | 91.7% | 66.7% |
| 5 | `flash-next-iq4xs-strata` (retired Nov 24) | 65.5% (60.2–70.8) | 87.6% | 80.0% | 58.3% | 78.3% | 23.3% |
| 6 | `flash-next-strata` | 62.0% (56.5–67.5) | 85.2% | 73.3% | 58.3% | 73.3% | 20.0% |
| 7 | `glm-maya` | 57.2% (52.1–62.3) | 86.2% | 6.7% | 55.0% | 91.7% | 46.7% |
| 8 | `bolt-llamacpp` (retired) | 53.9% (48.7–59.4) | 76.2% | 50.0% | 33.3% | 90.0% | 20.0% |

## Recent changes (newest first)

See [the change log](HISTORY.md) for releases, investigations and validation results. The [November 15 to December 12 notes](HISTORY.md#route-and-engine-notes-november-15-to-december-12-2026) preserve the earlier summaries.

## Open items

- **Hy4 Maya 1.2.14** can have slow first prompts after switching models. Check file-cache residency and major faults alongside prompt-cache counts when reviewing performance. Keep the required repeat on severe slowdowns.

- **Tela MiniMax H3** stays pinned on `v0.5.1`. Separate v0.5.20 image and video processes passed the two short checks. The current desktop uses one process, and v0.5.20 denies per-request LoRA and quantization changes. Previously, `v0.5.18` (`cu134`) passed `tela doctor` and the 1024² image check (`4.82 s`) on Dec 9 but failed `/v1/videos` with HTTP 400 because upstream changed `lora` and `quant` to `HttpPolicy::deny`, preventing one `tela serve` process from serving both the LoRA-free image model and the 8-step turbo video model. Still has only short checks (no image editing, Ref2VA, I2V, or 600 s idle-stop test). [ENGINE-UPDATES-20261209-DIFFUSION.md](evidence/ENGINE-UPDATES-20261209-DIFFUSION.md) · [TELA-H3-ENTRY-20261207.md](evidence/TELA-H3-ENTRY-20261207.md)
- **`hy4-flash-maya`** completed the 49-item short tool-use rerun on Nov 24-25 (48.1 against `hy4-flash-strata` 58.5) and the Dec 4 rank tier (54/75, tied with `hy4-flash-strata`), though it still runs with its soft cap equal to the 89.77 GiB hard limit and spends 5-7 minutes measuring its prompt route on cold starts until `hy4-prompt-route.txt` settles.
- **MiniMax H3 Image** has only the short square-image checks: no image editing, one non-square size, and the saved workflow has not been opened in the browser UI. 4096² leaves about 0.5 GiB on the 3080 Ti. [MINIMAX-H3-IMAGE-20261115.md](evidence/MINIMAX-H3-IMAGE-20261115.md)
- **`deepseek-unsloth-strata` is frozen on Strata 0.2.13.** Upstream dropped DeepSeek in 0.2.14, so this profile gets no more engine fixes; `deepseek-maya` runs the same checkpoint on an engine that is still updated. Keeping or retiring the Strata profile is the owner's call. [ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md](evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md)
- **ComfyUI 0.48.0 and Raylight 1.12.0** (promoted Dec 9) have only the short 1024² image and 512x288 video checks; the earlier image models' 2048² and the 720p and 1080p video sizes were not re-run on 0.45.0–0.48.0 (MiniMax H3 Image was measured on 0.45.0 at 2048² and 4096²). Raylight 1.12.0 disabled USP for Wan 2.2 5B TI2V, so the isolated Raylight trial stage now runs CFG=2 + FSDP (`28.50 s` repeat, 12.4% faster than `1.11.0`'s `32.53 s`). [ENGINE-UPDATES-20261209-DIFFUSION.md](evidence/ENGINE-UPDATES-20261209-DIFFUSION.md)
- **Current engines (Strata 0.2.30, Qwen4 pinned on 0.2.29, Maya 1.2.14, HyperQwen vLLM 0.34.0 `055c7de`)** have short-check validation figures only; no long-context or sustained run has been repeated since November 7.
- **Quality benchmark gaps:** none of the ranked entries was run with thinking on (only the Inkling 2 Mini trial, which cannot turn it off); samples are screening-size.
- **Router parity** requires the AMD agent to adopt the NVIDIA disconnect and web-search fixes. The NVIDIA hub now interrupts pending worker reads on disconnect. API names and benchmark inputs remain unchanged.
- **DeepSeek GPU placement** remains automatic. The December 12 short DSH checks favored Maya’s automatic 22/18 split. Strata’s 21/19 automatic split finished within 1.1% of the manual alternatives with saved prompt reuse disabled. The two engines order the GPUs differently.


## Idle state

Router idle, no worker loaded, both GPUs at 1 MiB, no `data/GPU-LOCK`, GPU unlock VERIFIED.
