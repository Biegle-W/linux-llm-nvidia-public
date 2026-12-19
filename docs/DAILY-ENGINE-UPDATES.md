# NVIDIA daily engine updates

## NVIDIA daily update — December 19, 2026

[Maya 1.2.31](https://github.com/mw00/project-maya/releases/tag/v1.2.31) passed the CUDA checks on each GPU and the GLM and DeepSeek validation. The nine releases since 1.2.22 mostly add the separate Mistral 5 Nano engine. The GLM engine changed only in an ablation-capture fix, and DeepSeek changed in 1.2.23, 1.2.30 and 1.2.31. [Strata 0.2.34](https://github.com/Niko1221/Strata/releases/tag/v0.2.34) passed all four managed routes on signed feed 159. Control and the Flash-Next and Qwen4 engines moved to 0.1.84. Hy4 and Inkling reuse their 0.1.83 packages. Flash-Next kept MTP under the new control, whose default for new installs is DFlash2. Qwen4 reported DFlash2 active on engine 0.1.84 with no fallback. DeepSeek Strata stayed on 0.2.13. DeepSeek Harness stayed on 0.3.0-rc.4, the newest npm release. Tela 0.5.25 is available and remains monitor-only.

Each row compares one short DSH tool call per build, with zero cached prompt tokens and load time excluded. All workers released their reservations. Decode fell 15.0% on GLM, 13.6% on DeepSeek Maya and 7.7% on Qwen4 in these single pairs. The update policy treats these as warnings. Quality scores remain unchanged.

| Change and route | Prefill (tok/s) | First token (s) | Decode (tok/s) | Context | Weights |
|---|---:|---:|---:|---:|---|
| Maya · GLM-5.3 Flash Maya-S24 | 533.8 → 512.1 | 11.02 → 11.47 | 14.0 → 11.9 | 65,536 | 94.70 GB NVMe |
| Maya · DeepSeek Flash 1214 IQ1_M | 291.8 → 298.6 | 22.44 → 22.17 | 13.2 → 11.4 | 32,768 | 231.47 GB NVMe |
| Strata · Flash-Next IQ3_XXS | 1146.9 → 1158.6 | 5.34 → 5.30 | 57.7 → 57.3 | 131,072 | 75.84 GB NVMe |
| Strata · Inkling 2 Mini SQ-10 | 2075.3 → 2081.5 | 3.56 → 3.55 | 65.1 → 65.3 | 131,072 | 10.47 GB SATA |
| Strata · Hy4-Flash SQ-96 | 221.8 → 217.3 | 26.89 → 27.46 | 26.5 → 26.0 | 131,072 | 158.10 GB NVMe |
| Strata · Qwen4 UD-IQ4_XS | 3887.9 → 3889.9 | 1.65 → 1.66 | 144.5 → 133.4 | 131,072 | 32.04 GB SATA |

A review of [lcz.me](https://lcz.me/), Chinese-language discussions and both upstream trackers found no confirmed regression for these routes on Ampere cards. No report covered this exact card pair.

## Tela 0.5.23 switching fix — December 17, 2026

After the initial hold, [Tela 0.5.23](https://github.com/sfumato-ai/tela/releases/tag/v0.5.23) passed consecutive image, video and image launches. The launcher now waits for closed connections to expire before reserving GPUs and refuses a live listener. The single 1024² image and 512×288 video renders took 2.87 and 7.15 seconds, excluding startup.

## NVIDIA daily update — December 17, 2026

[Maya 1.2.22](https://github.com/mw00/project-maya/releases/tag/v1.2.22) passed GLM and DeepSeek validation. [Strata 0.2.33](https://github.com/Niko1221/Strata/releases/tag/v0.2.33) passed all four managed routes with signed control and engines 0.1.83. DeepSeek Strata stayed on 0.2.13. [DSH rc.4](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.4) passed a separate Qwen4 comparison on the new Strata build. [Tela 0.5.23](https://github.com/sfumato-ai/tela/releases/tag/v0.5.23) rendered both outputs individually. Immediate mode switching failed while the previous connections were closing, so the first run restored 0.5.21 pending the switching fix.

Each row compares one short DSH tool call per build, with zero cached prompt tokens and load time excluded. All workers released their reservations. Flash-Next decode fell 5.7% in this pair. Quality scores remain unchanged.

| Change and route | Prefill (tok/s) | First token (s) | Decode (tok/s) | Context | Weights |
|---|---:|---:|---:|---:|---|
| Maya · GLM-5.3 Flash Maya-S24 | 534.9 → 509.4 | 10.99 → 11.54 | 14.4 → 13.9 | 65,536 | 94.70 GB NVMe |
| Maya · DeepSeek Flash 1214 IQ1_M | 293.4 → 297.1 | 22.50 → 22.25 | 12.2 → 13.1 | 32,768 | 231.47 GB NVMe |
| Strata · Flash-Next IQ3_XXS | 1138.3 → 1097.4 | 5.38 → 5.58 | 57.9 → 54.6 | 131,072 | 75.84 GB NVMe |
| Strata · Inkling 2 Mini SQ-10 | 2076.4 → 2066.7 | 3.56 → 3.58 | 65.1 → 65.1 | 131,072 | 10.47 GB SATA |
| Strata · Hy4-Flash SQ-96 | 217.3 → 222.5 | 27.51 → 26.79 | 23.2 → 25.7 | 131,072 | 158.10 GB NVMe |
| Strata · Qwen4 UD-IQ4_XS | 3837.6 → 3888.9 | 1.68 → 1.66 | 134.9 → 140.1 | 131,072 | 32.04 GB SATA |
| DSH · Qwen4 Strata UD-IQ4_XS | 3874.5 → 3859.4 | 1.66 → 1.67 | 147.9 → 144.4 | 131,072 | 32.04 GB SATA |

Qwen4 uses 57.33 GB including existing packs. The DSH row uses a fresh baseline after the Strata update.

## Maya, ComfyUI and Tela — December 15, 2026

[Maya 1.2.18](https://github.com/mw00/project-maya/compare/v1.2.16...v1.2.18) passed CUDA checks on each GPU and both short DSH tool calls with resource monitoring and owned unload. Each cell shows one run on 1.2.16 → one on 1.2.18. Both versions reported zero cached prompt tokens. TTFT excludes loading.

| Model and quant | Engine prefill (tok/s) | TTFT (s) | Engine decode (tok/s) | Context | NVMe (GB) |
|---|---:|---:|---:|---:|---:|
| GLM-5.3 Flash Maya-S24 | 536.8 → 530.5 | 10.95 → 11.07 | 14.0 → 14.3 | 65,536 | 94.70 |
| DeepSeek Flash 1214 IQ1_M | 251.3 → 296.6 | 26.05 → 22.27 | 12.0 → 11.9 | 32,768 | 231.47 |

[ComfyUI 0.49.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.49.0) passed three 1024² image checks, Wan and LTX video checks and both Wan trial stages. Raylight stayed at 1.12.0. [Tela 0.5.21](https://github.com/sfumato-ai/tela/releases/tag/v0.5.21) passed the 1024² image and 512×288 video checks and released the GPU reservation on exit. No higher resolutions or long quality runs were tested.

## HyperQwen and DeepSeek Harness — December 14, 2026

HyperQwen 5db33c8 passed on vLLM 0.34.0 with the previous harness. DeepSeek Harness 0.3.0-rc.2 then passed separately on unchanged Qwen4 with isolated Node 24.24.0. Both tool round trips and owned unloads passed. The DSH pair showed a longer prompt (5,726 to 6,053 tokens) and 27.6% lower first-call decode (164.1 to 118.8 tok/s). These single-run warnings are within policy. Both previous runtimes were retained.

## Flash-Next Qwen 0.1.73 — December 14, 2026

Flash-Next now follows daily signed Strata updates. Qwen 0.1.73 passed the paired DSH tool call and owned unload on control 0.1.80. Prefill fell 8.7% and decode fell 10.5% in this single pair. Both are warnings under the promotion policy. The previous 0.1.65 engine remains available for rollback.

## Strata 0.2.31 and Qwen4 — December 14, 2026

Qwen4 now follows daily signed Strata updates. Control 0.1.80 and q4-lite 0.1.79 passed the short DSH tool and unload check on the existing SATA weights with DFlash2 active. Flash-Next, Hy4 and Inkling passed on the shared control with unchanged engines. DeepSeek stays frozen on 0.2.13. Hy4 decode fell 5.5% in one pair, from 23.7 to 22.4 tok/s. The update policy treats this as a warning.

## Tela 0.5.20 — December 14, 2026

The NVIDIA desktop now starts H3 Image and FL2VA video separately. Each process sets quantization and LoRA before serving requests. Both short generation checks passed with owned shutdown. The existing SATA weights, single-card memory budget and host RAM exception are unchanged. Version 0.5.1 remains available for rollback.

## December 13, 2026 — Maya 1.2.16

Build 58ad9406 passed the paired DSH tool, follow-up, resource and owned unload checks for GLM, DeepSeek and Hy4. The NVIDIA builder selects the MMA host reference for the GLM test on sm_86. That test and the two DeepSeek checks passed on both cards. The CUDA serving kernels were unchanged by the test fix.

Hy4 measured two GPU layouts for 247 and 249 seconds. These starts warmed file pages before the prompt. The first had 138.6 tok/s prefill, 40.43 s TTFT and 15.2 tok/s decode. With saved calibration and both shards cold the repeat had 29.1 tok/s prefill, 190.25 s TTFT and 20.4 tok/s decode. All three had zero prompt tokens cached. The background reader remains off.

## Strata 0.2.30 — December 12, 2026

Signed Control 0.1.79 passed paired short DSH validation on Flash-Next, Hy4 and Inkling. The updater now reads the nested package list, checks the installed component manifests and preserves the working directories required by Hy4 and Inkling. All engine binaries and both Qwen4 and DeepSeek pins stayed unchanged.

[Release notes](https://github.com/Niko1221/Strata/releases/tag/v0.2.30) and [changes since 0.2.29](https://github.com/Niko1221/Strata/compare/v0.2.29...v0.2.30) focus on Qwen4 v3 routing and new Qwen4 packages. The q4-lite spill warning concerns those new tiers. The three updated profiles use the same CUDA 13 inference binaries as before. Signed feed sequence 155 matched the installed Hy4 and Inkling manifests. Only Flash-Next needed a preset change.

One real DSH tool call per side at 131,072 configured tokens. Native rates and client first output exclude model loading. Follow-up and owned unload passed. No sustained speed or full-context claim.

| Route | Prefill tok/s | First output s | Decode tok/s | Prompt / output before → after | Cached before → after |
|---|---:|---:|---:|---:|---:|
| `flash-next-strata` | 1,270.0 → 1,258.5 | 4.55 → 4.59 | 68.8 → 69.1 | 5599 / 41 → 5599 / 41 | 0 → 0 |
| `hy4-flash-strata` | 212.7 → 214.4 | 26.84 → 26.59 | 23.2 → 24.2 | 5532 / 29 → 5532 / 29 | 0 → 0 |
| `inkling-strata` | 2,140.9 → 2,131.7 | 3.32 → 3.34 | 65.4 → 65.4 | 6965 / 89 → 6965 / 89 | 0 → 0 |

## 2026-12-12 — Maya follow-up

Maya 1.2.14 (`7feea0ab`) passed the short DSH and unload checks on GLM, DeepSeek and Hy4. The GLM MMQ test used the V100 reference on Ampere. Selecting the MMA reference in a diagnostic copy resolved the mismatch on both cards without changing the kernel or tolerance. Tela 0.5.20 still rejects the video settings. All other tracked revisions were unchanged. [Maya 1.2.14 and the GLM kernel investigation](evidence/MAYA-1214-20261212.md)

## 2026-12-12: daily run — Maya 1.2.13, HyperQwen 055c7de

Owner's standing daily task, validation test only (short DSH check). Review, before and after: [ENGINE-UPDATES-20261212-DAILY.md](evidence/ENGINE-UPDATES-20261212-DAILY.md).

- maya: **promoted**; `fd5ebf62706e` (v1.2.11) → `b77079680433` (v1.2.13), the first install from the reduced build (523 s) and the first through the fixed `engine_update.py` swap and commit. `glm-maya` 13.4 against 13.7 tok/s, `deepseek-maya` 9.1 against 8.2, `hy4-flash-maya` 16.8 then 22.0 on a second run against 21.6. Installed hashes identical after the swap, after the checks and after the commit.
- maya build tests: 281 of 283 on each card. `glmd_mmq_sm70_test` needs V100 code (not built here); `glmd_mmq_ids_test` fails on both cards (glm-dsa prefill kernel, GGUF types 12 and 13, 6.3e-4 from the host reference): open item, no earlier log to compare with. The fixture tests need `MAYA_PYTHON` and `MAYA_GGUF_PY` (the default `python3` has no numpy or gguf-py).
- hyperqwen: **promoted**; `f7230da568fe` → `055c7de4de54` (Qwen4-only upstream changes; environment rebuilt, patch stack unchanged). `qwen27b-hyperqwen` 63.5 against 63.3 tok/s.
- strata 0.2.29, sglang: unchanged. tela v0.5.19: listed only. `qwen4-35b-strata`: pinned, not run.

## 2026-12-11 (evening): `engine_update.py` swap no longer undone by recovery; commit verifies the install

Owner: "Yes" to fixing the tool that undid its own swap that morning (see the entry below). Script-only: nothing swapped, no GPU use.

- **Cause.** `engine_update.py swap` recorded a pending transaction owned by its own process, which exits before the after-checks. `daily_engine_update.py --smoke-current` (the after-check) begins with the updater's recovery, which saw a pending swap with a dead owner and rolled it back; `commit` then marked the rolled-back journal as committed.
- **Fix.** The pending record of a hands-on swap now carries a mark (the boot it was made on and a lease, 6 hours by default, `swap --lease-hours`). Recovery leaves such a swap alone while its run is alive and still clears a stale reservation; after a reboot or an expired lease it is an orphan and production is restored and checked as before. A pending record without the mark (the scheduled updater's) is recovered as before. `Transaction.commit` refuses a journal that is not `prepared` ("Nothing to commit: this transaction is rolled-back") and one whose installed files or folders are not the candidates it installed (sha256 per file, the candidate folder's identity per directory). `swap` refuses to start while another provisional update is pending, and a scheduled run refuses to start over a live hands-on swap.
- **Tests.** `tests/test_hands_on_swap.py`, 12 tests in a temporary install root: the December 11 sequence (swap, recovery, commit) keeps the swap; a swap orphaned by a reboot or an expired lease is rolled back and its profiles checked; commit fails on an undone swap, on a file hash mismatch and on a wrong folder. Full suite: 691 pass, 2 skipped.
- **End to end**, three separate processes in a scratch root under `/tmp` (swap, `daily_engine_update.py --recover-only`, commit): with the fix the engine file and tree stay on the new version through recovery and the journal ends `committed`; with the scripts of the previous commit the same sequence restores the old version and still reports `committed`. Note for anyone repeating it: the old scripts' recovery goes on to check the restored profiles and starts the shared `llm-router-worker.service` unit from the scratch copy; it failed at once on the missing `models/` folder, before any GPU use, and left nothing behind (router idle, both cards at 1 MiB, no lock). Do not run the old recovery outside mocks.

## 2026-12-11: daily run — driver 620.73.04, Maya 1.2.11, HyperQwen f7230da

Owner's standing daily task, validation test only (short DSH check). Review, before and after: [ENGINE-UPDATES-20261211-DAILY.md](evidence/ENGINE-UPDATES-20261211-DAILY.md).

- driver: a system update installed the 620 userspace at 03:01 (mismatch with the loaded 615 module, unlock pending); after the owner's reboot both cards run 620.73.04 and the unlock is VERIFIED. Every route but the pinned `qwen4-35b-strata` passes the short DSH check on it at its usual speed.
- maya: **promoted**; `5353726f4643` (v1.2.9) → `fd5ebf62706e` (v1.2.11). `glm-maya` 14.0 against 14.0 tok/s, `deepseek-maya` 8.4 against 8.1, `hy4-flash-maya` 16.1 against 21.6 then 21.3 on a second run. Both local patches applied with line offsets only; the idle adapter accepts the new `idle_unload_setting()` line.
- The first swap, done with `scripts/engine_update.py`, was rolled back a second later by the updater's own recovery when the after-check started; the build was reinstalled with pre-images and `rollback.sh`. See the evidence file before using `engine_update.py swap` again.
- hyperqwen: **promoted**; environment rebuilt at `f7230da568fe` (adds the `meteorjson` JSON encoder packages to the requirements; vLLM 0.34.0 and the patch stack unchanged). `qwen27b-hyperqwen` 63.5 and 63.5 against 63.4 tok/s.
- strata, sglang **unchanged**; comfyui, raylight, mesh, gguf **pinned-current**; tela `v0.5.19` review-required, not installed.
- build time (owner: "yes"): the Maya builder skips the unused Qwen4 engine, uses 8 jobs and an optional ccache; a timing stage of v1.2.11 took 8 min 51 s against 43 minutes (not installed; the scratch stage was removed).

## 2026-12-10: daily run — HyperQwen pin bb2bfed (no rebuild)

Owner's standing daily task, validation test only (short DSH check). Upstream check: maya (`5353726f4643`, v1.2.9), strata (`3f72fa282604`, v0.2.29) and sglang **unchanged**; comfyui `v0.48.0`, raylight `1.12.0`, mesh, gguf **pinned-current**; tela `v0.5.18` review-required (rolled back the evening before), not installed; `qwen4-35b-strata` pinned.

- hyperqwen: **pin moved, no rebuild**; `b5f89fbe1ab5` → `bb2bfedbdfc0`. The six commits add Qwen4 `spec-lookup` drafting and its docs; under `qwen3.8/` the trees of `patches/`, `docker/` and `kvarn/` and `scripts/int8_overrides.py` are identical to `b5f89fb`, so a rebuild would give the installed environment. `qwen27b-hyperqwen` passes on it: prefill 2201 tok/s, first token 2.66 s, decode 63.5 tok/s (63.3 on December 9). Raw: [20261210-hyperqwen-pin.json](evidence/validation-results/20261210-hyperqwen-pin.json).

## 2026-12-10: `qwen4-35b-strata` moved to signed Strata 0.2.29 (`strata-q4-lite` 0.1.77 + control 0.1.78)

Owner's request ("Yes. Push and update strata"). [QWEN4-STRATA-0229-20261210.md](evidence/QWEN4-STRATA-0229-20261210.md).

- `qwen4-35b-strata`: **promoted** (still pinned); `f60fcb3` + PR #7797 source build (`0.1.75.0`) → signed Strata `v0.2.29` release (`strata-q4-lite` `0.1.77` CUDA 13 + control `0.1.78`, feed sequence `154`), keeping DFlash2 drafting and identical weights/settings. Paired short DSH check: **pass**, prefill `3,566.9` against `3,786.9 tok/s`, TTFT `1.70` against `1.62 s`, decode `148.9` against `119.9 tok/s` (+24.2%), owned unload back to `1 MiB` per card.

## 2026-12-09 (evening): Diffusion updates — ComfyUI 0.48.0, Raylight 1.12.0; Tela v0.5.18 rolled back

Owner's request ("update all three diffusion engines, and check their updates too"). Upstream review, before and after: [ENGINE-UPDATES-20261209-DIFFUSION.md](evidence/ENGINE-UPDATES-20261209-DIFFUSION.md).

- comfyui: **promoted**; `a277b5bf213e` (`v0.46.0`) → `96489a738aa2` (`v0.48.0`), with `comfyui-frontend-package` 1.61.13, `comfyui-workflow-templates` 0.11.130, `comfyui-embedded-docs` 0.5.19, `comfy-aimdo` 0.6.2, and `comfy-kitchen` 0.2.43 (PyTorch unchanged in both environments). All 7 image/video checks and both `--check-ui` checks pass at the same repeat speed (`4.06 s` Qwen Turbo, `5.07 s` FLUX3 Klein, `7.09 s` MiniMax H3, `20.36 s` Wan 2.2 entry, `36.40 s` LTX 2.3 Mesh entry, `32.53 s` Wan Raylight); Qwen and FLUX3 images differ at the pixel level due to upstream model/kitchen updates and were visually verified clean.
- raylight: **promoted**; `b2ecc0237f55` (`1.11.0`) → `ec9376fe4733` (`1.12.0`). Local patch applied cleanly and refreshed (`patch_sha256` updated). Upstream disabled USP for Wan 2.2 5B TI2V, so the isolated Wan Raylight trial stage in `scripts/comfy_video_trial.py` moved from `ulysses_degree=2, cfg_degree=1` to `ulysses_degree=1, cfg_degree=2` (with FSDP); `wan22-5b-raylight` passed at `42.76 / 28.50 s` (12.4% faster than `1.11.0`'s `32.53 s` repeat, 1,954 audited modules across 2 GPUs, frame visually verified clean).
- tela: **rolled back to `v0.5.1`**; `v0.5.18` (`cu134`, matching host CUDA 13.4) passed `tela doctor` and the 1024² image check (`4.82 s`), but failed `/v1/videos` with HTTP 400 because upstream changed `lora` and `quant` to `HttpPolicy::deny`, preventing one `tela serve` instance from serving both the LoRA-free image model and the 8-step turbo video model.
- pinned Strata checks (read-only): `qwen4-35b-strata` has an official signed `v0.2.29` `strata-q4-lite` `0.1.77` CUDA 13 package with built-in DFlash2 (PR #7797 landed via #8211); `flash-next-strata` Qwen engine stays pinned at `0.1.65` (`v0.2.29` feed still carries the already-slower `0.1.73`).

## 2026-12-09: daily run — Maya 1.2.9, Strata 0.2.29, HyperQwen b5f89fb

Owner's standing daily task, validation test only (short DSH check); the server was off on December 8. Upstream review, before and after: [ENGINE-UPDATES-20261209-DAILY.md](evidence/ENGINE-UPDATES-20261209-DAILY.md).

- maya: **promoted**; `0131599a9178` (v1.2.5) → `5353726f4643` (v1.2.9; Qwen4 engine work only, nothing changes for GLM, DeepSeek or Hy4). `glm-maya` 14.2 against 14.0 tok/s, `deepseek-maya` 8.1 against 7.9, `hy4-flash-maya` 16.6 against 18.9 (the before-run measured its prompt route; first token 39.1 against 181.2 s). Both local patches applied with line offsets only.

- strata: **promoted**; `3f72fa282604` (v0.2.29, control 0.1.78 from the signed feed; engines unchanged). `flash-next-strata` keeps Qwen engine 0.1.65 (69.0 against 64.3 tok/s), `inkling-strata` (65.5 against 65.6), `hy4-flash-strata` (21.9 then 27.9 against 26.2) and `deepseek-unsloth-strata` (11.9 against 12.0) pass.
- `flash-next-strata` did not load at the start of the day: the December 5 clean-up had removed the staging folder with its Qwen engine 0.1.65 and the old control folder with its expert profile. Restored from the signed v0.2.19 package, then moved to `runtimes/strata-qwen/` and recorded in `config/flash-next-strata-runtime.json`; passes from there (64.9 tok/s).
- hyperqwen: **pin moved, no rebuild**; `b5f89fbe1ab5` only moves the Qwen3.8-27B track into `qwen3.8/` (patch stack and requirements trees identical). The installed environment passes (63.3 tok/s).
- sglang **unchanged**; comfyui `v0.47.0`, raylight `1.12.0`, tela `v0.5.18` pinned, not installed; mesh, gguf **pinned-current**; `qwen4-35b-strata` pinned.

## 2026-12-07: daily run — Maya 1.2.5

Owner's standing daily task, validation test only (short DSH check). Upstream review, before and after: [ENGINE-UPDATES-20261207-MAYA-125.md](evidence/ENGINE-UPDATES-20261207-MAYA-125.md).

- maya: **promoted**; `6c46c34f4727` (v1.2.1) → `0131599a9178` (v1.2.5; 1.2.2 to 1.2.4 speed up the Qwen4 engine, 1.2.5 adds Qwen4 refusal ablation and small DeepSeek, Hy4 and server fixes). `glm-maya` 14.2 against 14.2 tok/s, `deepseek-maya` 8.4 against 8.5, `hy4-flash-maya` 17.0 against 20.8 (the before-run measured its prompt route; first token 40.6 against 191.0 s). Both local patches applied with line offsets only.
- strata, hyperqwen, sglang **unchanged**; comfyui `v0.47.0`, raylight `1.12.0` pinned, not installed; mesh, gguf **pinned-current**; `qwen4-35b-strata` pinned.

## 2026-12-06: daily run — Maya 1.2.1

Owner's standing daily task, validation test only (short DSH check). Upstream review, before and after: [ENGINE-UPDATES-20261206-MAYA-121.md](evidence/ENGINE-UPDATES-20261206-MAYA-121.md).

- maya: **promoted**; `cacbe736262f` (v1.1.94) → `6c46c34f4727` (v1.2.1; 1.2.0 and 1.2.1 add and speed up a Qwen4 engine, nothing changes for the other models). `glm-maya` 14.0 against 14.0 tok/s, `deepseek-maya` 7.9 against 8.4 (warning), `hy4-flash-maya` 16.3 against 19.7 (the before-run measured its prompt route; first token 39.5 against 191.0 s). Both local patches applied with line offsets only.
- strata, hyperqwen, sglang **unchanged**; comfyui `v0.47.0`, raylight `1.12.0` pinned, not installed; mesh, gguf **pinned-current**; `qwen4-35b-strata` pinned.

## 2026-12-05 (later): HyperQwen ecec722 on vLLM 0.34 with Humming int8 (owner: "switch hyperqwen")

- hyperqwen: **promoted**; `cb84f44aafdf` (vLLM 0.33.0) → `ecec7220618a` (vLLM 0.34.0), the environment staged that morning. The profile drops `VLLM_MARLIN_INPUT_DTYPE` and the two `VLLM_MARLIN_INT8_*` patterns (vLLM 0.34 removed Marlin's int8 activations) and gets upstream's `--hf-overrides` group from `scripts/int8_overrides.py` (`INT8_LAYERS=mlp`: int8 per-token activations on the MLP layers through Humming; lm_head, embeddings and MTP keep their own groups, as the old exclude did), `--disable-extensible-kv-cache` (keeps 0.33's KV sizing) and the venv's NVRTC folder on `LD_LIBRARY_PATH` (set by the launcher). Same weights. Short DSH check: **pass**, prefill 2,087 tok/s (2,097), first token 2.81 s (2.79), decode 63.4 tok/s (62.7); the server log shows `Humming layer config: a_dtype=int8` on both cards. [Evidence](evidence/HYPERQWEN-ECEC722-HUMMING-20261205.md)

## 2026-12-05: daily run — Strata 0.2.28; HyperQwen ecec722 rolled back

Owner: engines to the latest version on both servers every day, verified only by the short tool-call validation test. Upstream review, before and after: [ENGINE-UPDATES-20261205-DAILY.md](evidence/ENGINE-UPDATES-20261205-DAILY.md).

- strata: **promoted**; `e654c31512de` (v0.2.28, control 0.1.75.0). No new Linux CUDA engine: `flash-next-strata` keeps Qwen engine 0.1.65 (68.0 against 66.4 tok/s), `inkling-strata` (65.7 against 65.7), `hy4-flash-strata` (26.4 against 26.3) and `deepseek-unsloth-strata` (12.3 against 12.2) pass at the same speed.
- hyperqwen: **rolled back**; `ecec7220618a` moves to vLLM 0.34.0, which removed `VLLM_MARLIN_INPUT_DTYPE` (the profile's int8 activations now need `--quantization humming`). The worker did not load; `cb84f44` restored and passes (62.7 tok/s). Needs a profile change on the owner's word.
- Validation test only (short DSH check). sglang, maya **unchanged**; comfyui `v0.47.0`, raylight `1.12.0` pinned, not installed; mesh, gguf **pinned-current**; `qwen4-35b-strata` pinned.

## 2026-12-04: daily run — Strata 0.2.25, Maya 1.1.94, HyperQwen cb84f44

Owner: engines to the latest version on both servers every day, verified only by the short tool-call validation test. Upstream review, before and after: [ENGINE-UPDATES-20261204-DAILY.md](evidence/ENGINE-UPDATES-20261204-DAILY.md).

- strata: **promoted**; `781d7d55abe3` (v0.2.25, control 0.1.73). `inkling-strata` on `strata-inkling` 0.1.73, `hy4-flash-strata` (same Hy4 engine 0.1.67) and `deepseek-unsloth-strata` (frozen engine) pass at the same speed. `flash-next-strata` keeps Qwen engine 0.1.65 (0.1.73: 57.1 against 64.8 tok/s; warning only, as for every Qwen engine since 0.1.66).
- maya: **promoted**; `cacbe736262f` (v1.1.94). All three entries pass at the same speed; `hy4-flash-maya` first token 40.6 against 191.2 s (the before-run measured its prompt route), generation 16.0 against 20.0 tok/s (warning; 16.2-17.0 on earlier runs).
- hyperqwen: **promoted**; `cb84f44aafdf`, environment rebuilt (owner: "do all of them"): 62.6 and 62.8 against 62.9 tok/s.
- Validation test only (short DSH check); gBench is a quality test since December 4. sglang **unchanged**; comfyui `v0.47.0`, raylight `1.12.0` pinned, not installed; mesh, gguf **pinned-current**; `qwen4-35b-strata` pinned.

## 2026-12-02: Strata 0.2.24

At the owner's request ("the latest version of strata is optimized for hy4"). Upstream review, before and after: [ENGINE-UPDATES-20261202-STRATA-0224.md](evidence/ENGINE-UPDATES-20261202-STRATA-0224.md).

- strata: **promoted**; `70ac2f24647c` (v0.2.24, control 0.1.72). The Hy4 work in this release is a new Hy4-Flash GGUF path (other weights); the `.strata` Hy4 engine is unchanged (0.1.67, same feed package), so `hy4-flash-strata` gets only the new control: generation 22.6 then 25.6 against 26.0 tok/s, same prompt speed. `inkling-strata` on `strata-inkling` 0.1.72 (`de049c2208cb`; FP8 K/V now the default): 65.7 against 66.8 tok/s. `flash-next-strata` keeps Qwen engine 0.1.65: engine 0.1.72 generated 57.1 and 54.6 against 69.0 (warning only; kept as for every Qwen engine since 0.1.66). `deepseek-unsloth-strata` (frozen engine) passes. gBench 6/6 on every run.
- Warning: unattended upgrades (user-space packages only) briefly made the unlock check fail during the after-run; it read VERIFIED again at once.
- maya: `aad6b12c57cc` available; not part of this request. comfyui `v0.47.0` and raylight `1.12.0` available; pinned, not installed.

## 2026-12-01: Maya 1.1.89

At the owner's request ("run engine update on both server"). Upstream review, before and after: [ENGINE-UPDATES-20261201-MAYA-1189.md](evidence/ENGINE-UPDATES-20261201-MAYA-1189.md).

- maya: **promoted**; `c9f5560142fc` (v1.1.89). `glm-maya` and `deepseek-maya` pass at the same speed. `hy4-flash-maya` first token 39.1 against 189.0 s (the before-run was the first start after a reboot and measured its prompt route); generation 16.2 against 20.5 tok/s on that run (17.0 on November 30's settled run; warning). Both local patches applied with line offsets only. gBench 6/6 on all three before and after.
- strata, hyperqwen, sglang: **unchanged**. comfyui, mesh, gguf: **pinned-current**. raylight: `1.12.0` available; pinned, not installed. The Kolibri llama.cpp pull request head is unchanged.

## 2026-11-30: Strata 0.2.23 and Maya 1.1.86

At the owner's request ("run engine updates for both servers"). Upstream review, before and after: [ENGINE-UPDATES-20261130-STRATA-0223.md](evidence/ENGINE-UPDATES-20261130-STRATA-0223.md), [ENGINE-UPDATES-20261130-MAYA-1186.md](evidence/ENGINE-UPDATES-20261130-MAYA-1186.md).

- strata: **promoted**; `4560d0379348` (v0.2.23, control 0.1.70). `inkling-strata` on `strata-inkling` 0.1.71 (`8db8753d5585`), same speed. The release has no new Linux Qwen engine (the feed still names 0.1.69) and the same Hy4 engine 0.1.67, so `flash-next-strata` keeps Qwen engine 0.1.65 and `hy4-flash-strata` its engine; both pass under the new control at the same speed. `deepseek-unsloth-strata` (frozen engine) passes. gBench 6/6 on every entry.
- maya: **promoted**; `38f1b77fdf42` (v1.1.86; its `VERSION` file still reads 1.1.85). All three entries pass at the same speed; `hy4-flash-maya` first token 39.9 against 142.8 s (the before-run still measured its prompt route). Both local patches applied with line offsets only. gBench 6/6.
- Harness fix: `scripts/gbench_template_check.py` asks gBench for the route's shared API name. Since the shared names of November 26, the check stopped before any case on `flash-next-strata`, `inkling-strata`, `deepseek-unsloth-strata`, `glm-maya` and `deepseek-maya` ("not served by the endpoint"; a harness error, not a model result).
- hyperqwen, sglang: **unchanged**. comfyui, mesh, gguf: **pinned-current**. raylight: `1.12.0` available; pinned, not installed. The Kolibri llama.cpp pull request head is unchanged.

## 2026-11-26 (afternoon): ComfyUI 0.46.0

At the owner's request. Upstream review, before and after: [ENGINE-UPDATES-20261126-COMFYUI-046.md](evidence/ENGINE-UPDATES-20261126-COMFYUI-046.md).

- comfyui: **promoted**; `v0.46.0` (`a277b5bf213e`), with frontend 1.59.6, workflow templates 0.11.111 and embedded docs 0.5.17 (six packages per environment; PyTorch unchanged). Seven image and video checks pass at the same speed (MiniMax first request +2.0 s on one run) and both page checks pass; all three image models and the Wan entry give byte-identical output. The LTX Mesh and Raylight clips already vary between two runs on 0.45.0, so their differences are not from 0.46.0. No launcher change. Watch: upstream issue 17922 (browser-page queue hang with MiniMax H3 on frontend 1.59.6, one report) was not tried here. Tags `v0.46.1`-`v0.46.3` (no GitHub releases; mostly cloud nodes and templates) were not installed.
- strata, maya, hyperqwen, sglang: **unchanged** since the morning install (read-only check at 13:47). raylight, mesh, gguf: **pinned-current**. The Kolibri llama.cpp pull request head is unchanged.

## 2026-11-26: Strata 0.2.22 and Maya 1.1.81

Started November 25; the install waited for the owner's reboot into kernel 7.0.0-44 (an unattended Ubuntu update), so the GPU unlock check could read VERIFIED. Upstream review, before and after: [ENGINE-UPDATES-20261126-STRATA-0222.md](evidence/ENGINE-UPDATES-20261126-STRATA-0222.md), [ENGINE-UPDATES-20261126-MAYA-1181.md](evidence/ENGINE-UPDATES-20261126-MAYA-1181.md).

- strata: **promoted**; `b28ca95e3e68` (v0.2.22, control 0.1.69). `inkling-strata` on `strata-inkling` 0.1.69, `hy4-flash-strata` (same Hy4 engine 0.1.67) and `deepseek-unsloth-strata` (frozen engine) run at the same speed. `flash-next-strata` keeps Qwen engine 0.1.65: engine 0.1.69 generated 56.1 and 58.2 tok/s against 67.2 on two runs (warning only; the entry keeps 0.1.65 as for every Qwen engine since 0.1.66, and 0.1.65 under the new control gives 67.2 twice). gBench 6/6 on every gated run.
- maya: **promoted**; `4a0ce6e86e18` (1.1.81). `glm-maya` and `deepseek-maya` pass at the same speed. Warning: `hy4-flash-maya` generation 13.4 against 16.1 tok/s and first token 121.8 against 109.3 s on one run, just below its earlier low of 13.5. Both local patches applied unchanged. gBench 6/6 on every run.
- Warnings: the kernel was updated by unattended upgrades, which blocks GPU work until a reboot; Strata's parked-conversation cache now sizes itself by free RAM.
- hyperqwen, sglang: **unchanged**. raylight, mesh, gguf: **pinned-current**.

## 2026-11-24: Maya 1.1.78 (push held for the owner)

Upstream review, before and after: [ENGINE-UPDATES-20261124-MAYA-1178.md](evidence/ENGINE-UPDATES-20261124-MAYA-1178.md).

- maya: **promoted**; `1016876a387e` (1.1.78). `glm-maya` and `deepseek-maya` pass at the same speed (gBench 6/6). The qualification patch was regenerated for the `MAYA_*` build-option names (`maya-qualification-v1178.patch`). Warning: `hy4-flash-maya` now measures a prompt route for 5-7 minutes on every start; its first start failed the owned unload (stop during that measurement) and gBench (timeout); the re-run passes everything, first token 209.5 s against 116.3 s, prompt reading 26.4 against 47.8 tok/s, generation 15.6 against 13.5 tok/s.

## 2026-11-24: Strata 0.2.21

Upstream review, before and after: [ENGINE-UPDATES-20261124-STRATA-0221.md](evidence/ENGINE-UPDATES-20261124-STRATA-0221.md).

- strata: **promoted**; `d46f5f268f8e` (v0.2.21, control 0.1.67). `inkling-strata` on `strata-inkling` 0.1.67: prompt reading 2,129 against 1,971 tok/s, first token 3.4 against 4.8 s, same generation. `hy4-flash-strata` on `strata-hy4` 0.1.67 and `deepseek-unsloth-strata` (frozen engine) run at the same speed. `flash-next-strata` keeps Qwen engine 0.1.65: engine 0.1.67 generated 57.8 and 58.7 tok/s against 65.5 (warning only, but 0.1.65 under the new control gives 69.0 and 66.8). gBench 6/6 on every run.
- maya: 1.1.78 (`1016876a387e`) available; recorded separately.
- hyperqwen, sglang: **unchanged**. raylight, mesh, gguf: **pinned-current**. comfyui: `v0.46.0` available; pinned, not installed.

## 2026-11-23

The `bolt-llamacpp` retirement ends upstream llama.cpp update checks. Inkling continues to use its hand-updated Unsloth runtime.

## 2026-11-22 (second run): llama.cpp b12631, Maya 1.1.74 and Strata 0.2.19

Upstream review, before and after: [ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md](evidence/ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md).

- llamacpp: **promoted**; release `b12631` (`e300919cc704`, 1.0.0-dev build 12631). Three commits after `b12628`, none for CUDA. `bolt-llamacpp` passes twice at the same speed.
- maya: **promoted**; `e8d4f297f434` (1.1.74). Both Maya profiles pass twice at the same speed. Both local patches applied unchanged. GLM now keeps 224 MiB more VRAM free per card (upstream fix for issue 1026, as DeepSeek got in 1.1.73).
- strata: **promoted** for `flash-next-strata` and `flash-next-iq4xs-strata`; `c6f6427d9de9` (v0.2.19, control 0.1.65, engine 0.1.65). `flash-next-strata` generation 68.9 and 68.6 tok/s against 65.8 before; prompt reading the same. Warning: `flash-next-iq4xs-strata` generation 44.8 tok/s against 47.2 (95%) and first token 7.20 s against 6.66 s, one run each. `hy4-flash-strata` keeps its engine 0.1.64 (the release has no newer CUDA 13 Hy4 package) and passes under the new control at the same speed. `deepseek-unsloth-strata` stays frozen at v0.2.13 and passes.
- hyperqwen, sglang: **unchanged**. raylight, mesh, gguf: **pinned-current**. comfyui: `v0.46.0` available; pinned, not installed.

## 2026-11-22: Maya 1.1.73 and llama.cpp b12628

Upstream review, before and after: [ENGINE-UPDATES-20261122-MAYA-1173.md](evidence/ENGINE-UPDATES-20261122-MAYA-1173.md).

- maya: **promoted**; `f9a053dcb5a9` (1.1.73). Both Maya profiles pass at the same speed. The DeepSeek file-cache patch had to be re-anchored (`maya-ds4-file-cache-target-v1173.patch`); the qualification patch applied unchanged. DeepSeek now keeps 192 MiB more VRAM free per card (upstream fix for issue 1026).
- llamacpp: **promoted**; release `b12628` (`8a97fa98ab1a`, 1.0.0-dev build 12628). The owner ruled the same day to follow the latest release, not only the stable one; the check now reads the newest published release, rolling builds included. `bolt-llamacpp` passes twice at the same speed.
- Unsloth llama.cpp build for `inkling-llamacpp`: **unchanged**, `b12588-mix-c0c3de8` is still the fork's newest release (checked by hand; the upstream check does not track it).
- hyperqwen, sglang, strata: **unchanged**. raylight, mesh, gguf: **pinned-current**. comfyui: `v0.46.0` available; pinned, not installed.

## 2026-11-21 afternoon: Maya 1.1.72, Strata 0.2.18 and llama.cpp main

At the owner's request (backends to support Inkling 2 Mini). Upstream review, before and after: [ENGINE-UPDATES-20261121B-MAYA-1172-STRATA-0218-LLAMACPP-MAIN.md](evidence/ENGINE-UPDATES-20261121B-MAYA-1172-STRATA-0218-LLAMACPP-MAIN.md).

- llamacpp: **promoted**; `19bc41dbb41e` (main, 1.0.0-dev build 12622), ahead of the stable release 1.0.0, because Inkling 2 Mini support exists only on main. `bolt-llamacpp` passes twice at the same speed. The upstream check follows stable releases and still reports 1.0.0.
- maya: **promoted** twice; `a906b01ff0ec` (1.1.71), then `cce2de0ed73b` (1.1.72, released during the install). Both Maya profiles pass at the same speed after each step. The 1.1.65 patches applied unchanged.
- strata: **promoted** for `flash-next-strata` and `flash-next-iq4xs-strata`; `6e38f588a646` (v0.2.18, control 0.1.64, engine 0.1.64). Same speed. `deepseek-unsloth-strata` stays frozen at v0.2.13 and passes.
- hyperqwen, sglang: **unchanged**. raylight, mesh, gguf: **pinned-current**. comfyui: `v0.46.0` available; pinned, not installed.
- Inkling 2 Mini itself: runs on the new llama.cpp as a trial at 24-27 tok/s; Maya 1.1.72's faster engine refuses this server as released. [INKLING2-MINI-TRIAL-20261121.md](evidence/INKLING2-MINI-TRIAL-20261121.md)

## 2026-11-21: Maya 1.1.70 and Strata 0.2.17

Upstream review, before and after: [ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md](evidence/ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md).

- maya: **promoted**; `b6632a0b11df` (1.1.70). Both Maya profiles pass the short DSH check at the same speed. The 1.1.65 patches applied unchanged.
- strata: **promoted** for `flash-next-strata` and `flash-next-iq4xs-strata`; `12d491da4a69` (v0.2.17, control 0.1.63, engine 0.1.63). All checks pass. Prompt reading 9% faster on both. Warning: `flash-next-strata` generation 64.5-67.5 tok/s on three runs against 81.0 and 84.8 before (about 20% lower); upstream turned the route tail skip off by default. `flash-next-iq4xs-strata` generation 46.6 and 47.9 against 49.1. `deepseek-unsloth-strata` stays frozen at v0.2.13 and passes.
- hyperqwen, sglang, llamacpp: **unchanged**. raylight, mesh, gguf: **pinned-current**.
- comfyui: `v0.46.0` available; pinned, not installed.

## 2026-11-18: Maya 1.1.67

Upstream review, before and after: [ENGINE-UPDATES-20261118-MAYA-1167.md](evidence/ENGINE-UPDATES-20261118-MAYA-1167.md).

- maya: **promoted**; `56b5216ab446` (1.1.67). Both Maya profiles pass the short DSH check (`glm-maya` 2 of 2, `deepseek-maya` 3 of 3). It fixes GLM using the wrong expert's weights when experts sit in RAM, which is this server's case. Warning: `deepseek-maya` prompt reading 175.8 and 171.2 tok/s against 187.1 before, then 209.4 on a third run. The 1.1.65 patches applied unchanged.
- hyperqwen, sglang, strata, llamacpp: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current**.

## 2026-11-16: Strata 0.2.15

Upstream review, before and after: [ENGINE-UPDATES-20261116-STRATA-0215.md](evidence/ENGINE-UPDATES-20261116-STRATA-0215.md).

- strata: **promoted** for `flash-next-strata`; `c77572806996` (v0.2.15, control 0.1.61, engine 0.1.60 unchanged). Same speed before and after (generation 80.2-85.3 tok/s over five runs on an idle server). `deepseek-unsloth-strata` stays frozen at v0.2.13 and passes.
- hyperqwen, sglang, maya, llamacpp: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current**.

## 2026-11-15: Maya 1.1.65 and Strata 0.2.14

Upstream review, before and after: [ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md](evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md).

- maya: **promoted**; `c81fab6c9d63` (1.1.65). Both Maya profiles pass the short DSH check at the same speed as 1.1.61; `glm-maya` called the tool in 3 of 3 runs. Both local patches were refreshed for 1.1.65.
- strata: **promoted** for `flash-next-strata`; `09b603886925` (v0.2.14, control 0.1.60.1, engine 0.1.60). Prompt reading 1017.8 → 1056-1064 tok/s. Warning: generation 79.4, 84.4 and 82.0 tok/s against 87.1 before (inside the spread of earlier days).
- strata, `deepseek-unsloth-strata`: **not updated and frozen at v0.2.13**. Strata 0.2.14 no longer runs DeepSeek; the profile still passes on its own 0.2.13 runtime.
- hyperqwen, sglang, llamacpp: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current**.

## 2026-11-13 midday: Maya 1.1.61

Before and after: [ENGINE-UPDATES-20261113-MAYA-1161.md](evidence/ENGINE-UPDATES-20261113-MAYA-1161.md).

- maya: **promoted**; `f66a913c628c` (1.1.61). `deepseek-maya` passes. Warning: `glm-maya` failed its first short check after the install (answered without calling the tool) and passed three repeats.
- llamacpp: **unchanged** since the morning install. hyperqwen, sglang, strata: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current**.

## 2026-11-13: llama.cpp 1.0.0

Before and after: [ENGINE-UPDATES-20261113-LLAMACPP-100.md](evidence/ENGINE-UPDATES-20261113-LLAMACPP-100.md).

- llamacpp: **promoted**; `b1b770d90d94` (1.0.0). `bolt-llamacpp` passes the short DSH check; prompt reading 501.5 → 672.2 and 673.8 tok/s, generation unchanged.
- maya: `f66a913c628c` available; not installed in this update.
- hyperqwen, sglang, strata: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current**.

## 2026-11-11 evening: Maya 1.1.60 and ComfyUI 0.45.0

Both at the owner's request. Before and after: [ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md](evidence/ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md).

- maya: **promoted**; `8b0a449c599f` (1.1.60). Both Maya profiles pass the short DSH check at the same speed as 1.1.59; the midday `glm-maya` slowdown did not repeat.
- comfyui: **promoted**; `v0.45.0` (`989d93d0d968`), with `comfy-kitchen` 0.2.41 and workflow templates 0.11.105. Six image and video checks pass at the same speed; images and the Wan entry clips are byte-identical. Two new sign-in options in the UI are switched off in the launcher.
- hyperqwen, sglang, strata, llamacpp: **unchanged**. raylight, mesh, gguf: **pinned-current**.

## 2026-11-11 midday: Maya again

Upstream released 1.1.59 a few hours after the morning install. Before and after: [ENGINE-UPDATES-20261111-MAYA-1159.md](evidence/ENGINE-UPDATES-20261111-MAYA-1159.md).

- maya: **promoted**; `027992cb1f09` (1.1.59). Both Maya profiles pass the short DSH check. Warning: `glm-maya` generation measured 13.2 and 12.3 tok/s against 14.4 on 1.1.58 (8-15% slower, inside the promotion rule); `deepseek-maya` is unchanged.
- hyperqwen, sglang, strata, llamacpp: **unchanged**. raylight, mesh, gguf: **pinned-current**.
- comfyui: `v0.45.0` available; pinned, not installed.

## 2026-11-11

Before and after: [ENGINE-UPDATES-20261111.md](evidence/ENGINE-UPDATES-20261111.md).

- maya: **promoted**; `f4067232fa59` (1.1.58). Both Maya profiles pass the short DSH check at the same speed as 1.1.57.
- hyperqwen: **pin moved** to `3d6c9543292e` without a rebuild; the 13 upstream commits change nothing this server installs or runs.
- sglang, strata, llamacpp: **unchanged**. raylight, mesh, gguf: **pinned-current**.
- comfyui: `v0.45.0` available; pinned, not installed.

## 2026-11-09 evening: HyperQwen again

Upstream moved 35 commits, almost all RTX 20-series work; the seven new patches stay off on these cards as this profile is launched. Before and after: [ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md](evidence/ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md).

- hyperqwen: **promoted**; `80cf05935949` (vLLM 0.33.0, 65 patches + 4 KVarN).
- sglang, maya, strata, llamacpp: **unchanged**. comfyui, raylight, mesh, gguf: **pinned-current** (`--check-only` at 20:25 and again after the install).
- Upstream moved once more during the install, to `e0ed0948607a` (one change, to `docker/prepare.sh`, which this server does not use). Left for the next daily check.

## 2026-11-09 hands-on installs

The nightly updater is retired; entries from here on are written by hand ([runbook](ENGINE-UPDATE-RUNBOOK.md)). Short DSH check before and after each swap: [ENGINE-UPDATES-HANDS-ON-20261109.md](evidence/ENGINE-UPDATES-HANDS-ON-20261109.md).

- strata: **promoted**; `d2f096475817` (v0.2.13, control 0.1.59.1, engine 0.1.59).
- hyperqwen: **promoted**; `9268d8d4f5a6` (vLLM 0.33.0).
- maya: **promoted**; `00655481ce2b` (1.1.57).

## 2026-11-09T15:13:54

- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- hyperqwen: **rejected-production-preserved**; upstream `9268d8d4f5a6`.
- maya: **rejected-production-preserved**; upstream `00655481ce2b`.
- strata: **rejected-production-preserved**; upstream `d2f096475817`.

## 2026-11-09T03:00:19

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- maya: **unchanged**; upstream `22fc101f2c10`.
- strata: **unchanged**; upstream `146df3c46873`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.

## 2026-11-08T03:46:31

- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- strata: **promoted**; upstream `146df3c46873`.
  - `flash-next-strata`: 131072 context, 1046.00 prefill tok/s, 86.00 decode tok/s, 5.469 s TTFT.
  - `deepseek-unsloth-strata`: 32768 context, 86.00 prefill tok/s, 11.70 decode tok/s, 66.299 s TTFT.

Effective guards (configured, not peak usage):2GiB host available;100C;3 bad2-second samples; unlimited swap occupancy; swap rates averaged over30s. Selected native reserves and active/loading PSI exceptions remain unchanged.

| Profile | Worker RAM high/max GiB | GPU policy | Active swap writes/combined | Active/loading PSI % |
| --- | ---: | --- | ---: | --- |
| qwen27b-hyperqwen | 87.77/89.77 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| qwen27b-sglang | 87.77/89.77 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| flash-next-iq1m-strata | 87.77/89.77 | 256 MiB free/card; 1024 MiB native reserve/card | 128/160 | 15 / none separately |
| flash-next-strata | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| glm-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 10 / none separately |
| deepseek-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| bolt-vllm | 87.77/89.77 | 256 MiB free/card after ready; 384 MiB fit targets | 1/8 | 10 / 15 |
| deepseek-unsloth-strata | 87.77/89.77 | 256 MiB free/card after ready; 1024 MiB native reserve | 128/160 | 15 / 15 |


## 2026-11-08T03:00:05

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- maya: **unchanged**; upstream `22fc101f2c10`.
- strata: **rejected-revision-not-retried**; upstream `146df3c46873`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.

## 2026-11-07T03:00:04

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- maya: **unchanged**; upstream `22fc101f2c10`.
- strata: **unchanged**; upstream `c3b3f5035506`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.

## 2026-11-06T14:52:51

- maya: **promoted**; upstream `22fc101f2c10`.
  - `glm-maya`: 65536 context, 551.00 prefill tok/s, 15.20 decode tok/s, 10.050 s TTFT.
  - `deepseek-maya`: 32768 context, 171.50 prefill tok/s, 7.70 decode tok/s, 34.569 s TTFT.

Effective guards (configured, not peak usage):2GiB host available;100C;3 bad2-second samples; unlimited swap occupancy; swap rates averaged over30s. Selected native reserves and active/loading PSI exceptions remain unchanged.

| Profile | Worker RAM high/max GiB | GPU policy | Active swap writes/combined | Active/loading PSI % |
| --- | ---: | --- | ---: | --- |
| qwen27b-hyperqwen | 87.77/89.77 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| qwen27b-sglang | 87.77/89.77 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| flash-next-iq1m-strata | 87.77/89.77 | 256 MiB free/card; 1024 MiB native reserve/card | 128/160 | 15 / none separately |
| flash-next-strata | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| glm-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 10 / none separately |
| deepseek-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| bolt-vllm | 87.77/89.77 | 256 MiB free/card after ready; 384 MiB fit targets | 1/8 | 10 / 15 |
| deepseek-unsloth-strata | 87.77/89.77 | 256 MiB free/card after ready; 1024 MiB native reserve | 128/160 | 15 / 15 |


## 2026-11-06T14:45:44

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- strata: **unchanged**; upstream `c3b3f5035506`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- maya: **rejected-production-preserved**; upstream `22fc101f2c10`.

## 2026-11-06T13:41:08

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- strata: **unchanged**; upstream `c3b3f5035506`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- maya: **rejected-production-preserved**; upstream `22fc101f2c10`.

## 2026-11-06T13:16:21

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- strata: **unchanged**; upstream `c3b3f5035506`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- maya: **deferred-machine-not-idle**; upstream `22fc101f2c10`.

## November5 manual entry replacement

Flash-Next IQ1_M /Strata qualified through one guarded actual DSH tool/result/exact follow-up and owned unload, replacing IQ1_S /llama.cpp. Engine versions did not change. Future grouped Strata updates now include both Flash-Next quants and DeepSeek; llama.cpp qualifies Bolt only. [Results, guards and lifecycle verification](evidence/FLASH-IQ1M-STRATA-20261105.md).

## 2026-11-05T11:48:40

- strata: **promoted**; upstream `c3b3f5035506`.
  - `flash-next-strata`: 131072 context, 934.20 prefill tok/s, 68.40 decode tok/s, 6.460 s TTFT.
  - `deepseek-unsloth-strata`: 32768 context, 83.40 prefill tok/s, 11.80 decode tok/s, 68.423 s TTFT.

Effective guards (configured, not peak usage):2GiB host available;100C;3 bad2-second samples; unlimited swap occupancy; swap rates averaged over30s. Selected native reserves and active/loading PSI exceptions remain unchanged.

| Profile | Worker RAM high/max GiB | GPU policy | Active swap writes/combined | Active/loading PSI % |
| --- | ---: | --- | ---: | --- |
| qwen27b-hyperqwen | 32.00/36.00 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| qwen27b-sglang | 32.00/36.00 | 256 MiB free/card after ready | 1/8 | 10 / none separately |
| flash-next-iq1s-llamacpp | 87.77/89.77 | 256 MiB free/card after ready; 1536 MiB fit targets | 128/160 | 15 / none separately |
| flash-next-strata | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| glm-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 10 / none separately |
| deepseek-maya | 87.77/89.77 | 1024 MiB native reserve | 128/160 | 15 / none separately |
| bolt-vllm | 87.77/89.77 | 256 MiB free/card after ready; 384 MiB fit targets | 1/8 | 10 / 15 |
| deepseek-unsloth-strata | 87.77/89.77 | 256 MiB free/card after ready; 1024 MiB native reserve | 128/160 | 15 / 15 |


## 2026-11-05T11:44:11

- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- strata: **rejected-production-preserved**; upstream `c3b3f5035506`.

## 2026-11-05T05:29:58

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- strata: **unchanged**; upstream `ffa80d73133e`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- maya: **rejected-production-preserved**; upstream `c1670044bbc0`.

## 2026-11-05T05:03:10

- hyperqwen: **unchanged**; upstream `6ab9bd05cb84`.
- sglang: **unchanged**; upstream `d61ded5b9e2d`.
- strata: **unchanged**; upstream `ffa80d73133e`.
- llamacpp: **unchanged**; upstream `cd959bae99ff`.
- comfyui: **pinned-current**; upstream `v0.44.0`.
- raylight: **pinned-current**; upstream `1.11.0`.
- mesh: **pinned-current**; upstream `3804156b4b39`.
- gguf: **pinned-current**; upstream `6ea2651e7df6`.
- maya: **rejected-production-preserved**; upstream `c1670044bbc0`.

## Cleanup and transaction-layout review fixes — November5,2026

Review finding#3 is addressed: short qualification cleanup shares the bounded exact-owner retry, and overlapping file/directory targets are rejected before baseline or activation and within transactions.494 CPU tests passed; no model run, resource-policy change or serving restart. The enabled03:00Toronto timer is unchanged. [Details](evidence/DAILY-UPDATER-RESTORATION-20261105.md).

## Recovery review fixes — November5,2026

Headless restored-production verification is now independent of candidate visibility permission, and SIGHUP enters interruption/rollback.488 CPU tests and85 focused public checks passed, including a real provisional-transaction hangup. The timer was paused during repair and restored after verification; next run November6 at03:00EST. No extra GPU benchmark or live runtime rollback was performed. [Details](evidence/DAILY-UPDATER-RESTORATION-20261105.md).

## Daily updater restored — November5,2026

Daily engine maintenance is enabled at03:00 America/Toronto, including guarded headless scheduled tests with private logs. Eight text entries use current grouped staging, paired short actual DSH checks and durable rollback; the diffusion stack receives version monitoring. The repaired exact-owner DSH path and485 CPU regressions passed. All resource guards and the20-minute update-admission gate remain. [Restoration, scope and validation](evidence/DAILY-UPDATER-RESTORATION-20261105.md). Earlier paused-update and long-suite paragraphs remain dated history.

## Engine refresh and weight sharing — November5,2026

Removed the3.418GB incomplete Qwen cache. HyperQwen, SGLang, Maya, Strata and shared llama.cpp are refreshed; ComfyUI/video integrations were already current under the stable/default-branch policy. All eight changed text entries passed guarded actual DSH read/result/exact followup and owned unload. No complete duplicate checkpoints were found; compatible entries already share weights. Daily updates stay paused; all guards and selected contexts remain. [Versions, sharing and optional cleanup](evidence/ENGINE-REFRESH-AND-WEIGHT-SHARING-20261105.md); [current observations](evidence/ALL-ENTRY-BENCHMARKS-20261105.md).

## Paused — November 1, 2026

The daily-update timer is disabled and inactive. Resume only on an explicit request. The existing recovery safeguards remain installed; the historical run results below are unchanged.

## 2026-11-01T04:35:57

- hyperqwen: **rejected-revision-not-retried**; upstream `f382342d7496`.
- sglang: **rejected-revision-not-retried**; upstream `d61ded5b9e2d`.
- strata-qwen: **rejected-production-preserved**; upstream `c62d5e3a15b4`.
- maya-glm: **rejected-production-preserved**; upstream `3589d6f12a3f`.
- maya-deepseek: **rejected-production-preserved**; upstream `3589d6f12a3f`.
- strata-deepseek: **production-failed-skipped**; upstream `c62d5e3a15b4`.

## 2026-10-31T04:22:50

- hyperqwen: **rejected-production-preserved**; upstream `f382342d7496`.
- sglang: **rejected-production-preserved**; upstream `d61ded5b9e2d`.
- strata-qwen: **production-failed-skipped**; upstream `870aedd9e1eb`.
- maya-glm: **rejected-production-preserved**; upstream `cd48762b6d48`.
- maya-deepseek: **rejected-production-preserved**; upstream `cd48762b6d48`.
- strata-deepseek: **production-failed-skipped**; upstream `870aedd9e1eb`.

## 2026-10-30T06:30:08

- hyperqwen: **unchanged**; upstream `ce9615c4f230`.
- sglang: **deferred-machine-not-idle**; upstream `d61ded5b9e2d`.
- strata-qwen: **deferred-machine-not-idle**; upstream `870aedd9e1eb`.
- maya-glm: **deferred-machine-not-idle**; upstream `cbaaec5d70fd`.
- maya-deepseek: **deferred-machine-not-idle**; upstream `cbaaec5d70fd`.
- strata-deepseek: **deferred-machine-not-idle**; upstream `870aedd9e1eb`.

## Installed October 29, 2026

The updater is scheduled for 03:00 host local time, America/Toronto on this workstation. Missed nights are skipped; there is no daytime catch-up. No engine was updated during installation. The read-only discovery check found HyperQwen unchanged and newer source revisions available for the other five components. Discovery is not qualification or promotion.

See [schedule, gates and recovery](DAILY-ENGINE-UPDATE-POLICY.md). Nightly results are prepended here; raw requests, build logs, telemetry and preimages stay in private ignored local data.
