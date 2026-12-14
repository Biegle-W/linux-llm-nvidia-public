# Current state — December 14, 2026

Seven underlying models and nine shared API names match AMD. The tenth NVIDIA route is a second Hy4 engine. Two AMD-only Qwen4 Radiance routes are absent from the NVIDIA registry, so the strict peer file comparison reports a registry difference. Run `python3 benchmarks/shared/check_shared.py --server nvidia --peer` during maintenance to check both live catalogs and both shared trees. Replace facts here when they change; dated detail goes in evidence docs and [HISTORY.md](HISTORY.md).

DeepSeek Harness 0.3.0-rc.2 runs on its own Node.js 24.24.0. The system Node installation is unchanged.

## Ten enabled text routes (`/v1/models`)

| API id | Model / quant | Engine | Context | Weights (location, size) |
|---|---|---|---:|---|
| `qwen27b-hyperqwen` | Qwen3.8-27B AutoRound INT4 (fast heads, INT8 embedding) | HyperQwen-vLLM (vLLM 0.34.0, `5db33c8`) | 86,016 | `models/engine-tests/qwen38-27b-hyperqwen-fast`, SATA, 16 GB (shared with SGLang) |
| `qwen27b-sglang` | same checkpoint | SGLang | 57,344 | same as above |
| `flash-next-strata` | Qwen3.8-Flash-Next GSQ-RCO IQ3_XXS | Strata 0.2.31 (control 0.1.80, Qwen engine 0.1.73 in `runtimes/strata-qwen/current/`, daily signed updates) + MTP; layers 0-28 on the 3080, 29-47 + head on the 3080 Ti, stage-trimmed | 131,072 | `models/strata/models/IQ3_XXS`, NVMe, 76 GB |
| `glm-maya` | GLM-5.3-Flash Maya-S24 | Maya 1.2.16 | 65,536 | `models/maya/Maya-S24`, NVMe, 94.70 GB served |
| `deepseek-maya` | DeepSeek-V4.1-Flash-1017 UD-IQ1_S (Unsloth Dynamic3.1) | Maya 1.2.16 | 32,768 | `models/unsloth/deepseek-v41-1017-dynamic31-8a6ec9cf/UD-IQ1_S`, all five shards on one NVMe device, 233 GB total (shared) |
| `deepseek-unsloth-strata` | same checkpoint | Strata 0.2.13 (engine 0.1.59, DSV4.1 build); frozen, later Strata versions do not run DeepSeek | 32,768 | same as above |
| `inkling-strata` | Inkling 2 Mini 26B SQ-10 | Strata 0.2.31 (control 0.1.80, `strata-inkling` 0.1.73), both cards with automatic layer split | 131,072 | `models/strata/models/inkling-2-mini`, SATA, 10.5 GB |
| `qwen4-35b-strata` | Qwen4-35B-A3B UD-IQ4_XS (Unsloth) | Strata 0.2.31 (signed `strata-q4-lite` 0.1.79 CUDA 13 + control 0.1.80) + DFlash2 drafter (Q8 pack, block-input tap, spec 6); both cards with automatic layer split, int8 K/V, 8,261 experts in VRAM in the December 14 check; thinking off by default | 131,072 | `models/strata/models/qwen4-35b-a3b`, SATA, 57.33 GB (32.04 GB source GGUF) |
| `hy4-flash-strata` | Tencent Hy4-Flash 220B-A12B SQ-96 | Strata 0.2.31 (control 0.1.80), separate Hy4 engine 0.1.67 | 131,072 | `models/strata/models/hy4-flash`, NVMe, 158.10 GB |
| `hy4-flash-maya` | Tencent Hy4-Flash 220B-A12B Maya-L | Maya 1.2.16, separate Hy4 engine on both cards | 131,072 | `models/maya-hy4/hy4-flash-maya-l`, SATA SSD, 152.87 GB served (162.5 GB installed) |

Every entry runs under 87.77 GiB soft / 89.77 GiB hard worker RAM with 2 GiB host reserve, except `hy4-flash-maya`, whose soft cap equals its 89.77 GiB hard limit (owner-approved). ComfyUI image (Qwen Turbo, FLUX3 Klein, MiniMax H3 Image) and video (Wan 2.2 5B, LTX 2.3 Mesh) entries run from desktop launchers; see [COMFY-VIDEO-HD-ENTRIES-20261105.md](evidence/COMFY-VIDEO-HD-ENTRIES-20261105.md).

**Tela MiniMax H3** runs v0.5.20 (cu134) on the RTX 3080 Ti with a 10 GB VRAM budget. Open the desktop shortcut and select **1** for H3 Image or **2** for FL2VA video with stereo audio. The right-click actions start each mode directly. Both use `127.0.0.1:8765`, one at a time. Press Ctrl+C and wait for shutdown before switching. The same options are available through `scripts/tela_run.py --serve --mode image` and `--mode video` in a visible terminal. The image endpoint is `/v1/images/generations` and the video endpoint is `/v1/videos`.

The two modes share 44.8 GB of verified weights on SATA in `models/tela-h3`. Each has its own cache, startup settings and request template in `config/tela-runtime.json`. The shared GPU reservation, resource guards and 600-second idle stop still apply. The December 7 host RAM exception covers only Tela's DiT and text encoder. Version 0.5.1 remains available for rollback.

Last long-prompt speeds for `flash-next-strata` (Nov 7 on Strata 0.2.11, no cache reuse; later engines have short-check figures only): ~5.7K-token tool prompt 1,243 prefill / 146 decode tok/s; ~24K prompt 2,375 / 108; writing ~124 tok/s. Strata 0.2.12 qualification (Nov 8, single short ~5.6K-token DSH tool call, old to new): `flash-next-strata` 934 to 1,046 prefill, 68 to 86 decode tok/s, TTFT 6.5 to 5.5 s; `deepseek-unsloth-strata` 83 to 86 prefill, 11.8 to 11.7 decode tok/s, TTFT 68 to 66 s (DeepSeek speed not strictly comparable: prompt cache reuse). Both answered a router smoke check correctly afterwards. Other entries: [ALL-MODELS-RERUN-20261105.md](evidence/ALL-MODELS-RERUN-20261105.md).

## Main quality ranking: rank tier

**Main quality ranking.** Flash-Next scored 38/45. Both Qwen3.8-27B routes scored 37/45. The differences among these three were inconclusive after adjusting for multiple comparisons. The shared rank tier counts strict correct answers on the first 45 frozen items, including the 30-item core. Ties share rank. Temperature 0, thinking off, 15 or 30 minutes after warm-up. Coverage varies across the 144 items. Eight routes ran on December 12–13. Qwen3.8-27B SGLang and DeepSeek Strata retain their December 4 main scores and November 24 tool scores. [Full results](WEBSITE-SUMMARY.md)

## Tool-calling ranking: short tool-use test

Single-turn accuracy on 40 items and the pass rate on nine shared multi-turn episodes each contribute half the score. Six additional episodes for larger models are excluded from the ranking. The 95% intervals use the normal approximation over both groups. The small episode count makes the order sensitive to a few answers.

| Rank | Model | Best route | Score (95% interval) | Other engines |
|---:|---|---|---:|---|
| 1 | DeepSeek-V4.1-Flash-1017 UD-IQ1_S | `deepseek-unsloth-strata` | 67.8 (50.4–85.2) | Maya UD-IQ1_S 57.9 (41.4–74.4) |
| 2 | Qwen3.8-27B AutoRound INT4 | `qwen27b-sglang` | 67.2 (50.3–84.1) | HyperQwen-vLLM AutoRound INT4 53.6 (38.9–68.3) |
| 3 | Inkling 2 Mini 26B SQ-10 | `inkling-strata` | 66.0 (49.0–83.0) | none |
| 4 | Tencent Hy4-Flash 220B-A12B SQ-96 | `hy4-flash-strata` | 54.2 (37.4–71.0) | Maya (Maya-L IQ4_XS) 52.4 (37.6–67.2) |
| 5 | GLM-5.3-Flash Maya-S24 | `glm-maya` | 49.3 (37.8–60.8) | none |
| 6 | Qwen3.8-Flash-Next IQ3_XXS | `flash-next-strata` | 48.6 (33.5–63.8) | none |
| 7 | Qwen4-35B-A3B UD-IQ4_XS | `qwen4-35b-strata` | 46.1 (30.8–61.4) | none |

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

- **Hy4 Maya 1.2.16** measures routing separately for each GPU layout. Calibration can warm the file cache before the prompt. With saved calibration and both shards cold, the first token took 190.25 seconds. Background reading remains off. Keep the required repeat on severe slowdowns.

- **Tela MiniMax H3** sets quantization and LoRA at startup. Omit both from API requests. Image uses six steps without a LoRA. Video uses the eight-step turbo LoRA and INT8 video decoder. Short validation covers a 1024 × 1024 image and a 39-frame 512 × 288 clip with stereo audio. Editing, reference video and the full idle timeout remain untested.
- **Hy4 Maya** retains equal soft and hard memory limits of 89.77 GiB. Its main ranking reached the time limit during item 117. The first 45 were graded.
- **MiniMax H3 Image** has only the short square-image checks: no image editing, one non-square size, and the saved workflow has not been opened in the browser UI. 4096² leaves about 0.5 GiB on the 3080 Ti. [MINIMAX-H3-IMAGE-20261115.md](evidence/MINIMAX-H3-IMAGE-20261115.md)
- **`deepseek-unsloth-strata` is frozen on Strata 0.2.13.** Upstream dropped DeepSeek in 0.2.14, so this profile gets no more engine fixes; `deepseek-maya` runs the same checkpoint on an engine that is still updated. Keeping or retiring the Strata profile is the owner's call. [ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md](evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md)
- **ComfyUI 0.48.0 and Raylight 1.12.0** (promoted Dec 9) have only the short 1024² image and 512x288 video checks; the earlier image models' 2048² and the 720p and 1080p video sizes were not re-run on 0.45.0–0.48.0 (MiniMax H3 Image was measured on 0.45.0 at 2048² and 4096²). Raylight 1.12.0 disabled USP for Wan 2.2 5B TI2V, so the isolated Raylight trial stage now runs CFG=2 + FSDP (`28.50 s` repeat, 12.4% faster than `1.11.0`'s `32.53 s`). [ENGINE-UPDATES-20261209-DIFFUSION.md](evidence/ENGINE-UPDATES-20261209-DIFFUSION.md)
- **Context limits.** The December quality refresh covers ordinary benchmark requests. Full-context qualification remains separate.
- **Quality benchmark gaps:** none of the ranked entries was run with thinking on (only the Inkling 2 Mini trial, which cannot turn it off); samples are screening-size.
- **Router parity** requires the AMD agent to adopt the NVIDIA disconnect and web-search fixes. The NVIDIA hub now interrupts pending worker reads on disconnect. API names and benchmark inputs remain unchanged.
- **DeepSeek GPU placement** remains automatic. The December 12 short DSH checks favored Maya’s automatic 22/18 split. Strata’s 21/19 automatic split finished within 1.1% of the manual alternatives with saved prompt reuse disabled. The two engines order the GPUs differently.


## Idle state

Router idle, no worker loaded, both GPUs at 1 MiB, no `data/GPU-LOCK`, GPU unlock VERIFIED.
