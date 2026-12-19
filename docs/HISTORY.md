# Change history (from October 25, 2026)

This is the dated work log that used to fill `AGENTS.md`, `README.md` and `docs/CURRENT-STATE.md` (three near-copies). It is kept for evidence and is **newest first**. Many entries are superseded by later ones; for what is true now read [CURRENT-STATE.md](CURRENT-STATE.md). The README and CURRENT-STATE variants of this log, which differ in a few sections, are in git at commit `b517776`.

Dated docs moved to `docs/evidence/` on November 8, 2026. Older entries that name a file as `docs/<TOPIC>-<date>.md` mean `docs/evidence/<same name>`.

## Muse Glimmer 1.5 and Mistral 5 Nano router entries — December 19, 2026

At the owner's request both trial models became router entries: `glimmer-1.5-llamacpp` on a pinned llama.cpp b13518 build with the DFlash 2 drafter (the llama.cpp worker retired on December 5 was restored), and `mistral-5-nano-maya` on Maya 1.2.31's `maya-nemochonk` engine. Both passed the short DSH validation with owned unload. In the main ranking Glimmer scored 37/45 and Nano 35/45; in the short tool-use test Nano scored 66.0 and Glimmer 59.2; both passed gBench 6/6. Nano's first ranking run was stopped by the swap guard because the worker was charged for the shards' page cache; its supervisor now reclaims that cache, and the rerun completed. See the [entry record](evidence/GLIMMER-NANO-ENTRIES-20261219.md).

## Muse Glimmer 1.5 and Mistral 5 Nano trials — December 19, 2026

Both candidates were downloaded to SATA and tried outside the router at the owner's request. Muse Glimmer 1.5 30B UD-Q4_K_XL on llama.cpp b13518 fits on the two cards at 65,536 context and passed the DSH tool round trip at 2,311 tok/s prefill and 43.6 tok/s decode, or 207.8 tok/s with the DFlash 2 drafter on that short call. Mistral 5 Nano Maya-L on the `maya-nemochonk` engine of Maya 1.2.31 passed at 907.5 tok/s prefill and 53.0 tok/s decode at 32,768 context with experts split between VRAM and RAM. These are single short observations at reasoning effort `low`. Neither model is registered, and the weights and the llama.cpp build are kept. See the [future model test plan](FUTURE-MODEL-TEST-PLAN.md).

## NVIDIA daily update — December 19, 2026

Maya 1.2.31 and signed Strata 0.2.34 (control 0.1.84, Flash-Next and Qwen4 engines 0.1.84) passed paired short DSH checks and owned unloads on all six affected routes. Decode fell 8–15% on GLM, DeepSeek Maya and Qwen4 in single pairs, which the policy treats as warnings. DeepSeek Strata stayed on 0.2.13 and DeepSeek Harness on 0.3.0-rc.4. Muse Glimmer 1.5 and Mistral 5 Nano joined the [future model test plan](FUTURE-MODEL-TEST-PLAN.md) as unregistered candidates. See the [update ledger](DAILY-ENGINE-UPDATES.md).

## NVIDIA quality refresh — December 17, 2026

On December 17, Flash-Next scored 38/45 and both Qwen3.8-27B routes scored 37/45. The one-answer gap was inconclusive after adjustment for multiple comparisons. DeepSeek Flash 1214 scored 33/45 on Strata and 30/45 on Maya with the current expert stores. All nine routes completed the first 45 items. ComfyUI 0.49.0 passed two 2048×2048 renders each for Flux Klein, Qwen Image 2.1 Turbo and MiniMax H3 Image. Wan 2.2 5B and LTX 2.3 Mesh each passed one 33-frame clip at 720p and one at 1080p on December 17.

## NVIDIA audit deployment — December 17, 2026

The deployed changes cover signed update staging, rollback of new runtime directories, the dense benchmark unit, storage inventory, launcher safety and router recovery. Nine paired DSH checks and ComfyUI and Tela image and video renders passed. Shared router changes need separate AMD review. No AMD changes or archive removals were made.

## Tela 0.5.23 switching fix — December 17, 2026

After the initial hold, [Tela 0.5.23](https://github.com/sfumato-ai/tela/releases/tag/v0.5.23) passed consecutive image, video and image launches. The launcher now waits for closed connections to expire before reserving GPUs and refuses a live listener. The single 1024² image and 512×288 video renders took 2.87 and 7.15 seconds, excluding startup.

## NVIDIA daily update — December 17, 2026

[Maya 1.2.22](https://github.com/mw00/project-maya/releases/tag/v1.2.22) passed GLM and DeepSeek validation. [Strata 0.2.33](https://github.com/Niko1221/Strata/releases/tag/v0.2.33) passed all four managed routes with signed control and engines 0.1.83. DeepSeek Strata stayed on 0.2.13. [DSH rc.4](https://github.com/deepseek-ai/deepseek-harness/releases/tag/dsh-v0.3.0-rc.4) passed a separate Qwen4 comparison on the new Strata build. [Tela 0.5.23](https://github.com/sfumato-ai/tela/releases/tag/v0.5.23) rendered both outputs individually. Immediate mode switching failed while the previous connections were closing, so the first run restored 0.5.21 pending the switching fix.

## Maya, ComfyUI and Tela — December 15, 2026

GLM and DeepSeek passed short tool calls before and after the upgrade to Maya 1.2.18. Both workers unloaded cleanly. ComfyUI 0.49.0 passed seven checks across the image and video environments. Tela 0.5.21 passed image generation, video generation and shutdown checks. We kept the previous runtimes for rollback. Quality rankings are unchanged.

## Benchmark and setup guides — December 15, 2026

The [overview](../README.md) now compares speed, storage and quality by workload. The [Linux setup guide](LOCAL-SETUP.md) walks through Inkling on the two Ampere cards and distinguishes standalone use from the board-specific router. [Measurement notes](BENCHMARK-REPORTING.md) explain which results can be compared. No serving settings or measured scores changed.

## DeepSeek expert cache tuning — December 14, 2026

DeepSeek Flash 1214 uses a read-only DS4 expert profile and a 32 GB expert store on Maya or 64 GB on Strata. The quality ranking predates this tuning. Both routes passed production DSH validation and owned unload at 32,768 context with unchanged pressure limits.

## DeepSeek Flash 1214 in production — December 14, 2026

At the owner's request NVIDIA now serves 1214 IQ1_M through both former DeepSeek API names. The two 32,768-token routes share seven NVMe shards. Strata and Maya passed short DSH tool calls and owned unloads. Maya passed after a loading pressure stop and recovery with unchanged limits. DeepSeek Flash 1214 on Maya ranked fourth at 33/45, with 24/30 on the core. Strata scored 25/30 on the core and reached item 35 in 30 minutes, short of the 45 required for a rank. Older DeepSeek rankings refer to 1017.

## Hy4 Maya-L retirement — December 14, 2026

Removed the NVIDIA Maya-L route, launcher, updater pin and special RAM and SATA settings. DSH migrates saved selections to Hy4 Strata SQ-96. The live API and both DSH profiles list seven routes. The two retired names returned HTTP 404. The unused SATA checkpoint and auxiliary weights were removed as recorded in [storage policy](STORAGE-POLICY.md). Historical rankings retain the original model names.

## DeepSeek Flash 1017 retirement — December 14, 2026

Removed both NVIDIA routes, their public names, launcher shortcuts and updater entries. Saved local selections fall back to Qwen27B HyperQwen. The live router and both DSH profiles list eight entries. All four retired names returned HTTP 404. After the unused-weight check, the five shared shards and unused vision weights were removed. See [storage records](STORAGE-POLICY.md). The original ranking scores are historical.

## NVIDIA NVMe cleanup — December 14, 2026

The approved NVIDIA cleanup recovered 22.13 GB of NVMe space from obsolete runtime copies, a Maya build and package caches. The latest rollbacks and all active model weights remain in place. The weight inventory passed and the test suite finished with 718 tests, two skipped and no failures.

## HyperQwen and DeepSeek Harness — December 14, 2026

HyperQwen 5db33c8 passed on vLLM 0.34.0 with the previous harness. DeepSeek Harness 0.3.0-rc.2 then passed separately on unchanged Qwen4 with isolated Node 24.24.0. Both tool round trips and owned unloads passed. The DSH pair showed a longer prompt (5,726 to 6,053 tokens) and 27.6% lower first-call decode (164.1 to 118.8 tok/s). These single-run warnings are within policy. Both previous runtimes were retained.

## Flash-Next Qwen 0.1.73 — December 14, 2026

Flash-Next now follows daily signed Strata updates. Qwen 0.1.73 passed the paired DSH tool call and owned unload on control 0.1.80. Prefill fell 8.7% and decode fell 10.5% in this single pair. Both are warnings under the promotion policy. The previous 0.1.65 engine remains available for rollback.

## Strata 0.2.31 and Qwen4 — December 14, 2026

Qwen4 now follows daily signed Strata updates. Control 0.1.80 and q4-lite 0.1.79 passed the short DSH tool and unload check on the existing SATA weights with DFlash2 active. Flash-Next, Hy4 and Inkling passed on the shared control with unchanged engines. DeepSeek stays frozen on 0.2.13.

## Tela 0.5.20 — December 14, 2026

The NVIDIA desktop now starts H3 Image and FL2VA video separately. Each process sets quantization and LoRA before serving requests. Both short generation checks passed with owned shutdown. The existing SATA weights, single-card memory budget and host RAM exception are unchanged. Version 0.5.1 remains available for rollback.

## NVIDIA engine validation — December 13, 2026

Promoted Maya 1.2.16 on all three routes after paired DSH checks and kernel tests on both cards. Saved calibration kept the Hy4 cold repeat comparable with 1.2.14. Qwen4 remains pinned to Strata 0.2.29. [Update details](DAILY-ENGINE-UPDATES.md)

## NVIDIA project audit — December 13, 2026

Removed 38.89 GB of approved obsolete build outputs, environments and archives from NVIDIA. The latest Maya and HyperQwen rollbacks remain available. The rank coordinator now checks idle status before admission, verifies release after each route and stops on failed grading. Authentication stays inside the Python client. All ten route placements passed, with no change to the serving catalog or published scores.

## NVIDIA quality refresh — December 13, 2026

Eight routes ran on December 12–13. Qwen3.8-27B SGLang and DeepSeek Strata retain their December 4 main scores and November 24 tool scores. Flash-Next scored 38/45 on the main ranking. The tool ranking compares all ten routes on the same 49 items and lists the best route for each model.

## Tela split-mode validation — December 12, 2026

Tela 0.5.20 passed the image and audio/video checks in separate guarded processes. The video process used the turbo LoRA at startup and kept the eight-step schedule in the request. The existing single-process desktop remains on 0.5.1.

## Router disconnect handling — December 12, 2026

The NVIDIA hub now closes pending model connections after a client disconnects, including streamed responses and local web search. Search checks the stream flag before reserving capacity. Loopback regression tests cover blocked model responses and queue release.

## DeepSeek placement and Tela review — December 12, 2026

The DeepSeek short tool checks supported keeping automatic placement on Maya and Strata. Strata’s ordinary prompt reuse differed across trials, so the comparison used a second set of workers with saved slots disabled. Tela remains on 0.5.1 because the tagged 0.5.20 video handler still rejects the quantization and LoRA fields in the desktop request. No production settings changed.

## Strata 0.2.30 — December 12, 2026

Signed Control 0.1.79 passed paired short DSH validation on Flash-Next, Hy4 and Inkling. The updater now reads the nested package list, checks the installed component manifests and preserves the working directories required by Hy4 and Inkling. All engine binaries and both Qwen4 and DeepSeek pins stayed unchanged.

## DeepSeek consolidated on NVMe — December 12, 2026

DeepSeek Maya and Strata now share all five UD-IQ1_S shards on one NVMe device. The registry and launcher reject split placement. The model lifecycle runbook requires checking the physical destination before downloading weights.

## Qwen4 and Inkling on SATA — December 12, 2026

Both Strata routes now load from SATA through their existing paths. Inkling keeps its weights on both GPUs. Qwen4 keeps 8,308 experts on the GPUs and uses host RAM for the remainder. The move preserved engine pins, context and API names. See the [storage policy](STORAGE-POLICY.md) for physical placement and verification.

## Repository audit — December 12, 2026

Removed unused imports, corrected the local setup and unload instructions, and moved the running change log out of the live route reference. Historical evidence retains its original paths. The audit left routes, engine pins, guard settings, weights and the public file list unchanged.

## Cross-server validation and rankings — December 12, 2026

Qwen4 joined the seven-model shared registry. Nine API IDs are common. Both servers use the same strict read task, client timing report and 45-item ranking checkpoint. The earlier 75-item analysis remains supplemental. Hardware-specific profiles and serving policies stayed in place.

## Paired DSH checks and CUDA test selection — December 12, 2026

The hands-on updater reuses each profile’s proof file and saves full comparison inputs. Short validation also records optional worker paging counters. The Maya builder and installed MMQ test select the CUDA reference by compute capability. Both cards passed at the original tolerance. Serving settings and promotion thresholds are unchanged.

## Maya 1.2.14 and GLM kernel investigation — December 12, 2026

Maya 1.2.14 (`7feea0ab`) passed the short DSH and unload checks on GLM, DeepSeek and Hy4. The GLM MMQ test used the V100 reference on Ampere. Selecting the MMA reference in a diagnostic copy resolved the mismatch on both cards without changing the kernel or tolerance. [Maya 1.2.14 and the GLM kernel investigation](evidence/MAYA-1214-20261212.md)

## Qwen4-35B-A3B moved to signed Strata v0.2.29 (`0.1.77` / `0.1.78`) — December 10, 2026

At the owner's request ("Yes. Push and update strata"), moved `qwen4-35b-strata` from the custom `f60fcb3` + PR #7797 source build (`0.1.75.0`) to the official signed Strata `v0.2.29` release (`strata-q4-lite` `0.1.77` CUDA 13 + control `0.1.78`, feed sequence `154`) in `runtimes/strata-manual/0.2.29-qwen4-20261210`, keeping DFlash2 drafting and identical weights/context/settings. Paired short DSH validation passed with `3,566.9 tok/s` prefill (before `3,786.9`), `1.70 s` TTFT (`1.62`), and `148.9 tok/s` decode (+24.2% over `119.9`), and owned unload returned both GPUs to `1 MiB`. Route stays pinned; `runtimes/strata-qwen4-df2-f60fcb3` kept for rollback. [Evidence](evidence/QWEN4-STRATA-0229-20261210.md)

## Diffusion engine updates and pinned Strata checks — December 9, 2026

At the owner's request, updated ComfyUI (`v0.46.0` → `v0.48.0`, `96489a738aa2`, PyTorch unchanged; all 7 image/video checks and both `--check-ui` checks passed) and Raylight (`1.11.0` → `1.12.0`, `ec9376fe4733`; local patch refreshed, Wan 2.2 5B Raylight trial stage moved from USP=2 to CFG=2 per upstream's 1.12.0 restriction and ran 12.4% faster at `28.50 s` repeat). Tela `v0.5.18` (`cu134`) passed `tela doctor` and the 1024² image check (`4.82 s`) but failed `/v1/videos` with HTTP 400 due to upstream changing `lora` and `quant` to `HttpPolicy::deny`, and was rolled back to `v0.5.1`. Upstream check of the two pinned Strata routes confirmed `qwen4-35b-strata` has an official signed `v0.2.29` `strata-q4-lite` `0.1.77` package with DFlash2 (not swapped without owner approval), while `flash-next-strata` stays pinned on Qwen engine `0.1.65` (`v0.2.29` still ships the slower `0.1.73`). [Evidence](evidence/ENGINE-UPDATES-20261209-DIFFUSION.md)

## Full project audit remediation and NVMe cleanup — December 9, 2026

At the owner's request ("fix all three", "switch to latest", "clean up", "auto delete non active retire models"), remediated all three phases of the full project audit: fixed `scripts/router_client.py` (accepting internal `route` IDs alongside shared API names), fixed `tests/test_idle_policy.py` (`_clear_prompt_caches`), added `config/tela-runtime.json` weight claiming to `scripts/weights_tracker.py` (44.8 GB of active Tela weights no longer misflagged as unused), made `update_policy.compare_short()` fail closed on invalid `cached_tokens`, hardened supervisors and guards (consistent latch writes, single timed `nvidia-smi` calls, `SIGKILL` escalation, `flash-next-strata` binary/profile SHA-256 verification, `GPU-LOCK` TOCTOU and failed-unit leak fixes, native `'unloaded'` idle teardown, `sync_public.py` live-key and external SATA mount-path checks), switched all five release-tracked engines in `config/daily-update.json` to `"channel": "latest"` and moved frozen `deepseek-unsloth-strata` to `pinned_profiles`, introduced the unified transacted hands-on update CLI (`scripts/engine_update.py`) with feed-driven Strata staging and fixed HyperQwen trampoline rewriting, retired 17 dead scripts/configs/patches, reconciled docs and added four operational runbooks, codified auto-deletion of non-active retired model weights, and pruned older `data/` pre-images and retired `runtimes/` trees down to 1-version rollback per active engine (reclaiming 97 GiB on NVMe: 85% → 75%). [Evidence](evidence/PROJECT-AUDIT-REMEDIATION-20261209.md)

## Daily engine run — December 9, 2026

The server was off from December 8 until the afternoon of December 9. Maya v1.2.9 (`5353726`; 1.2.6 to 1.2.9 are Qwen4 engine work) was staged in isolation, swapped with pre-images, and all three Maya entries passed the short DSH check at the same speed. Promoted ([evidence](evidence/ENGINE-UPDATES-20261209-DAILY.md)).

## Daily engine run — December 7, 2026

Only Maya had a new upstream revision: v1.2.5 (`0131599`). 1.2.2 to 1.2.4 speed up the separate Qwen4 engine; 1.2.5 adds Qwen4 refusal ablation and small fixes for DeepSeek, Hy4 and the server. Staged in isolation, swapped with pre-images, and all three Maya entries passed the short DSH check at the same speed (`glm-maya` 14.2 against 14.2 tok/s, `deepseek-maya` 8.4 against 8.5, `hy4-flash-maya` 17.0 against 20.8 (the before-run measured its prompt route; first token 40.6 against 191.0 s)). Promoted ([evidence](evidence/ENGINE-UPDATES-20261207-MAYA-125.md)).

## Qwen4-35B-A3B moved to Strata 0.2.28 + PR #7797 with the DFlash2 drafter (December 7, 2026)

Owner: "switch both". `qwen4-35b-strata` now runs a source build of Strata main `f60fcb3` (v0.2.28 merged) with pull request #7797 from `runtimes/strata-qwen4-df2-f60fcb3` and the DFlash2 drafter (`RadixArk/Qwen4-35B-A3B-Dflash2`, Q8 pack, block-input tap) instead of the MTP layer; same weights, context, cards and K/V. Side test, same prompts, medians of 3: chat 212 against 197 tok/s, agent 381 against 321, 4K prefill 4,305 against 2,947, 16K prefill 7,261 against 4,907; 8,308 experts in VRAM (7,476). Strict DSH check passed; prompt read 3,792 tok/s (2,734), first token 1.62 s (2.17), decode 132.1 tok/s on the short tool call (153.0). Seppia 0.5.0 (one GPU only) was 39-46% slower to generate on the 3080 Ti alone. Still pinned; the 0.2.27 release stays for rollback. [Evidence](evidence/QWEN4-STRATA-DFLASH2-20261207.md)

## Tela MiniMax H3 desktop entry — December 7, 2026

At the owner's request ("add the Tela entry"), Tela became a maintained desktop entry: launcher "Tela MiniMax H3", `scripts/tela_run.py` and `scripts/tela_worker.py`, and `config/tela-runtime.json`. It runs `tela serve` on the RTX 3080 Ti under the ComfyUI guards and GPU-LOCK. Its host-RAM streaming is an owner-approved exception for this entry only. The trial weights moved to `models/tela-h3` (SATA), and ffmpeg is pinned under `runtimes/tela`. Tela is tracked as a monitored engine. The short validation through the entry's coordinator passed, with outputs byte-identical to the trial's. The trial samples joined the public sample set ([evidence](evidence/TELA-H3-ENTRY-20261207.md)).

## Tela trial for MiniMax H3 — December 7, 2026

At the owner's request (test plan approved December 7), the Tela engine v0.5.1 was tried for MiniMax H3 on the RTX 3080 Ti only. It ran under the ComfyUI guards plus the approved host-RAM streaming exception. Image renders at 1024² and 2048², FL2VA text-to-video with audio (512x288, 39 frames, 8-step turbo LoRA) and the `tela serve` API with `/free` and unload all passed. No guard trip, swap or leftover process. Against the ComfyUI `minimax-h3-image` entry, DiT sampling was 2.19 against 6.1 s at 1024² and 6.64 against 13.5 s at 2048². Trial only: nothing in production changed ([evidence](evidence/TELA-H3-TRIAL-20261207.md)).

## Daily engine run — December 6, 2026

Only Maya had a new upstream revision: v1.2.1 (`6c46c34`), which with 1.2.0 adds and speeds up a separate Qwen4 engine; the release notes say nothing changes for the other models. Staged in isolation, swapped with pre-images, and all three Maya entries passed the short DSH check (`deepseek-maya` generation 7.9 against 8.4 tok/s, a warning; `hy4-flash-maya` 16.3 against a measuring before-run). Promoted ([evidence](evidence/ENGINE-UPDATES-20261206-MAYA-121.md)).

## Kolibri 1.1 retired — December 5, 2026

At the owner's request ("retire Kolibri 1.1 and Ripple-65B from both server") `kolibri-llamacpp` was retired: registry entry, pinned llama.cpp runtime, the shared llama.cpp worker and its guards, launcher, DSH listing and tests removed; saved selections move to `qwen27b-hyperqwen`; `benchmarks/shared` drops Kolibri 1.1 and the AMD-only Ripple-65B. Weights and the PR build were deleted later that day at the owner's request (about 51 GB freed on SATA). The router rejects the old names; the validation test passed on `inkling-strata` after a stale active-model state from the restart was cleared ([evidence](evidence/KOLIBRI-RETIRED-20261205.md)).

## Daily engine run — December 5, 2026

Strata 0.2.28 (control 0.1.75.0; engines unchanged) promoted at the same speed. HyperQwen `ecec722` moved to vLLM 0.34.0, which no longer accepts the profile's `VLLM_MARLIN_INPUT_DTYPE` (int8 activations now go through Humming); it did not load and was rolled back to `cb84f44`. [Evidence](evidence/ENGINE-UPDATES-20261205-DAILY.md)

## Qwen4-35B-A3B moved to the Strata 0.2.27 release (December 4, 2026)

Owner: "yes, update both". `qwen4-35b-strata` now runs the signed q4_lite CUDA 13 shape engine 0.1.74 and release control 0.1.74.4 from `runtimes/strata-manual/0.2.27-qwen4-20261204`, with the same weights, flags and MTP drafter. Strict DSH check passed; prompt read 2,734 tok/s (2,509), first token 2.17 s (2.40), decode 153.0 tok/s (139.5). Still pinned; the PR build stays for rollback. [Evidence](evidence/QWEN4-STRATA-0227-20261204.md)

## Qwen4-35B-A3B on the Strata PR #7774 build added (December 4, 2026)

At the owner's request the morning's trial setup became the router entry `qwen4-35b-strata`: Unsloth UD-IQ4_XS with the MTP drafter, served by the Strata pull request 7774 build (`ac85058`, engine 0.1.73, CUDA 13 sm_86, `q4_lite` geometry) and its own control with the managed idle adapter, both cards with automatic layer split, MTP spec 2, int8 K/V, 131,072 context, weights on NVMe (56.79 GB). Every weight, converted file, engine file and tokenizer file is pinned in `config/qwen4-35b-strata-runtime.json`; the entry is pinned outside the signed Strata updates. It is an NVIDIA-only extra route in `benchmarks/shared/models.json`. Router validation: 2,509 tok/s prompt reading on 5,724 tokens, first token 2.40 s, 139.5 tok/s generation, tool call and follow-up, owned unload. [Evidence](evidence/QWEN4-35B-A3B-STRATA-ENTRY-20261204.md)

## Two test types on both servers (December 4, 2026)

The owner set two kinds of test for both servers: a validation test that finishes in minutes and shows a model really works in the harness, and a longer quality test for ranking that runs only when the owner asks. The validation test is the existing shared engine-update check (the short DSH read-tool round trip with owned unload, then gBench's six template and tool cases), renamed in `benchmarks/shared/`; it runs after every engine update, new model, new weights or route setting change. The short tool-use test no longer runs automatically for new models and new weights (the November 22 rule); it, the mix test and the 390-item test run on request.

## Daily engine run — December 4, 2026

Owner: engines to the latest version on both servers every day, validation test only. Strata 0.2.25 (control and Inkling engine 0.1.73; Hy4 engine unchanged; Flash-Next keeps Qwen engine 0.1.65), Maya 1.1.94 and HyperQwen `cb84f44` (environment rebuilt) promoted at the same speed. [Evidence](evidence/ENGINE-UPDATES-20261204-DAILY.md)

## Strata 0.2.24 installed by hand — December 2, 2026

At the owner's request. Strata control 0.1.72 and `strata-inkling` 0.1.72 promoted at the same speed. The release's Hy4 work is a new Hy4-Flash GGUF path for other weights; the `.strata` Hy4 engine 0.1.67 is unchanged, so `hy4-flash-strata` only moves to the new control. `flash-next-strata` keeps Qwen engine 0.1.65 (0.1.72 was 17-21% slower). [Evidence](evidence/ENGINE-UPDATES-20261202-STRATA-0224.md)

## Maya 1.1.89 installed by hand — December 1, 2026

At the owner's request. Maya 1.1.89 promoted for `glm-maya`, `deepseek-maya` and `hy4-flash-maya` at the same speed; both local patches applied with offsets only; gBench 6/6 on every entry. Every other engine was current or pinned. [Maya](evidence/ENGINE-UPDATES-20261201-MAYA-1189.md)

## Strata 0.2.23 and Maya 1.1.86 installed by hand — November 30, 2026

At the owner's request. Strata control 0.1.70 and `strata-inkling` 0.1.71 promoted at the same speed; the release has no new Linux Qwen or Hy4 engine, so `flash-next-strata` keeps Qwen engine 0.1.65 and `hy4-flash-strata` engine 0.1.67. Maya 1.1.86 promoted for all three entries at the same speed; both local patches applied with offsets only. The gBench check now uses the shared API names (it had stopped before any case on five routes since November 26). gBench 6/6 on every entry. [Strata](evidence/ENGINE-UPDATES-20261130-STRATA-0223.md) · [Maya](evidence/ENGINE-UPDATES-20261130-MAYA-1186.md)

## ComfyUI 0.46.0 installed — November 26, 2026

At the owner's request ComfyUI moved from 0.45.0 to 0.46.0 in both the image and video trees after a review of the upstream diff (no model, sampler or quantization code the entries use changed; the bundled web page, template and docs packages moved). Seven image and video checks pass at the same speed with byte-identical images and Wan clips; a repeat run on 0.45.0 showed the LTX and Raylight clips vary between runs on the old version too, which answers the LTX question from the 0.45.0 install. [evidence](evidence/ENGINE-UPDATES-20261126-COMFYUI-046.md).

## Mix quality test built and run live — November 26, 2026

At the owner's request the council built a broad short test (36 items in six categories, 15 and 30 minute limits) and it ran live on all ten routes. All finished inside their limits; scores 85.6-97.2 with no pair separated, because 24 of the 36 items are right on every route. The reasoning scorer was amended after the first run to accept a right letter followed by its option text, or the option text alone (8 answers rescored). The ranking stays on the short tool-use test. [QUALITY-MIX-TEST-PLAN.md](QUALITY-MIX-TEST-PLAN.md) · [results](evidence/MIX-TEST-LIVE-20261126.md)

## Strata 0.2.22 and Maya 1.1.81 installed by hand — November 26, 2026

Started November 25 and finished after the owner rebooted into kernel 7.0.0-44, which an unattended Ubuntu update had installed. Strata control 0.1.69 and `strata-inkling` 0.1.69 promoted at the same speed; `flash-next-strata` stays on Qwen engine 0.1.65 (0.1.69 generated 13-17% slower on two runs). Maya 1.1.81 promoted for all three entries; `hy4-flash-maya` generated 13.4 against 16.1 tok/s on one run (warning). gBench 6/6 on every gated run. [Strata](evidence/ENGINE-UPDATES-20261126-STRATA-0222.md) · [Maya](evidence/ENGINE-UPDATES-20261126-MAYA-1181.md)

## Shared API model names with the AMD server — November 26, 2026

The owner asked for the router names seen through the API to match the AMD server. `network/router.py` now reads `api_names` from `benchmarks/shared/models.json`: `/v1/models` lists the shared names with the registry id in `route`, requests take either name, and the response carries the name the client sent. The registry ids are unchanged everywhere else. Nothing ran on the GPUs.

## Shared models and benchmarks with the AMD server — November 26, 2026

The owner asked for both servers to run the same models and benchmarks (different weights are fine). `benchmarks/shared/` now holds the shared model set, the benchmark definitions (short tool-use ranking, engine-update check with the six gBench cases, speed report fields) and a read-only checker, byte-identical in both repos. This server's frozen short-test item list was copied read-only from the harness into it; the AMD server, which had drawn 55 other items, now uses it. Seven models match; `hy4-flash-maya` (here) and `ripple-65b-vllm` (AMD) stay as server-specific extra routes. Nothing ran on the GPUs.

## Retired IQ4_XS and Inkling GGUF weights deleted — November 25, 2026

At the owner's request the unused weights of the two routes retired on November 24 were deleted: the Flash-Next UD-IQ4_XS-v31 checkpoint and Strata pack (95.2 GB, NVMe) and the Inkling 2 Mini UD-Q4_K_M GGUF and projector (17.25 GB, SATA). No enabled route used them. [STORAGE-POLICY.md](STORAGE-POLICY.md)

## Short tool-use test rerun on every enabled route — November 25, 2026

At the owner's request all ten enabled routes ran the short tool-use test live through the router, one at a time, and the ranking now uses these runs. deepseek-maya 70.3, qwen27b-sglang 67.2, hy4-flash-strata 58.5, glm-maya 49.3, inkling-strata 47.5, kolibri-llamacpp 41.8, flash-next-strata 40.6. [SHORT-TEST-RERUN-20261124.md](evidence/SHORT-TEST-RERUN-20261124.md)

## Short tool-use test becomes the quality ranking — November 24, 2026

Owner's decision: one ranking standard. Models are ranked by the short tool-use test on the same 49 items with 95% intervals; the 390-item test is archived. `hy4-flash-maya` moves from 43.3 (55-item scale) to 45.6 on the common items. [WEBSITE-SUMMARY.md](WEBSITE-SUMMARY.md)

## Maya 1.1.78 installed by hand — November 24, 2026

All three Maya entries moved from 1.1.74 to 1.1.78 (DeepSeek empty-turn fix, GLM mapping release, stop during load). GLM and DeepSeek pass at the same speed. `hy4-flash-maya` passed on a re-run after its first start failed the owned unload; every start now spends 5-7 minutes on a prompt-route measurement. The qualification patch was regenerated for upstream's `MAYA_*` names. Committed, push held for the owner. [ENGINE-UPDATES-20261124-MAYA-1178.md](evidence/ENGINE-UPDATES-20261124-MAYA-1178.md)

## Strata 0.2.21 installed by hand — November 24, 2026

Control 0.1.67 for every Strata entry; `inkling-strata` and `hy4-flash-strata` moved to their 0.1.67 engines and pass (Inkling reads prompts 8% faster). `flash-next-strata` stays on Qwen engine 0.1.65: 0.1.67 generated 11-12% slower on two runs. gBench 6/6 on every run. [ENGINE-UPDATES-20261124-STRATA-0221.md](evidence/ENGINE-UPDATES-20261124-STRATA-0221.md)

## Kolibri 1.1 router entry — November 24, 2026

`kolibri-llamacpp` added at the owner's request on the trial's llama.cpp pull-request build and settings, engine pinned until the merge. Router checks pass (tool call and follow-up, gBench 6/6, owned unload); short tool-use test 41.8 from the trial. [KOLIBRI-1.1-ROUTER-ENTRY-20261124.md](evidence/KOLIBRI-1.1-ROUTER-ENTRY-20261124.md)

## Kolibri 1.1 Q5_K_M trial on llama.cpp — November 24, 2026

Aleph Alpha's Kolibri 1.1 in Q5_K_M ran on a llama.cpp build from pull request 32891 across both cards with 131,072 context: 44 tok/s generation on short prompts, 11 tok/s at 111K, about 1,100 tok/s prompt reading, recall correct to 119K, tool calls pass. Short tool-use test 41.8 (thinking off). No router entry. [KOLIBRI-1.1-TRIAL-20261124.md](evidence/KOLIBRI-1.1-TRIAL-20261124.md)

## Flash-Next UD-IQ4_XS entry retired — November 24, 2026

`flash-next-iq4xs-strata` retired at the owner's request; `flash-next-strata` (IQ3_XXS) is the only Flash-Next entry. Weights kept on NVMe as unused. [FLASH-NEXT-IQ4XS-RETIRED-20261124.md](evidence/FLASH-NEXT-IQ4XS-RETIRED-20261124.md)

## Inkling 2 Mini on Strata replaces the llama.cpp entry — November 24, 2026

`inkling-strata` added back on both cards with 131,072 context on `strata-inkling` 0.1.66; `inkling-llamacpp` retired, its weights kept on disk. Router checks pass (1,989 tok/s prompt reading, 66 tok/s generation, gBench 6/6); short tool-use test 59.3. [INKLING2-MINI-STRATA-ENTRY-20261124.md](evidence/INKLING2-MINI-STRATA-ENTRY-20261124.md)

## gBench chat-template check added to engine updates — November 23, 2026

The six chat-template and tool-call cases of gBench 0.5.0.post1's Golden Set run after the short DSH check on every engine update, with the model warmed first and a 120 s limit. All 10 entries pass 6/6 at baseline (3.3-43.2 s). [GBENCH-TEMPLATE-CHECK-20261123.md](evidence/GBENCH-TEMPLATE-CHECK-20261123.md)

## Strata 0.2.20; Inkling 2 Mini holds 128K on both cards — November 23, 2026

Control 0.1.66 and `strata-hy4` 0.1.66 promoted. Qwen engine 0.1.66 failed `flash-next-iq4xs-strata` (`verify: layer 0 never rang`) and slowed `flash-next-strata` 12-14%, so both Flash-Next presets keep engine 0.1.65 under control 0.1.66. On the new `strata-inkling` 0.1.66 Inkling 2 Mini SQ-10 runs on both cards with a layer split (no P2P needed): web-client-shaped requests with 25 tools pass at 16K-64K, and 60K/120K-token recalls pass at 128K, at 55-71 tok/s. [ENGINE-UPDATES-20261123-STRATA-0220.md](evidence/ENGINE-UPDATES-20261123-STRATA-0220.md)

## Bolt IQ2 router entry retired — November 23, 2026

At the owner's request `bolt-llamacpp` was retired on November 23, 2026. Its 22.0 GB IQ2 GGUF (`models/engine-tests/bolt-iq2`, SATA) was deleted the same day at the owner's request. Saved DSH selections move to the default plain model. The Inkling SQ-10 Strata weights (11.1 GB, NVMe) left by the dropped `inkling-strata` entry were deleted the same day.

## Hy4 Maya-L entry added, Inkling SQ-10 entry dropped — November 22-23, 2026

At the owner's request the catalog now includes Hy4 Maya-L on Maya at 128K. Through the router on November 23 it loaded in 6.4-14.4 minutes, made the tool call and follow-up of the short DSH check, and unloaded. The first check was stopped by the memory-pressure guard at the shared 87.77 GiB soft cap; at the owner's choice this entry alone now runs with the soft cap at its 89.77 GiB hard limit, and the check passed (generation 13.1 tok/s, the 5.5K-token first prompt read at 23 tok/s, memory peak 86.5 GiB, swap peak 0.7 GiB). An Inkling SQ-10 entry on Strata was added and then dropped at the owner's choice: through the router it works at 8K (65-76 tok/s, tool calls pass), but the web client keeps 4,096 tokens free beyond its own ~7K-token prompt and sent a 1-token output limit; it needs about 11.5K of context and the 12 GB card holds 8K at most. Its SQ-10 and Vision weights (11.1 GB) were deleted at the owner's request on November 23.

## llama.cpp b12631, Maya 1.1.74 and Strata 0.2.19 installed — November 22, 2026

Second daily update run of the day. llama.cpp `b12631` for `bolt-llamacpp`, Maya 1.1.74 for `glm-maya` and `deepseek-maya`, and Strata 0.2.19 (control and engine 0.1.65) for both Flash-Next entries; all 16 short DSH checks pass. Speeds are unchanged except `flash-next-strata` (generation about 4% up) and `flash-next-iq4xs-strata` (5% down on one run, a warning). GLM keeps 224 MiB more VRAM free per card after upstream's fix for issue 1026. Hy4 keeps its engine 0.1.64, since the release has no newer CUDA 13 Hy4 package. [ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md](evidence/ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md)

## Hy4-Flash router entry — November 22, 2026

Added `hy4-flash-strata` with 32K context, the signed Hy4 engine and Engram reads from NVMe. The [SQ-96 trial](evidence/HY4-FLASH-SQ96-TRIAL-20261122.md) covers text, pictures and tool use on GPU 0. Router load (26 s), the short DSH check (211 tok/s prompt reading, 27 tok/s generation) and an owned unload passed on November 22.

## Maya 1.1.73 installed — November 22, 2026

Daily update run. Only Maya had a new release. Installed for `glm-maya` and `deepseek-maya`; both pass the short DSH check at the same speed. The DeepSeek file-cache patch was re-anchored for the new source (`maya-ds4-file-cache-target-v1173.patch`). DeepSeek keeps 192 MiB more VRAM free per card after upstream's fix for issue 1026. [ENGINE-UPDATES-20261122-MAYA-1173.md](evidence/ENGINE-UPDATES-20261122-MAYA-1173.md)

## November 22, 2026 — Inkling router entry

Added `inkling-llamacpp` for the 26B UD-Q4_K_M model and picture projector. It uses the hand-updated Unsloth build at 32K context. Router load, the short check and an owned unload passed on November 22; the short tool-use test was cut by its 15-minute limit (32 of 40 single-turn items correct, 1 of 9 episodes reached).

## Current-state change list, November 7-13, 2026 (moved here November 22, 2026)

The short entries below stood under "Recent changes" in `CURRENT-STATE.md`. They are out of date order with the sections around them.

- **Nov 13:** `bolt-llamacpp` re-scored on llama.cpp 1.0.0: 52.1% macro against 53.9% on 0.9.0 (difference −2.3 to +6.1 points, not separated). The ranking table still shows the 0.9.0 run. [QUALITY-BENCHMARK-20261111.md](evidence/QUALITY-BENCHMARK-20261111.md)
- **Nov 13:** Maya 1.1.61 installed by hand. `deepseek-maya` passes; `glm-maya` failed its first short check after the install (it answered without calling the tool) and passed three repeats, recorded as a warning. [ENGINE-UPDATES-20261113-MAYA-1161.md](evidence/ENGINE-UPDATES-20261113-MAYA-1161.md)
- **Nov 13:** llama.cpp 1.0.0 installed by hand for `bolt-llamacpp` (from 0.9.0). The short check passes; prompt reading rose from 501.5 to 673 tok/s on two runs and generation is unchanged. No launcher flag changed. [ENGINE-UPDATES-20261113-LLAMACPP-100.md](evidence/ENGINE-UPDATES-20261113-LLAMACPP-100.md)
- **Nov 12:** `deepseek-maya` added to the quality benchmark: 72.4% macro against 73.0% for the same checkpoint on Strata (difference −5.2 to +4.0 points, not separated). All seven text entries are now measured. [QUALITY-BENCHMARK-20261111.md](evidence/QUALITY-BENCHMARK-20261111.md)
- **Nov 12:** Ubuntu installed kernel 7.0.0-43 by itself at 06:52; the GPU unlock check read "pending reboot verification" until the owner rebooted at 13:09, after which it read VERIFIED again. No GPU work was started in between.
- **Nov 12:** `qwen27b-sglang` added to the quality benchmark: 68.1% macro against 68.0% for the same checkpoint on HyperQwen (difference −6.4 to +6.3 points, not separated). [QUALITY-BENCHMARK-20261111.md](evidence/QUALITY-BENCHMARK-20261111.md)
- **Nov 11-12:** Maya 1.1.60 and ComfyUI 0.45.0 installed by hand at the owner's request. Both Maya profiles and six ComfyUI image and video checks pass at the same speed as before; the midday `glm-maya` slowdown on 1.1.59 did not repeat. Two new cloud sign-in options in the ComfyUI page are switched off in the launcher. [ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md](evidence/ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md)
- **Nov 11:** Maya 1.1.59 installed by hand (released the same day as the 1.1.58 install). Both Maya profiles pass the short check; `glm-maya` generation measured 13.2 and 12.3 tok/s against 14.4 on 1.1.58, a warning under the promotion rule. [ENGINE-UPDATES-20261111-MAYA-1159.md](evidence/ENGINE-UPDATES-20261111-MAYA-1159.md)
- **Nov 11:** repository audit: stale docs and registry notes corrected, a unit test stopped writing into the live router folder, the updater installer no longer enables the retired timer. Nothing served changed; removals are left for the owner. [REPO-AUDIT-20261111.md](evidence/REPO-AUDIT-20261111.md)
- **Nov 11:** Maya 1.1.58 installed by hand; both Maya profiles pass the short check at the same speed as 1.1.57. HyperQwen pin moved to `3d6c954` with no rebuild (nothing installed changed). [ENGINE-UPDATES-20261111.md](evidence/ENGINE-UPDATES-20261111.md)
- **Nov 11:** first measured quality ranking of the text entries: DeepSeek on Strata 73.0%, Qwen 27B on HyperQwen 68.0%, Flash-Next 62.0%, GLM 57.2%, Bolt 53.9% (macro over MMLU-Pro, AIME 2025, LiveCodeBench and BFCL subsets). [QUALITY-BENCHMARK-20261111.md](evidence/QUALITY-BENCHMARK-20261111.md)
- **Nov 10:** launch tuning adopted: Maya GLM checkpoint interval 65,536 (cold 37K-token prompt 38.3 s → 30.7 s to first token) and Flash-Next Strata direct table reads (load about 10 s faster, 26.8 GiB of RAM freed). [LAUNCH-TUNING-20261110.md](evidence/LAUNCH-TUNING-20261110.md)
- **Nov 9:** nightly updater retired (timer disabled); engine updates are now installed by hand with a short DSH check before and after ([runbook](ENGINE-UPDATE-RUNBOOK.md)). Installed the same day: Strata 0.2.13, HyperQwen `9268d8d` (vLLM 0.33.0), Maya 1.1.57, all at parity. [ENGINE-UPDATES-HANDS-ON-20261109.md](evidence/ENGINE-UPDATES-HANDS-ON-20261109.md). That evening HyperQwen was updated again to `80cf059` (still vLLM 0.33.0), also at parity. [ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md](evidence/ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md)
- **Nov 9:** the updater treats held pushes (someone else's unpushed commits or edits) as warnings, exit 0, instead of failures; 3 held runs in a row fail the unit. See `last_deferral` in `data/daily-update/state.json`.
- **Nov 9:** GPU peer access stays off by design: the 3080 Ti and 3080 run on the board's CPU PCIe x8/x8 bifurcation with the stock driver and no P2P. Launchers now remove `GGML_CUDA_P2P` instead of setting it to `0`, because ggml/llama.cpp treated any value, including `0`, as on. NCCL stays host-staged (`NCCL_P2P_DISABLE=1`).
- **Nov 8:** unused-weights tracker added (`scripts/weights_tracker.py`, report in `data/weights-tracker/`). NVMe 52% used (464 GB free), SATA 22% (784 GB free); 6.9 GB of unused weights, all on NVMe (build fixtures and the DeepSeek vision tower); nothing deleted. [STORAGE-STATUS-20261108.md](evidence/STORAGE-STATUS-20261108.md)
- **Nov 8:** docs reorganized: dated evidence moved to `docs/evidence/` (topic index in [README.md](README.md)); `network/README.md` and [MAINTAINED-PROFILES.md](MAINTAINED-PROFILES.md) rewritten as short reference pages, old logs archived.
- **Nov 8:** Strata 0.2.12 (`146df3c`, engine 0.1.58) promoted by a manual updater run after the owner cleared its old-gate rejection; Flash-Next ~+26% decode on the short check, DeepSeek unchanged; K=29 split kept. [DAILY-ENGINE-UPDATES.md](DAILY-ENGINE-UPDATES.md)
- **Nov 8:** repo cleanup: this file, `AGENTS.md` and `README.md` rewritten short; the old logs moved to [HISTORY.md](HISTORY.md); dead IQ1_S code removed.
- **Nov 8:** Flash-Next IQ1_M retired and deleted (69.6 GB); tied IQ3_XXS on quality and speed. Maya's PLE parity build now reads its table from IQ3_XXS shard 2. [FLASH-IQ1M-RETIREMENT-20261108.md](evidence/FLASH-IQ1M-RETIREMENT-20261108.md)
- **Nov 7:** update gate changed to "promote unless it breaks". [DAILY-ENGINE-UPDATE-POLICY.md](DAILY-ENGINE-UPDATE-POLICY.md)
- **Nov 7:** Flash-Next hand-set layer split K=29 with stage trim (~+13% decode, ~+20% long-prompt prefill). [STRATA-LAYER-SPLIT-20261107.md](evidence/STRATA-LAYER-SPLIT-20261107.md)
- **Nov 7:** Bolt 8 GiB RAM prompt cache. [BOLT-PROMPT-CACHE-20261107.md](evidence/BOLT-PROMPT-CACHE-20261107.md)

## Maya 1.1.70 and Strata 0.2.17 installed — November 21, 2026

Scheduled daily check. Maya 1.1.70 (mostly a new model that is not installed here, plus DeepSeek fixes) was installed for `glm-maya` and `deepseek-maya`; both pass at the same speed and the local patches applied unchanged. Strata 0.2.17 was installed for both Flash-Next entries: control and engine 0.1.63, the first engine change since 0.2.14. All checks pass and prompt reading is 9% faster. One warning: `flash-next-strata` generation fell from 81-85 to 64.5-67.5 tok/s, in line with upstream turning the route tail skip off by default. `deepseek-unsloth-strata` stays frozen at 0.2.13. ComfyUI `v0.46.0` is out and stays pinned. [evidence](evidence/ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md).

## Maya 1.1.67 installed — November 18, 2026

Scheduled daily check. Only Maya had a new release (1.1.66 and 1.1.67). Installed for `glm-maya` and `deepseek-maya`; both pass the short DSH check at the same speed, and the two local patches from 1.1.65 applied unchanged. The release fixes GLM computing an expert with another expert's weights when experts sit in RAM, which applies here. One warning: `deepseek-maya` prompt reading measured 6-8.5% lower on two runs and 12% higher on a third. [evidence](evidence/ENGINE-UPDATES-20261118-MAYA-1167.md).

## Strata 0.2.15 installed — November 16, 2026

Daily update. Only Strata had a new release; it changes the control package only (0.1.61), the engine stays 0.1.60. Installed for `flash-next-strata` with the same speed before and after; five idle-server runs (80.2-85.3 tok/s) close the question left open on November 15 about Flash-Next generation speed. Two server fixes come with it: boolean tool arguments, and clean refusal of requests during shutdown. [evidence](evidence/ENGINE-UPDATES-20261116-STRATA-0215.md).

## All generation samples kept in the repo — November 16, 2026

At the owner's request every generated image and clip goes into `assets/samples/comfy/`, not only one selected sample per model and size. Added: the nine MiniMax H3 images of November 15, and the remaining outputs of the November 4-5 runs and later repeats (4 images, 22 clips; 17 further clips have the same decoded content as a kept one and were not duplicated). Metadata removed, content unchanged. The rule is in `AGENTS.md`.

## MiniMax H3 Image added — November 15, 2026

At the owner's request, after council research into the quantization. Denoiser `MiniMax-H3-Image-AD-Q3_K.gguf` (8.73 GB) fully on the 3080 Ti, VAE on the 3080, and the official int8 text encoder (27.14 GB) in system RAM, streamed through the 3080: no published encoder fits a 10 GB card, and the owner approved this exception for the one model. 1024², 2048² and 4096² pass; the two existing image models give byte-identical images. [evidence](evidence/MINIMAX-H3-IMAGE-20261115.md).

## Maya 1.1.65 and Strata 0.2.14 installed — November 15, 2026

Daily update at the owner's request, with a review of the upstream fixes and speed changes first (the owner asked for that review before every update from now on). Maya 1.1.65 needed both local patches refreshed and passes on both profiles at the same speed. Strata 0.2.14 was installed for `flash-next-strata` (prompt reading 4-5% faster, generation 79-84 tok/s against 87, a warning). Strata 0.2.14 no longer runs DeepSeek, so `deepseek-unsloth-strata` was left on its 0.2.13 runtime and is frozen there. [evidence](evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md).

## Quality benchmark: Bolt re-run on llama.cpp 1.0.0 — November 13, 2026

At the owner's request `bolt-llamacpp` ran the 390-item benchmark again on llama.cpp 1.0.0. It scored 52.1% macro against 53.9% on 0.9.0; the difference is not separated and no single benchmark separates. Nothing in the serving setup changed. [evidence](evidence/QUALITY-BENCHMARK-20261111.md).

## Maya 1.1.61 installed — November 13, 2026

At the owner's request, after the llama.cpp install. Built in isolation and installed with pre-images. `deepseek-maya` passes the short DSH check; `glm-maya` failed the first check after the install by answering without calling the tool, then passed three repeats, so 1.1.61 stays with a warning. [evidence](evidence/ENGINE-UPDATES-20261113-MAYA-1161.md).

## llama.cpp 1.0.0 installed — November 13, 2026

The owner pointed at the 1.0.0 release. It was reviewed against the Bolt launcher, built in isolation and installed with pre-images and a rollback script. `bolt-llamacpp` passes the short DSH check; prompt reading is 34% faster on two runs and generation is unchanged. No launcher flag changed. [evidence](evidence/ENGINE-UPDATES-20261113-LLAMACPP-100.md).

## Quality benchmark: DeepSeek on Maya added — November 12, 2026

At the owner's request `deepseek-maya` ran the same 390-item benchmark, after the owner rebooted the server onto kernel 7.0.0-43 so the GPU unlock check read VERIFIED again. It scored 72.4% macro, the same as the Strata entry on the same checkpoint (73.0%; not separated). All seven text entries are now measured. Nothing in the serving setup changed. [evidence](evidence/QUALITY-BENCHMARK-20261111.md).

## Quality benchmark: Qwen 27B on SGLang added — November 12, 2026

At the owner's request `qwen27b-sglang` ran the same 390-item benchmark as the other text entries. It scored 68.1% macro, the same as the HyperQwen entry on the same checkpoint (68.0%; not separated). The evidence doc and result file now cover six entries; `deepseek-maya` is still not measured. Nothing in the serving setup changed. [evidence](evidence/QUALITY-BENCHMARK-20261111.md).

## Maya 1.1.60 and ComfyUI 0.45.0 installed — November 12, 2026

Both at the owner's request. Maya 1.1.60 was built in isolation and installed with pre-images; both Maya profiles pass the short DSH check at the same speed. ComfyUI moved from 0.44.0 to 0.45.0 in both the image and video trees after a review of the upstream diff, with `comfy-kitchen` 0.2.41; six image and video checks pass at the same speed, and two new cloud sign-in options in its page are switched off in the launcher. [evidence](evidence/ENGINE-UPDATES-20261112-MAYA-1160-COMFYUI-045.md).

## Maya 1.1.59 installed — November 11, 2026

Second hands-on update of the day; upstream released 1.1.59 hours after 1.1.58. Built in isolation, installed with pre-images and a rollback script. Both Maya profiles pass the short DSH check. `glm-maya` generation measured 13.2 and 12.3 tok/s against 14.4 on 1.1.58, which is a warning under the promotion rule, not a break; `deepseek-maya` is unchanged. Upstream now reads its settings as `MAYA_X` (an old `STRATA_X` still counts); the launcher already used the `MAYA_` names. [evidence](evidence/ENGINE-UPDATES-20261111-MAYA-1159.md).

## Maya 1.1.58 installed; HyperQwen pin moved — November 11, 2026

Daily hands-on update. Maya 1.1.58 was built in isolation, installed with pre-images and a rollback script, and both Maya profiles pass the short DSH check at the same speed as 1.1.57. HyperQwen's 13 new upstream commits change nothing this server installs, so its pin moved to `3d6c954` without a rebuild. ComfyUI `v0.45.0` is available and stays pinned. [evidence](evidence/ENGINE-UPDATES-20261111.md).

## Unused files and the retired `deepseek-strata` id removed — November 11, 2026

Follow-up to the repository audit, approved by the owner. Eight one-off scripts, four patches that nothing referenced and one trial config were removed, along with the unreachable `deepseek-strata` branches in the MoE launcher, the updater builders and the swap guard. No served profile, limit or setting changed. [evidence](evidence/REPO-AUDIT-20261111.md).

## Repository audit and cleanup — November 11, 2026

The whole repository was audited (85 findings, 80 confirmed on a second check). Fixed: stale reference docs and registry notes, a unit test that wrote a made-up worker record into the live router folder, the updater installer that would have re-enabled the retired nightly timer, a Strata path pinned to control 0.1.51, a benchmark ordering list missing two entries, unused imports, and ignore rules. No model, engine, launch setting or guard value changed and nothing was deleted. Unused files, the retired `deepseek-strata` branches, export-check changes and disk cleanup are listed for the owner. [evidence](evidence/REPO-AUDIT-20261111.md).

## Quality benchmark: first measured ranking — November 11, 2026

A local benchmark built from public test sets (MMLU-Pro, AIME 2025, LiveCodeBench, BFCL) ran on five text entries on November 10–11, 390 items each, thinking off as served. Macro score: DeepSeek on Strata 73.0%, Qwen 27B on HyperQwen 68.0%, Flash-Next 62.0%, GLM 57.2%, Bolt 53.9%; adjacent ranks are not statistically separated. Nothing in the serving setup changed. [evidence](evidence/QUALITY-BENCHMARK-20261111.md).

## Launch tuning: Maya GLM checkpoint interval, Strata direct table reads — November 10, 2026

Two settings from forum posts were tested by hand and adopted on the owner's instruction. `glm-maya` now runs with `MAYA_GLM_CKPT_EVERY=65536`: a cold 37K-token prompt reaches its first token in 30.7 s instead of 38.3 s, and prompts under 16K tokens are unchanged. `flash-next-strata` now runs with `--ple-io direct`: it loads about 10 s faster and no longer holds the 26.8 GiB table in RAM, with prefill 1% slower and decode within noise. Both passed the short DSH check. [evidence](evidence/LAUNCH-TUNING-20261110.md).

## HyperQwen `80cf059` — November 9, 2026 (evening)

Upstream HyperQwen moved 35 commits the same day (almost all RTX 20-series support; vLLM still 0.33.0). Rebuilt and installed by hand after a read-only review of the diff: the seven new patches stay off on Ampere cards as this profile is launched. Short DSH check at parity before and after. [evidence](evidence/ENGINE-UPDATES-20261109-HYPERQWEN-80cf059.md).

## Engine updates go hands-on — November 9, 2026

The nightly updater rejected three good releases on November 9 over its own harness bugs (HyperQwen console-script relocation, Maya's test environment and 120 s timeout, and Strata's hotfix control package 0.1.59.1 differing from engine 0.1.59), and would not have retried them. The owner retired it: the timer is disabled and the agent now checks upstream and installs each update by hand, staging in isolation and running the short DSH check on production and on the new version, rolling back only on a real break. Strata 0.2.13, HyperQwen `9268d8d` (vLLM 0.33.0) and Maya 1.1.57 were installed that way the same day, all at parity. [ENGINE-UPDATE-RUNBOOK.md](ENGINE-UPDATE-RUNBOOK.md), [evidence](evidence/ENGINE-UPDATES-HANDS-ON-20261109.md).

## Updater holds are warnings — November 9, 2026

The 03:00 run on November 9 found every engine current and recorded that, then exited 1 because the owner's unpushed commits held back its push. Holds are by design (the updater never pushes someone else's work), so they are now `PublicationDeferred` warnings: the run exits 0, logs `WARNING: ... deferred`, keeps its own records (committed, or as uncommitted owned files when the hold comes before the commit) and retries next run, skipping engine work while a push is still held. Three held runs in a row fail the unit for attention. The visible-terminal wrapper echoes the warning to the service journal. Three independent reviewers checked that no hold path can push or export unrelated work. Pre-images: `data/updater-deferral-fix-20261109/`.

## GGML_CUDA_P2P launcher fix — November 9, 2026

The owner confirmed the GPUs run on the motherboard's CPU PCIe x8/x8 bifurcation without peer-to-peer access. A review found that `serve_router_moe.py` (Strata/Maya), `serve_qwen27b_engines.py` and `bolt_iq2_worker.py`, plus the two Qwen27B registry environments, set `GGML_CUDA_P2P=0` to disable peer access. ggml/llama.cpp only checks whether that variable exists (`getenv(name) != nullptr`), so `0` actually requested peer access. That was harmless while the stock driver reports no peer support, but would have enabled an unqualified path if a P2P driver came back. The launchers now remove the variable (including any inherited value) and keep `NCCL_P2P_DISABLE=1`; `tests/test_no_ggml_p2p_env.py` guards it. No model was relaunched or benchmarked; pre-images are in `data/ggml-p2p-env-fix-20261109/`.

## Unused-weights tracker and storage audit — November 8, 2026

Added `scripts/weights_tracker.py` with `config/weights-inventory.json`: a read-only report of which model weights each enabled router, ComfyUI image and ComfyUI video entry uses, and which weights nothing uses, per drive. A file-by-file audit with independent review agreed with it. The 111 GB DeepSeek file on SATA is shard 5 (the only copy), not a duplicate. Unused: 6.9 GB on NVMe (Maya build fixtures and the DeepSeek vision tower), none on SATA. The DeepSeek row in the storage placement table pointed at the deleted Maya-S folder and was corrected. Nothing was deleted. [STORAGE-STATUS-20261108.md](evidence/STORAGE-STATUS-20261108.md)

## Docs reorganized for handoff — November 8, 2026

All 128 dated evidence docs and the `benchmark-results/` and `validation-results/` folders moved to `docs/evidence/`; every Markdown link and code/config path was rewritten, and the public export retires the old paths. `docs/README.md` is now a topic-grouped index. `network/README.md` and `docs/MAINTAINED-PROFILES.md` were rewritten as short reference pages; their old dated logs are archived as `evidence/NETWORK-README-LOG-THROUGH-20261108.md` and `evidence/MAINTAINED-PROFILES-LOG-THROUGH-20261108.md`. `AGENTS.md` gained quick commands and the updater's push/rejection behaviour.

## Strata 0.2.12 promoted — November 8, 2026

The 03:00 run skipped Strata 0.2.12 (`146df3c`, engine 0.1.58) because its rejection under the old strict gate was still recorded; it also could not push because unrelated local commits were ahead. The owner approved clearing the rejection and pushing. A manual `--components strata` run then promoted it: on the single short DSH check `flash-next-strata` went 934 to 1,046 prefill tok/s, 68 to 86 decode tok/s, TTFT 6.5 to 5.5 s; `deepseek-unsloth-strata` 83 to 86 prefill, 11.8 to 11.7 decode, TTFT 68 to 66 s (prompt-cache reuse, so not strictly comparable). The K=29 Flash-Next split was kept; both answered a router smoke check. Details in [DAILY-ENGINE-UPDATES.md](DAILY-ENGINE-UPDATES.md).

## Flash-Next IQ1_M retired — November 8, 2026

At the owner's request `flash-next-iq1m-strata` was retired and its checkpoint and pack deleted (69.6 GB freed). In a same-day head-to-head it tied the IQ3_XXS entry on quality (MATH L4-5 62 vs 58/80, HumanEval 116 vs 118/124 plus 39 vs 40/40, paired differences 7 vs 5) and on speed (within ~7%), while published fidelity favors IQ3_XXS. `flash-next-strata` is now the only Flash-Next entry; DSH selections migrate to it. The Maya qualification build now reads its PLE table from IQ3_XXS shard 2 (tensor data identical; only 2 GGUF split-header bytes differ). [Comparison, deletion checks and limits](evidence/FLASH-IQ1M-RETIREMENT-20261108.md).

## Daily updates promote unless the update breaks — November 7, 2026

Owner policy: always update unless the update breaks something. The paired short DSH gate (scripts/update_policy.py compare_short) now blocks only on an invalid comparison (profile, context, settings, hardware or fixture mismatch), a candidate that fails the tool/result/follow-up/unload checks, missing resource evidence or invalid metrics, or a severe slowdown (under half the prefill or decode speed, or over three times the TTFT). Speed drops above 5%, TTFT increases, token-count differences and prompt-cache reuse are recorded as warnings in comparison.json; speed is not compared when either run reused the prompt cache. Replaying the same day's rejected Strata 0.2.12 results under this policy passes all three Strata entries with warnings.

## Flash-Next Strata hand-set layer split — November 7, 2026

`flash-next-strata` now runs layers 0-28 on the RTX 3080 and 29-47 plus head/draft/verify on the RTX 3080 Ti with stage-trimmed dense weights (`gpu` `[1, 0]`, `gpu_order` `as_given`, `layer_split` `"29"`, `--trim-stage-weights`) instead of `auto` (K=20). In a short isolated sweep this wrote ~115 tok/s versus ~102 and read a 24K prompt at ~2,410 versus 1,981 tok/s. The guarded short DSH check passed at 1,022.7 prefill / 73.8 decode tok/s with owned unload (same-day `auto`: 924-941 / 69.4-71.3). The router now refuses a Flash-Next preset whose split differs from the registry. Engine stays Strata 0.2.11 (0.2.12 was rejected by same-day paired gates); no full-context or image re-qualification. [Sweep, guard and limits](evidence/STRATA-LAYER-SPLIT-20261107.md).

## Bolt RAM prompt cache enabled — November 7, 2026

Bolt (`bolt-llamacpp`) now runs llama.cpp with an 8 GiB RAM prompt cache instead of none. Returning to an earlier ~14K-token prompt after another one took 0.42 s to first token instead of 26.5 s, with 14,109 tokens restored and exact marker retrieval. The guarded short DSH check passed at 501 prefill / 69.2 decode tok/s with owned unload; worker RAM peaked at 2.5 GiB. Weights, context, fit targets and guards are unchanged; 514 CPU regressions pass. [Setting and validation](evidence/BOLT-PROMPT-CACHE-20261107.md).

## Bolt ID renamed to `bolt-llamacpp` — November6,2026

The Bolt native IQ2/llama.cpp entry now uses ID `bolt-llamacpp`; the vLLM-era `bolt-vllm` ID stays accepted as a router alias and DSH migrates saved selections. Weights, runtime, context and all guards are unchanged; no benchmark was repeated. All519 CPU regressions pass. [Rename and compatibility](evidence/BOLT-ID-RENAME-20261106.md).

## Maya1.1.56 selected with reviewed performance exception — November6,2026

Maya1.1.56 is selected for both GLM and DeepSeek after explicit human acceptance of the measured8.19% prefill/6.10% decode slowdown. The preserved tested binaries, reconstructed patched source and354 protected assets verified before transactional activation. All516 CPU regressions pass; prior118/118 native tests on each GPU and both short DSH tool/result/follow-up checks remain the qualification evidence. The one-time exception applies only to this run; scheduled5% gates and all guards remain unchanged. Active binary hashes and API/hub/DSH health pass; GPUs are idle, the03:00 timer is active, and no pending transaction/publication or reservation remains. No inference benchmark was repeated. Next action is normal use. [Acceptance and qualification](evidence/MAYA-QUALIFICATION-REPAIR-20261106.md).

## Maya qualification repaired; performance rollback verified — November 6, 2026

All118 native tests pass on both GPUs and513 CPU regressions pass. Missing CTest targets/fixtures, graph-cache expectations and test upload ordering are repaired without weakening native assertions. Maya1.1.56 passed both short DSH tool/result/follow-ups but DeepSeek prefill/decode regressed8.19%/6.10%, failing the unchanged5% gates. Verified1.1.53 is restored for both Maya entries; both rollback checks and binary hashes pass, GPUs are idle and no pending transaction/reservation remains. Repair/results publication is explicitly approved. [Repair, fixture provenance and final results](evidence/MAYA-QUALIFICATION-REPAIR-20261106.md).

## Fresh all-model rerun and disk coverage — November5,2026

All nine text entries passed actual DSH tool/result/exact follow-up and owned unload. Both image models passed1024/2048 and both video models passed512×288/720p/1080p. All three separately downloaded vision adapters passed real image requests. GLM needed its missing installed encoder restored from the preserved local preimage. Maya updater staging now preserves that encoder with protected hashes, and508 CPU regressions pass. DeepSeek’s temporary vision preset was restored after its test. No unmatched standalone checkpoints were found in the wider model store. Optional integrated Qwen vision/MTP modes remain separately unqualified, and native4K image shapes retain their earlier failed qualification. [Fresh results, resource guards and full asset coverage](evidence/ALL-MODELS-RERUN-20261105.md).

## Post-power-loss recovery verified — November5,2026

The new boot passes GPU unlock/next-boot readiness and current-boot host-staged transport checks. All IQ1_M checkpoint SHA256s and runtime/pack/preset hashes verify; the old IQ1_S files remain deleted and its active IQ1_M table is intact. Expected SATA storage and all selected model directories are accessible. One guarded IQ1_M actual DSH tool/result/exact follow-up and owned unload passed; no model settings or guards changed and other models were not rerun. API/hub/DSH and timer are healthy; no inference workers, stale reservation or pending transaction remain. Next action is normal use. [Recovery evidence and limits](evidence/POWERLOSS-RECOVERY-20261105.md).

## Retired IQ1_S weights deleted; IQ1_M table preserved — November5,2026

At the human's explicit request, removed the old IQ1_S checkpoint and its obsolete n-gram filename, reclaiming37.58GB exclusive storage. The active IQ1_M28.8GB table kept the same inode and full verified SHA256; only its hardlink count changed2to1. No model configuration or guard changed and no inference benchmark was repeated. Prior rollback-retention statements are superseded. [Removal receipt and preserved dependencies](evidence/IQ1S-WEIGHT-REMOVAL-20261105.md).

## Flash-Next IQ1_M replaces IQ1_S — November5,2026

Qualified `flash-next-iq1m-strata` replaces the IQ1_S llama.cpp entry in API/DSH and the Strata desktop selector, with both GPUs,128K allocation and existing MTP. Actual read/tool-result/exact follow-up, guards and owned unload passed;506 CPU regressions passed. The IQ3_XXS entry and global default remain. All RAM/VRAM/thermal/swap guards are preserved; IQ1_S weights were subsequently removed by explicit request; IQ1_M retains its28.8GB table. Idle API/hub were reloaded to load the previously changed RAM validator, and DSH selections migrated. No active jobs, reservations or pending transaction/publication remain; next action is normal use. [Benchmarks, guards and retirement](evidence/FLASH-IQ1M-STRATA-20261105.md).

## All13 model entries share RAM ceilings — November5,2026

Every maintained text, image and video entry now uses87.77/89.77GiB worker RAM high/max, retaining exactly2GiB outside the hard cap. Dense launchers and shared ComfyUI launch/admission paths use the selected configuration; all other guards, contexts and placement remain unchanged.501 CPU regressions and a real no-GPU systemd cgroup check passed. All inference workers were idle; no model benchmark was repeated. No jobs or locks remain; next action is normal use. [Change and verification](evidence/ALL-MODEL-RAM-CEILINGS-20261105.md).

## Strata0.2.11 selected after reviewed qualification — November5,2026

Both existing Strata profiles passed short actual DSH tool/result/exact follow-up, resource checks and owned unload. Flash-Next passed the strict paired gate; DeepSeek's59-versus60 output tokens initially triggered verified rollback, then the human explicitly accepted that sole mismatch. The preserved signed artifacts were reverified and0.2.11/engines0.1.57 selected. No material speed gain was observed; scheduled gates and all resource limits remain unchanged.500 CPU regressions passed. No active jobs, pending transaction/publication or GPU reservation remains; next action is normal use or a separately requested new-quant trial. [Results, acceptance and guard table](evidence/STRATA-0211-QUALIFICATION-20261105.md).

## Maya1.1.54 rejected;1.1.53 retained — November5,2026

The requested updater run built1.1.54 after correcting a missing CUDA13profiler header. Both1.1.53 production DSH baselines passed; native correctness then failed before candidate activation, so1.1.54 DSH checks were not reached. Preserve the selected1.1.53 runtimes and rejection record; do not relabel baseline metrics as1.1.54 or waive failed gates. [Results, blockers and guard tables](evidence/MAYA-1154-QUALIFICATION-20261105.md).

## Recovery verification and terminal hangup — November5,2026

Restored-production short DSH checks must use explicit recovery mode with private captured logs, independently of candidate visibility permission or terminal availability. SIGHUP, SIGTERM and SIGINT must preserve the interruption/rollback path, including interruption during baseline. Candidate visibility and all resource/ownership guards remain. [Review follow-up](evidence/DAILY-UPDATER-RESTORATION-20261105.md).

Owned cleanup must retain the shared bounded retry policy and refuse ownership conflicts. Reject file targets nested in directory swaps before baseline loading and enforce disjoint targets in both transaction operation orders, including resolved aliases.

## Daily updater restored — November5,2026

Daily engine maintenance is enabled at03:00 America/Toronto, including guarded headless scheduled tests with private logs. Eight text entries use current grouped staging, paired short actual DSH checks and durable rollback; the diffusion stack receives version monitoring. The repaired exact-owner DSH path and485 CPU regressions passed. All resource guards and the20-minute update-admission gate remain. [Restoration, scope and validation](evidence/DAILY-UPDATER-RESTORATION-20261105.md). Earlier paused-update and long-suite paragraphs remain dated history.

## Engine refresh and weight sharing — November5,2026

Removed the3.418GB incomplete Qwen cache. HyperQwen, SGLang, Maya, Strata and shared llama.cpp are refreshed; ComfyUI/video integrations were already current under the stable/default-branch policy. All eight changed text entries passed guarded actual DSH read/result/exact followup and owned unload. No complete duplicate checkpoints were found; compatible entries already share weights. Daily updates stay paused; all guards and selected contexts remain. [Versions, sharing and optional cleanup](evidence/ENGINE-REFRESH-AND-WEIGHT-SHARING-20261105.md); [current observations](evidence/ALL-ENTRY-BENCHMARKS-20261105.md).

## Both video entries now offer 720p/1080p — November5,2026

Wan and LTX now have resolution dropdowns, separate 720p/1080p Workflows presets and matching desktop right-click actions. Wan selects the faster tested native path, including the 16/14 GPU block split at 1080p. All four end-to-end HD entry requests passed with GPU-only model execution, 465 CPU regressions passed, and guards remain. The UI coordinator uses no GPU compute context; saved workflows, 512x288 defaults, image launchers and text API/DSH entries are preserved. [Usage and validation](evidence/COMFY-VIDEO-HD-ENTRIES-20261105.md).

## Wan1080p VRAM and Raylight timeouts fixed — November5,2026

Native Wan1080p now uses a GPU-resident16/14-block split and sequential guidance: 160.750/158.748s. Raylight passed at174.808/161.973s after deterministic guidance routing, with no timeout increase. Both paths passed two33-frame clips and both-GPU forward audits without CPU weight offload. All462 CPU regressions pass; guards remain unchanged, allowing brief VRAM dips within the existing three-sample grace period. Workers are stopped, reservations released and API/hub/DSH healthy. [Repair, benchmarks and limits](evidence/WAN1080-FIX-20261105.md).

## Video720p/1080p benchmarks complete — November5,2026

GPU-only33-frame tests passed Wan720p at57.626/58.790s and LTX Mesh720p at27.323/27.322s,1080p at51.575/51.576s. Wan1080p regular stopped at the retained VRAM guard; Raylight asynchronous and synchronous retries hit60-second NCCL collective timeouts and produced no clip. LTX1080p reached246MiB free on GPU1 for two samples, recovering before the three-sample stop. All459 CPU tests pass. No guard or512x288 desktop default changed. Successful metadata-free HD clips are included in the public gallery. [Protocol, resource margins and failures](evidence/COMFY-VIDEO-720P1080P-20261105.md).

## ComfyUI video entries and launchers installed — November4,2026

Selected **ComfyUI Wan 2.2 5B** and **ComfyUI LTX 2.3 Mesh** workflows/desktop launchers now support prompt/seed generation at512x288x33frames, with fresh GPU-only encoder/render phases and automatic LTX back-half release/restart. Both passed two consecutive frontend requests: Wan20.253/19.223s; LTX35.427/35.407s including prompt preparation and worker startup. Guards, both image launchers and the nine text API/DSH entries remain unchanged. [Usage, registry and qualification](evidence/COMFY-VIDEO-ENTRIES-20261104.md).

Public image/video samples are now maintained through a hash-checked binary allowlist: four native1K/2K images, eight video clips and eight frame posters. Embedded workflow metadata is removed; decoded media matches the originals. No inference was repeated. [Gallery](../assets/samples/comfy/README.md).

## ComfyUI two-GPU video trials complete — November4,2026

Wan2.2TI2V5B passed the GPU-only regular baseline at10.143s first /7.111s warm and Raylight FSDP+Ulysses2 at43.346s /30.539s: distributed latency is about4.3times higher for this512x288x33-frame workload. LTX2.3distilled1.1Q4_0 passed an experimental Mesh28/20-block split at14.259s after server readiness, with valid video/audio and GPU1 denoiser release before VAE decoding; minimum sampled free VRAM1529/1564MiB, zero swap. All442 CPU checks passed. Both physical GPUs were audited, CPU weight execution was forbidden, guards remain, workers stopped and reservations released. Existing LLM/image entries and defaults remain; video candidates are not production entries. [Results, timing scope, patches and limits](evidence/COMFY-VIDEO-DUAL-GPU-20261104.md).

## ComfyUI native2K/4K tests complete — November4,2026

Both models passed two2048x2048 images without CPU weight offload: Qwen Turbo29.360s first /26.339s warm with automatic GPU tiled VAE decoding; FLUX3Klein27.341s /24.279s with regular GPU VAE decoding. Neither native4096 arm produced an image: Qwen GPU0 allocation failed; FLUX GPU0 stayed at41MiB free for three samples and hit the unchanged256MiB guard. All438 CPU checks passed. Workers are stopped, reservations released and1K defaults/LLM profiles remain unchanged. The100C thermal policy and all other guards remain. No benchmark or cleanup remains pending. [Protocol, failures, resource tables and next action](evidence/COMFY-2K4K-20261104.md).

## All NVIDIA model temperature stops raised — November 4, 2026

All nine maintained NVIDIA LLM profiles, both ComfyUI image profiles and supporting benchmark/update monitors now use100C temperature stops. Existing sampling/hysteresis, memory, swap and ownership guards remain unchanged. Previous benchmarks retain their original82C attribution; no GPU benchmark was repeated. Effective on the next owned worker launch; no running job was restarted. All438 CPU checks passed, including100C stops and acceptance below100C.

## ComfyUI dual-GPU setup — November 5 UTC / November 4 local, 2026

An isolated ComfyUI0.44.0 / PyTorch2.13.0 CUDA13 environment and Desktop-only **ComfyUI Qwen Turbo** / **ComfyUI FLUX3 Klein** shortcuts are installed. Qwen-Image2.1 Turbo INT8 with its W4A8 encoder passed two1024x1024 images,21 all-resident placement audits and owned unload:7.133s first request /4.086s warm,3.218/3.074s denoising. GPU0 holds the denoiser; GPU1 holds encoder/VAE, with no CPU execution-weight offload. All437 CPU checks passed and existing LLM entries/guards remain unchanged. FLUX3Klein INT8 also passed two1024x1024 images and21 residency audits:7.130s first /5.091s warm,4.181/4.065s denoising; zero sampled swap in both models. Both workers finish idle and reservations are released. Use Ctrl+C before switching image launchers; no remaining test/cleanup is pending. [Setup, guards, benchmark scope and next action](evidence/COMFY-DUAL-GPU-20261105.md).


## Unused Qwen GGUF target/drafter deleted — November 4, 2026

The unconfigured Qwen3.8-27B Q4_K_M target and its MTP-only GGUF drafter were deleted at the user's request: 19.450 GB of weights. All nine configured entries and every maintained checkpoint/runtime remain unchanged. No inference or regression suite was repeated; unchanged-catalog/checkpoint and API/DSH checks verify preservation. Historical results remain dated evidence. [Removal record](evidence/UNUSED-QWEN-GGUF-REMOVAL-20261104.md).

## Retired AWQ Bolt assets deleted — November 4, 2026

The user requested deletion of the retired AWQ setup. Its55.33 GB weights, dedicated vLLM environment, manifest, launch/supervision/offload code and AWQ-only tests are removed. Native IQ2 remains selected under compatibility ID`bolt-vllm`; all nine profiles, both DSH modes, defaults, guards and shared runtimes are preserved.423 remaining CPU tests passed;33 obsolete adapter tests were retired. Native runtime hashes/dependencies and API/DSH health passed; no model benchmark was repeated. Historical benchmark records and small private source/configuration preimages remain, but the old checkpoint/runtime are no longer installed. [Removal verification](evidence/BOLT-AWQ-REMOVAL-20261104.md).

## Current: native IQ2 Bolt replaces AWQ in API/DSH — November 4, 2026

Bolt now selects the official native IQ2 text model on pinned llama.cpp11909, both GPUs, 384 MiB fit targets and unchanged 163,840-token allocation. The historical `bolt-vllm` ID remains for compatibility; API metadata and both DSH display names now identify native IQ2/llama.cpp. Normal-router actual DSH read/result/exact follow-up and owned unload passed: 502.58 prefill tok/s, 12.870 s client TTFT and 68.05 decode tok/s. All nine entries remain, with unrelated routes/defaults and all guards preserved. 456 CPU tests passed; workers finish idle and updates stay paused. Older AWQ measurements and candidate-only status below are dated history. [Selected entry, guards and AWQ slowdown research](evidence/BOLT-IQ2-ENTRY-20261104.md).

## Native IQ2 Bolt tested on both GPUs — November 4, 2026

The isolated official native IQ2 Bolt candidate passed an actual DSH read/result/exact-follow-up and owned unload at163,840 context on pinned llama.cpp11909. The minimum tested passing fit margin384 MiB/card retains89.4% of weight-buffer bytes on the GPUs with2.18 GiB CPU-mapped weights:506.46 prefill tok/s,12.744 s client TTFT and67.49 decode tok/s, versus the retained same-day AWQ217.35 /29.320 /0.361. The256 MiB fit arm hit the unchanged256 MiB VRAM floor during prefill and is rejected;512 MiB also passed. These are short complete-configuration observations, not an equal-quality or sustained-speed claim.451 CPU checks passed. Both GPUs finish idle, no reservation remains and API/hub/DSH are healthy. All nine selected entries and defaults remain; IQ2 is a separate qualified candidate, not a replacement entry. [Results, guard/placement evidence and failed arms](evidence/BOLT-NATIVE-IQ2-20261104.md).

## Current: all nine restored with two-GiB headroom — November 4, 2026

The corrected boot passed early GPU unlock and current-boot host-staged transport. Linux sees 91.76984787 GiB usable RAM. All nine normal-router DSH read/result/exact-follow-up and owned-unload checks passed; all entries are enabled and workers finish idle. The six RAM-heavy profiles now use 87.76984787/89.76984787 GiB high/hard limits, leaving exactly 2 GiB outside the hard cap as requested. Dense profiles retain 32/36 GiB; the independent 2 GiB available-memory stop and all other guards remain. 446 CPU tests passed. Larger supported caches are selected; runtime pins, contexts and defaults are preserved, and daily updates remain paused. This supersedes earlier preparation/waiting and temporary 32 GB operational descriptions below; historical measurements retain their dates and hardware. [All nine benchmarks, exact guard tables and resource evidence](evidence/RAM96-RESTORATION-20261104.md).

## Larger RAM verified; restoration prepared, GPU checks awaiting firmware — November 4, 2026

Linux now sees 91.77 GiB usable RAM. Nine larger-RAM candidate definitions and cache configurations are prepared: dense 32/36 GiB worker caps, RAM-heavy 84/86 GiB, and a new 90 GiB minimum measured-capacity gate.445 CPU tests passed. Five paused profiles remain disabled; no GPU benchmark or restoration qualification has run. Secure Boot is enabled again, early GPU unlock health failed and its dependent current-boot transport proof is missing. The human chose preparation first and will correct Secure Boot/reboot later. No guard was bypassed; other policies, engine pins, contexts and defaults are preserved. API/hub/DSH remain healthy and GPU workers are idle. Earlier benchmark rows retain their measured 32/64 GB scope. [Prepared settings, forum/pinning research and continuation](evidence/RAM96-PREPARATION-20261104.md).

## Flash-Next IQ1_S entry enabled — November 4, 2026

`flash-next-iq1s-llamacpp` is now the fourth enabled API/DSH entry: the same verified Unsloth v3.1 IQ1_S checkpoint, llama.cpp11909, 12,288 context and lazy NVMe n-gram table. Normal-router actual DSH read/result/exact-follow-up and owned unload passed:88.79 prefill tok/s,66.292 s client TTFT and31.10 decode tok/s. RAM26/28 GiB, host2 GiB, GPU256 MiB/card, swap128/160 MiB/s over30 s,15% active full PSI, thermal82 C and all ownership/telemetry guards remain. All441 CPU checks passed. The five older profiles stay disabled, defaults are preserved and workers finish idle. Earlier isolated-candidate descriptions are dated history; this is the current operational state. [Entry and guard evidence](evidence/FLASH-IQ1S-ENTRY-20261104.md); [all current and historical entry benchmarks](evidence/ALL-ENTRY-BENCHMARKS-20261104.md).

## Worker RAM raised to 26/28 GiB; requested reruns passed — November 4, 2026

All eight profile definitions now use 26/28 GiB soft/hard worker limits. HyperQwen, SGLang and the isolated Flash-Next IQ1_S SSD-table candidate each passed one fresh actual DSH tool/result/exact-follow-up and owned unload; 438 CPU regressions passed. The other five profiles remain disabled. Host2 GiB, VRAM256 MiB/card, thermal82 C, swap/PSI/transport/ownership guards, contexts, weights and defaults remain unchanged. Flash-Next measured93.35 prefill tok/s,63.238 s client TTFT and 28.23 decode tok/s; sampled swap483 MiB and soft-limit reclaim persisted, so larger limits showed no speed improvement in this single run. All workers are stopped, GPUs1 MiB each, API/hub/DSH active and no reservation remains. This supersedes earlier24/26 GiB operational descriptions; historical results retain their original guards. [Results, comparison and guard tables](evidence/RAM26-28-RERUN-20261104.md).

## Requested enabled-model checks passed — November 3, 2026

After the user confirmed RAM is not yet upgraded, HyperQwen and SGLang each passed one short actual DSH read/tool-result/exact-follow-up, normal owned unload and GPU release. Fresh single-call prefill/TTFT/decode observations are 2077.9 tok/s / 2.821 s / 62.53 tok/s and 2137.9 tok/s / 3.044 s / 60.20 tok/s respectively. Tool calls and follow-ups passed; both test workers are inactive and both GPUs returned to 1 MiB used. API/hub/DSH remain active; no GPU reservation remains. Settings/guards are unchanged; all five RAM/offload profiles remain disabled. No full-context or sustained test. See [results, guard tables and loading-transient limits](evidence/REQUESTED-TWO-MODEL-CHECKS-20261103.md).

## Current operation and DSH repair — November 3, 2026

DSH uses an explicit headless service mode; desktop launches retain their required visible monitor. The API and private hub remain independent. The current host has **temporary 32 GB RAM**; only **HyperQwen 86,016** and **SGLang 57,344** are enabled. Both retain 24/26 GiB worker budgets, the 2 GiB host reserve, **256 MiB per-GPU free-VRAM floor**, swappiness 60 and idle 600 seconds. Unlock and current-boot host-staged transport are verified; the native-output buffering repair remains deployed. RAM/offload profiles remain disabled until explicit hardware confirmation, measured capacity and guarded requalification. Daily updates remain paused.

See [the current repair and remaining work](evidence/DSH-STARTUP-REPAIR-20261103.md). Older dated status paragraphs and benchmark numbers retain their historical hardware/guard scope; they do not override this current state. Standing instructions remain applicable. No new model benchmark was run.

## Provider abort repaired: unbuffered native channel evidence — November 3, 2026

Longer normal client use exposed a remaining false transport-guard stop: one NCCL rank buffered SHM channel logs until exit. Dense launchers now force PYTHONUNBUFFERED=1 through engine/rank startup; the transport deadline and all resource guards remain unchanged. Live SHM proof and two normal completed SSE responses from the same invocation, separated by 36 seconds, pass. 98 focused CPU checks include a real C-stdout visibility regression. Earlier short speed observations do not establish sustained behavior. The user's selected HyperQwen worker remains loaded; RAM/offload profiles remain temporarily disabled. [Repair evidence](evidence/PROVIDER-ABORT-BUFFERING-20261103.md).


## Verified unlocked VRAM-only operation; RAM models temporarily disabled — November 3, 2026

After reboot, Secure Boot is disabled, ordered GPU unlock is VERIFIED, and the direct CPU PCIe4 x8/x8 host-staged proof passes with CUDA peers unavailable both ways. The iGPU runs the desktop. Only Qwen3.8-27B HyperQwen/vLLM and SGLang remain enabled; both pass real tool/result/follow-up and owned unload on temporary 32 GB RAM. Bolt and all four streaming/offload profiles are temporarily blocked pending the RAM upgrade, with definitions/weights preserved. The overlooked P2P-only runtime guards are corrected to require disabled P2P and bidirectional SHM with bounded startup-log grace; all memory/swap/temperature guards remain. 97 focused CPU checks pass. Do not restore RAM profiles/caches until explicit hardware confirmation, capacity measurement and guarded qualification. [Current evidence](evidence/UNLOCKED-VRAM-ONLY-20261103.md).


## Z690 / 13900KS / temporary 32 GB migration — November 3, 2026

The current host is the MSI Z690 Carbon WiFi DDR5 / i9-13900KS with temporary 32 GB RAM while awaiting the planned upgrade, Intel UHD 770 desktop and direct CPU PCIe4 x8/x8 RTX 3080 Ti/3080. The external PCIe switch and Crucial NVMe are removed. Stock signed NVIDIA 615.71.09 is loaded; actual CUDA peer capability is zero both ways. Maintained launches disable P2P/custom all-reduce, and the switch ACS service is disabled. All worker budgets are 24/26 GiB with bounded cache preparation; other resource guards remain. 77 focused CPU checks pass. The subsequent reboot verified unlock and both enabled VRAM-only engines; RAM/offload requalification is deferred pending the RAM upgrade. Preboot preparation below remains historical evidence. Startup requires the new root-owned current-boot host-staged proof and successful early unlock. Do not demand a switched-P2P proof on this host, re-enable the switch driver/ACS policy, restore 64 GB caches, or relabel historical benchmarks as new-host results. Headless physical-input activation remains unchanged. [Status and remaining checks](evidence/Z690-13900KS-MIGRATION-20261103.md).


## GLM engine 1.1.50 selected; 256 MiB reruns — November 3, 2026

GLM selects the normal 1.1.50 engine at unchanged 65,536 context after two passing short matched pairs: tool-call decode improved 17–24%, with mixed prefill. Versioned binary/profile/hash pin and normal-router tool/unload passed; 19 focused CPU checks passed. HyperQwen and SGLang MTP remain memory-blocked under the 256 MiB floor; Bolt pinning still hits oomd and prefetch-two offered no material gain; DeepSeek retains 1.1.46 because new arms did not improve overall and its quant prevents new P2P all-reduce. Other guards and Strata prefill 512 remain unchanged. [Full evidence and limits](evidence/VRAM256-OPTIMIZATION-20261103.md).

## Headless-server VRAM floor — November 2, 2026

The selected free-VRAM stop floor is now **256 MiB per card**, including SGLang. Other guards, contexts and native cache allocations remain unchanged.54 focused CPU checks passed; no new inference qualification. Earlier448/512 MiB results retain their historical guard attribution. [Policy and validation](evidence/HEADLESS-VRAM256-20261102.md).

## Confirmed Strata prefill improvement — November 2, 2026

DeepSeek/Strata selects prefill chunk512 at unchanged32K context after two guarded baseline/candidate pairs: uncached prefill improved25.6%/27.5%, with passing tool/result/follow-up and unload. Normal-router tool/unload and15 focused tests passed. Other settings remain selected; negative confirmations and guarded startup failures are retained. All guards remain unchanged. [Results and limits](evidence/COMMUNITY-OPTIMIZATION-20261102.md).

## Foreground Codex CLI model tests — November 2, 2026

A user-visible foreground CLI TTY satisfies harness visibility when the user chooses terminal execution. Use `visible_terminal.py foreground` with `scripts/cli_short_models.py`; no desktop chat/window is required. All service/GPU/localhost permissions, ownership/resource/P2P guards, short real tool/benchmark metrics, verified unload, serial selection and privacy/reporting rules still apply. A restricted agent must request approved host access to the exact command; it must not disable checks or require switching to a desktop chat. See [CLI short-test instructions](CLI-SHORT-MODEL-TESTS.md).

## Future model short harness test plan — November 2, 2026

For future requested profiles, follow [the reusable plan](FUTURE-MODEL-TEST-PLAN.md): guarded load, one short real harness tool/result round trip with benchmark capture, owned unload and resource-release verification, then switch models. Every result list includes the existing performance columns plus per-profile RAM, VRAM and swap guardrails. Preserve independent work and all guards; no extra full-context or sustained suite is implied.

## Benchmark reports include resource guards — November 1, 2026

Every future model benchmark list must include a companion per-profile RAM, VRAM and swap guard table alongside the performance table. Report worker RAM high/max and host reserve; per-GPU free-VRAM floors and exceptions; swap occupancy, write/combined I/O limits, averaging windows and pressure/hysteresis rules. Distinguish effective limits from measured usage. Use current deployed settings, preserve historical guard attribution, and mark unavailable measurements explicitly. See [reporting conventions](BENCHMARK-REPORTING.md). This reporting requirement does not request new benchmark runs or guard changes.

## SGLang 56K with scoped 448 MiB floor — November 1, 2026

SGLang uses 57,344 tokens with a 448 MiB free-VRAM floor; short tool/unload and native KV checks passed with 469 MiB minimum sampled free. HyperQwen remains 86,016 tokens / 512 MiB floor. Other guards are unchanged. No full-context test. [Evidence](evidence/SGLANG-56K-448MIB-20261101.md).

## Qwen27B context increased further — November 1, 2026

HyperQwen now uses 86,016 tokens; SGLang 55,296. Native KV capacity, short DSH read tools, sampled VRAM floor and owned unload passed. SGLang 57,344 was rejected after a 469 MiB transient. Guards remain unchanged; no full-context qualification. [Results](evidence/QWEN-LARGER-CONTEXT-20261101.md).

## Qwen27B engines increased to 48K — November 1, 2026

HyperQwen and SGLang now both use 49,152 tokens, backed by native KV allocation and passing short DSH tool/unload checks. Guards are unchanged; no new full-context quality claim. [Settings, VRAM and timings](evidence/QWEN-48K-CONTEXT-20261101.md).

## Nemotron Super removed — November 1, 2026

All installed Nemotron Super weights, dedicated runtime and active profile/launcher support have been removed at the user’s request. Seven maintained profiles remain, including Bolt. Both retired Super IDs return HTTP 404; workers are idle. Historical Super results below are dated evidence only. [Removal and validation](evidence/NEMOTRON-SUPER-REMOVAL-20261101.md).

## NVIDIA API-only server — November 1, 2026

The authenticated client API remains on port **10100** with the existing key. It forwards to a separate private model hub on **127.0.0.1:10101**; guarded model backends retain their private port and launch paths. The hub owns model selection, FIFO admission and the 600-second idle policy. Restarting the API does not restart the hub or its model workers.

API services and API-launched backends are headless. DSH is a separate client under **NVIDIA server**; optional desktop/client installation uses `network/install.py --with-clients`. Plain HyperQwen and explicit Responses/function-tool support are retained. RAM, VRAM, swap, temperature, P2P and telemetry guards remain enforced.

All **130 focused API/transport/launch-policy checks passed**, including chat/Responses streams, tool forwarding, disconnections and authentication. The full Torch-enabled CPU run passed **415/417**; two unchanged baseline checks still fail (updater catalog coverage and an obsolete Super swap-limit expectation). Live authentication/catalog/context checks passed and the active worker invocation was preserved.

## HyperQwen uses plain chat — November 1, 2026

HyperQwen is listed as `qwen27b-hyperqwen` without forced web search. Saved `qwen27b-hyperqwen-search` selections remain accepted as plain HyperQwen, and DSH migrates that saved selection to the canonical model while preserving unrelated providers. Web search remains available when explicitly requested through the Responses harness and its `web_search` tool.

All 83 focused router, web-search and DSH registration checks passed, covering ordinary and streaming chat, cached selections, local function tools and explicit Responses search. Weights, context limits and resource guards are unchanged.

## Current short-tool observations — November 1

The eight retained profiles now have prefill, TTFT and decode observations measured during actual short DSH read calls, with successful matching tool results and owned unload. DeepSeek/Maya and DeepSeek/Strata share the existing Unsloth UD-IQ1_S checkpoint; the older Maya-S Strata profile is retired. Current configured contexts are 40K HyperQwen, 32K SGLang, 128K Flash-Next, 64K GLM, 32K both DeepSeek engines, 160K Bolt and 64K Super. These calculated windows were not subjected to a new full-context test. [Table, cache state and measurement limits](evidence/SHORT-TOOL-BENCHMARKS-20261101.md).

## Default short-tool benchmarks and reporting

Standing user instruction reaffirmed November 1: collect the default benchmark metrics DURING the same short real DSH tool-call round trip, then unload. Do not substitute whole tool-check wall time for prefill throughput, time to first generated token, or decode throughput. Instrument the short tool check to capture request-scoped token counts, timestamps, native timing/counter evidence, and cache reuse; exclude model loading and any follow-up answer from the first tool-call measurement. Include generated tool-call argument tokens, not only assistant prose. Account for parser/SSE buffering; do not infer token speed from chunk counts or invent missing timing. If a metric cannot be measured reliably, explain the instrumentation gap and fix measurement rather than launching a separate long benchmark.

Always report: Model / quant | Engine | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Context limit (tokens) | Storage size (GB) | Storage location. Use decimal GB for weights. Keep tool success, total tool duration, load/unload results and measurement method alongside the table. Label single short-call observations, cache state and historical results honestly; never attribute old Maya-S speeds to Unsloth. No extra full-context, sustained, repeated-reload or timed-idle suite is implied. A request to remember this protocol does not itself authorize replaying all models.

## Historical switched hardware — November 1, 2026

The RTX 3060 is permanently removed. Maintain only the RTX 3080 Ti / RTX 3080 pair. The November 1 reboot verified pair-only early unlock, scoped ACS and seeded bidirectional P2P correctness at 13.082 GB/s each way. The current-boot proof gate passes. Early unlock and scoped switch ACS routing must not require the removed card. Before any maintained model starts, require a root-owned current-boot seeded bidirectional peer-read/write proof. A configuration flag alone does not establish working P2P. Preserve resource guards and running jobs; no full-context tests are authorized by this hardware repair.

## NVIDIA models and DSH — November 1

Super is configured at 64K from calculated KV/RAM/VRAM capacity and passed guarded short math plus a real DSH read tool/result check and unload. All nine maintained models share NVIDIA Server Router; no new full-context quality claim is made. [Setup and scope](evidence/NEMOTRON-CONTEXT-20261101.md).

## Current validation policy — November 1, 2026

Calculate context limits from engine KV capacity and available RAM/VRAM while preserving all resource guards. Default verification is a short actual DSH tool-call round trip followed by owned unload. Do not run full-context retrieval, sustained stress, repeated reload or timed idle-validation suites unless the user explicitly requests them. Historical long-context results remain dated evidence; calculated limits must not be described as newly stress-qualified. Daily updates remain paused until the user asks to resume.


## Bolt 64K context qualified — November 1

Bolt is selected at 64K after two fresh normal-router loads, arithmetic/JSON, 58,893-input-token retrieval and streaming. The 1GiB KV pool, precision and resource guards remain intact. Live DSH advertises 65,536 context / 4,096 output; custom entries are preserved and omitted client thinking defaults off. Actual DSH marker retrieval passed at 33,517 measured input tokens after selecting the supported native sampler; the answer included extra analysis text. All 333 CPU regressions passed. [Results and DSH scope](evidence/BOLT-CONTEXT-20261101.md).

## Background terminal focus protection — November 1

Automated test/viewer windows now use a verified execution-boundary wrapper, iconic non-input hints and zero user time; bell/output raising and inherited activation tokens are blocked. This covers cached launcher imports without stopping inference. Explicit attention/authentication and selectors still map and activate normally. Live current/legacy no-focus tests and 27 focused regressions passed. [Implementation and evidence](evidence/BACKGROUND-TERMINALS-20261101.md).

## Bolt automatic tool calling verified — October 31

Bolt enables automatic tool choice with `qwen3_coder`, as specified by its model card. A fresh normal-router load passed parsed auto tool calls, a local fixture result round trip and streamed tool arguments with reasoning disabled. All 325 CPU regressions passed; the two-GPU loading policy, 8K context and resource guards remain intact. [Tool-calling settings and scope](evidence/BOLT-TOOL-CALLING-20261031.md).


## Bolt verified on the two-card host — October 31

Bolt now offloads Mamba input projections as well as experts/output projections and caps KV cache at 1GiB per GPU. Two fresh normal-router loads on the RTX 3080 Ti/3080 passed arithmetic/JSON; near-8K retrieval and a 32-token stream also passed. All 325 CPU tests passed; resource guards and 8K context remain unchanged. [Loading fix and validation](evidence/BOLT-TWO-GPU-LOADING-20261031.md).


## Latest: restored 64GB worker budgets applied — October 31

All six MoE profiles now use 56 GiB soft / 58 GiB hard worker limits. Both GPU-resident Qwen profiles retain their explicitly uncapped RAM setting. Linux sees 61.3 GiB usable; the independent 2 GiB host-available stop and all VRAM,swap,pressure and temperature guards remain active. Contexts and other model settings are unchanged. All eight actual kernel cgroup settings and 321 CPU tests passed; no inference job was interrupted. [Policy and verification](evidence/WORKER-RAM-64GB-20261031.md).

## Latest: additional Unsloth DeepSeek Strata option at 32K — October 31

The Strata model menu now includes a separate **Unsloth Dynamic3.1 UD-IQ1_S**
DeepSeek option on its independently pinned Strata 0.2.9 / engine 0.1.55 runtime.
The 32,768-token setting passed three-marker retrieval at **29,446 actual input
tokens**, plus a complete 256-token stream on a separate same-setting reload.
Two fresh normal-router loads passed arithmetic, JSON, streaming, authentication
and actual busy-unload protection. The original seven profile objects remain
unchanged; the registry now has eight selected profiles. Guards, six experts,
main-pair placement and idle 600 seconds are preserved. The 3060 remains auxiliary.
The 29K retrieval request took about 15 minutes; the reply used a JSON code fence,
recorded separately from correct retrieval content. CPU regression checks passed
320 tests, with 13 focused checks after cache isolation. Larger contexts were not
qualified. [Results, use and limits](evidence/DEEPSEEK-UNSLOTH-CONTEXT-20261031.md).

## Latest: all-three-card unlock 2.0 compute screen — October 31

Three rotated GEMM sweeps passed all 135 timing samples and sampled CPU-reference
correctness checks. FP16/BF16 medians were 121.53/126.87 TFLOPS on the 3080 Ti,
120.95/121.80 on the 3080, and 49.53/49.07 on the 3060. Historical 1.0 changes
were +0.34/+0.89% and +5.62/+7.66% on the two 3080 cards. Driver/kernel/topology
changed, the 3080 FP32 control also rose 5.85%, and no Linux 1.0 baseline exists
for the 3060: these are not controlled unlock-version gains. No guards stopped;
unlock health stayed VERIFIED and the reservation was released. See the
[protocol and comparison limits](evidence/UNLOCK-V2-BENCHMARK-20261031.md).

## Latest: unlock 2.0 and pair P2P verified after reboot — October 31

The loaded gpu_unlock module is **2.0.0** on Linux 7.0.0-42-generic with NVIDIA
615.71.09. Boot health reports **VERIFIED**, with successful unlock of the 3080 Ti,
3080 and 3060 before NVIDIA initialized and no pending reboot. The identity-based
hook handled changed PCI addresses. All 16 firmware files and the boot image
passed health checks. Patched NVIDIA module srcversions match the qualified
candidate. The scoped ACS service applied successfully on this boot; seeded
16 MiB remote reads/writes passed both directions at 13.081/13.085 GB/s peer copy.
No model-performance improvement is inferred from this hardware check.

Local scratch work/output folders are consolidated under the project's ignored
`data/work/` directory; compatibility links preserve existing paths. Cleanup
removed 2,402,957,853 logical bytes of duplicate downloads, superseded static-driver
builds and regenerable build products. Obsolete installers and retired settings
were hash-verified in the private retirement archive before removal. Maintained
runtimes, models, guards, rollback packages, source pins and benchmark evidence
remain available. Existing router and harness services remain active.

## Latest: GPU unlock 2.0 staged for all three cards — October 31

The requested upgrade installed gpu-unlock 2.0.0 from reviewed upstream commit
`7eb51bccae0a0b7e599e084d971170e9a1e82d0c`. DKMS built successfully for
7.0.0-42-generic; the target initramfs contains the matching 2.0 module/srcversion,
all declared firmware, and the unchanged model-ID-scoped pre-udev hook. Health
reports **PENDING REBOOT VERIFICATION**. The loaded module remains 1.0.0 until
the user chooses to reboot; successful 2.0 unlock on hardware is not yet claimed.
The 3080 Ti (2208), 3080 (2206), and 3060 (2503) remain the only selected targets.
NVIDIA 615.71.09, dynamic BAR1/P2P modules, early-selection hooks and boot options
were preserved; protected file hashes matched. Old 1.0 packages and boot/config
preimages are retained privately for rollback. No live GPU reload or reboot ran.
No additional performance gain over the verified 1.0 unlock is claimed.

## Latest: working Dynamic3.1 SSD candidate and quiet automated terminals — October 31

Strata 0.2.9 / engine 0.1.55 passed isolated 2K arithmetic/JSON and two complete 256-token streams with bounded 128/160 MiB/s swap and 15% pressure guards. Decode observations were 5.769 and 7.745 tok/s (second prompt cached); swap activity and pressure were zero. Existing selections remain unchanged. Automated harnesses now stay minimized; 307 CPU tests and a live no-focus/auto-close check passed. [Settings, evidence and scope](evidence/DEEPSEEK-DYNAMIC31-20261031.md).

## Current: automated terminals stay minimized — October 31

Automated tests, runtime inspections and unattended helpers use `visible_terminal.py run`, which now opens minimized and never requests focus. Commands requiring an actual user choice or authentication use `run --attention`; user-invoked selectors retain `launch` attention behavior. Backend monitors stay minimized. Completed command windows still close automatically. This supersedes the earlier blanket foreground-harness policy. Never bring automated test windows forward merely for progress; preserve running jobs. See [verification](evidence/TERMINAL-ATTENTION-20261031.md).

## Latest: Unsloth Dynamic3.1 DeepSeek bounded trial — October 31

All five pinned UD-IQ1_S shard hashes passed. The model loaded at 2K and passed arithmetic, then the unchanged swap-write guard stopped the JSON request; sustained streaming was not reached. Maintained selections are unchanged. The report records pinned sizes/hashes, the final-shard HTTP failure and Xet recovery, actual outcome and unchanged guards. [Results and limits](evidence/DEEPSEEK-DYNAMIC31-20261031.md).

## Latest: Bolt installed and verified through the normal router — October 31

Bolt AWQ INT4 is available at 8K text-only through its independent vLLM runtime. Two fresh normal-router loads passed JSON/arithmetic, near-window retrieval, sustained streaming, authentication and actual busy-unload protection. The final loader reclaims only verified clean checkpoint mappings once per consumed shard; 303 CPU tests passed and resource guards are unchanged. DeepSeek/Maya retains its qualified 32K bounded-residency setup. Bolt generation remains slow; see [measurements and scope](evidence/BOLT-MAYA-RELIABILITY-20261031.md).

## Earlier October 31: DeepSeek/Maya and isolated Bolt qualification

DeepSeek/Maya's 36 GiB file-residency target, 32 GB startup read-ahead cap and 4 GB post-prompt warming passed quality/resource checks and two fresh reloads at the original 32K context. Bolt passed three fresh isolated 8K loads, retrieval and sustained streaming using compact prefetch and checkpoint-scoped cache cleanup. At that earlier stage Bolt remained unselected; the installed verification above supersedes that status. See [the reliability report](evidence/BOLT-MAYA-RELIABILITY-20261031.md) for measured speeds and scope.

## Main and auxiliary GPU roles — October 31

Use the RTX 3080 Ti 12 GB and RTX 3080 10 GB for main inference. Reserve the RTX 3060 12 GB for auxiliary work. A separate drafter requires explicit engine placement support and a measured benefit before selection; the tested Qwen GGUF 3060 drafter was slower and remains experimental. Preserve the verified pair-only P2P setup, independent resource/ownership guards, unrelated workloads and existing client defaults. Rediscover device identities before changing placement after hardware changes.

## Latest: main-pair inference and auxiliary 3060 optimization — October 31

Main inference uses the RTX 3080 Ti/3080 pair; the RTX 3060 is reserved for auxiliary work. Qualified NCCL P2P settings are selected for both Qwen 27B engines, with custom all-reduce enabled only in HyperQwen. Fresh controls, tools, near-window retrieval, sustained generation and two normal-router reloads per engine passed. The dedicated 3060 GGUF drafter worked but was slower than main-pair MTP and was not selected. Existing native model caches/contexts and all guards are preserved. See [measurements and scope](evidence/GPU-PAIR-AUX-OPTIMIZATION-20261031.md).

## Latest: Nemotron INT4 offload startup checks — October 31

Neither Bolt 74B AWQ INT4 nor Super VL mixed INT4 reached inference in the tested installed engines. Bolt real-weight vLLM loads stopped at RAM pressure or the GPU reserve; Super VL initialization hit group-layout/resource gates, and SGLang rejected its fallback implementation. Super VL was initialization-tested only, not fully downloaded or benchmarked. Qwen and all maintained profiles remain unchanged; owned workers/downloads are stopped and no GPU reservation remains. See [scope, failures and next step](evidence/NEMOTRON-INT4-OFFLOAD-20261031.md).

## Latest: pair-only P2P correctness PASS after scoped ACS fix — October 31

Clearing request/completion redirection on four Broadcom switch bridges fixed the remote-read mismatch. Bidirectional seeded read/write validation passed twice, including after persistent rule activation, with about 13.08 GB/s copy throughput each way. Only 3080 Ti ↔ 3080 advertises peer access; all 3060 peer directions remain disabled. All-three-GPU tensor unlock remains VERIFIED, links are x8/x8 plus motherboard x4, and the root-owned boot rule is enabled. A new reboot of that ACS rule has not yet been observed. See [measurements, scope and rollback](evidence/PEX-ACS-PAIR-20261031.md).


## Earlier October 31: foreground harness policy (superseded above)

User-input/authentication tasks, selectors and test terminals now open and activate in front. Only backend monitors retain minimized startup. Three launcher tests passed and live attention-window activation was confirmed. The pair-only ACS guard also excludes terminal work on the motherboard 3060; its four safety tests passed. See [policy and checks](evidence/TERMINAL-ATTENTION-20261031.md).


## Latest: pair-only switch ACS diagnosis prepared — October 31

The driver advertises P2P only for the two switched GA102 cards; all 3060 peer directions are disabled. Their IOMMU domains are identity. A scoped Broadcom bridge audit and reversible ACS trial is prepared, with conditional persistence only after full pair-only correctness passes. Three CPU safety checks passed; actual ACS/GPU results await administrator authentication. All-three-GPU tensor unlock remains verified. See [scope and validation](evidence/PEX-ACS-PAIR-20261031.md).


## Latest: all three GPU unlocks verified; P2P still fails — October 31

The dynamic candidate is loaded and the early model-ID hook successfully unlocked the 3080 Ti, 3080 and 3060 before NVIDIA initialized, despite another PCI-address change. Health reports VERIFIED. Switched links remain x8/x8. Actual peer reads still fail: local source data passes validation, while a bounded read-only peer diagnostic returns 0xffffffff. No P2P bandwidth or model improvement is claimed. See [actual results](evidence/P2P-DYNAMIC-UNLOCK-20261031.md).


## Latest: dynamic P2P and automatic unlock candidate — October 31

A matching 615.71.09 dynamic BAR1 candidate compiled; 33 CPU tests passed. A model-ID-scoped early hook and health checker now support PCI-address changes for exactly the 3080 Ti, 3080 and 3060. Installation/activation and actual post-boot P2P correctness remain pending. The previous static peer-read mismatch remains a failed result; production settings are unchanged. See [candidate and validation boundary](evidence/P2P-DYNAMIC-UNLOCK-20261031.md).


## Latest: P2P post-boot correctness FAILED — October 31

615.71.09 and IOMMU passthrough are active; the switched cards are x8/x8. Advertised CUDA P2P support is insufficient: the actual remote-read test failed data validation, so working P2P is not established. Only the 3060 has verified tensor unlock; switch enumeration moved both 3080 PCI addresses and their explicit unlock targets missed. Avoid multi-GPU workloads until corrected or the peer path is disabled. See [actual verification](evidence/P2P-POSTBOOT-20261031.md).


## Latest: P2P packages installed, boot completion pending — October 30

The switch and all three GPUs now enumerate; 3080 Ti/3080 links are x8 each with a Gen4 x16 switch uplink. CUDA peer access remains unavailable under 595.99.02. Matching 615.71.09 P2P modules built successfully after a documented Linux 7 CXL guard correction; bounded correctness verification is prepared. Explicit human approval now covers the driver replacement, IOMMU passthrough and all-three-GPU unlock. 615 packages and patched module files are installed, but final unlock boot preparation stopped at the expected live 595/615 library mismatch. A validated preboot completion terminal awaits administrator authentication; do not reboot until it passes. Post-reboot P2P and three-GPU unlock verification remains pending. See [status and limits](evidence/P2P-DRIVER-PREPARATION-20261030.md).


## Latest: three-GPU hardware-change preparation — October 30

Prepared read-only next-login inventory and a **Prepare Three GPU Unlock** desktop shortcut for a planned switched 3080 Ti/3080 pair plus motherboard-connected 3060. Current checks pass; the third card is not installed. PCI addresses must be rediscovered after the hardware move, then administrator-authenticated boot preparation and another full power cycle may be needed. P2P, lane sharing and three-GPU model placement remain unqualified; existing profiles are unchanged. See [procedure and limits](evidence/THREE-GPU-PREPARATION-20261030.md).


## Latest: Unsloth and Comfy desktop installation — October 30

Official Unsloth Desktop 0.1.913-beta and Comfy Desktop 1.1.8 stable are installed per-user with **Unsloth** and **ComfyUI** Desktop/menu shortcuts. Unsloth's isolated backend setup completed all 17 stages; Python 3.13.17, backend 2026.10.11 and PyTorch 2.13.0+cu130 see both CUDA GPUs. AppImage/native-library/shortcut checks pass. Comfy's installed launcher now uses its documented per-app `--no-sandbox` compatibility option and passed an offscreen 15-second startup check; system-wide sandbox settings are unchanged. The initial sandboxed failure is retained as historical evidence. Existing LLM environments/settings are preserved; no model, training or generation job started. Comfy's ordinary first-run choices remain. See [installation status](evidence/UNSLOTH-COMFY-DESKTOP-20261030.md) and [verification](evidence/validation-results/20261030-unsloth-comfy-desktop.json).

## Latest: official Strata desktop app linked to existing Q3 — October 30

The official Strata 0.2.8 Linux desktop app and its matching 0.1.54 CUDA engine are installed separately, with a new **Strata Official** Desktop/menu shortcut. Its real desktop host recognizes the existing Qwen3.8-Flash-Next IQ3_XXS at 32K with no missing files. Existing GGUF shards and prepared packs are reused; no model weights were downloaded, moved or copied. App state/components and the app-local profile are separate, the router credential was omitted, and the original selector, runtime pins, profiles and guards are preserved. Official binary/help and desktop-host inventory checks passed; the owned host stopped afterward. No model was loaded or benchmarked, and native GUI interaction/inference were not tested. See [installation and use](evidence/STRATA-OFFICIAL-APP-20261030.md) and [verification](evidence/validation-results/20261030-strata-official-app.json).

## Latest: actual headline content for OpenCat search — October 30

Headline/current-news queries now retrieve actual dated RSS story titles and descriptions rather than sparse generic news-site search snippets. General headlines use BBC World with a Google News fallback; topical current news uses Google News RSS search. Ordinary search remains free anonymous Mwmbl. All 259 CPU tests passed, followed by 22 targeted checks after final normalization. Real nonstreaming and Tailscale streaming responses included three exact fetched headlines with citations (2.845/3.192 seconds), without generic access refusals. Continue selecting `qwen27b-hyperqwen-search`. Worker/DSH, access configuration, model settings and resource guards are preserved. The user's exact original question and direct iPhone confirmation remain pending. See [repair and limits](evidence/OPENCAT-HEADLINES-20261030.md) and [verification](evidence/validation-results/20261030-opencat-headlines.json).

## Latest: OpenCat empty-tools search compatibility — October 30

The phone trace showed Responses requests with an empty tool list, so the existing entry did not search. A new opt-in `qwen27b-hyperqwen-search` catalog entry enables free web search on the server while reusing the same guarded HyperQwen worker. Refresh OpenCat's model list and select this ID; keep the existing connection and Responses settings. All 255 CPU tests and real empty-tools nonstreaming/streaming/Tailscale requests passed (1.719/1.810/2.613 seconds), with grounded answers and citations. Original model entries, profiles and resource guards are preserved. Temporary diagnostics were removed and the access configuration restored exactly. Phone confirmation after selecting the new entry remains pending. See [repair](evidence/OPENCAT-SEARCH-MODEL-20261030.md) and [verification](evidence/validation-results/20261030-opencat-search-model.json).

## Latest: free keyless Responses web search live-verified — October 30

The router uses Mwmbl's free anonymous API for `web_search`/`web_search_preview`, with typed streaming search events, untrusted snippets, clickable source links and URL citation annotations. All 250 CPU tests pass. Real nonstreaming, streaming and Tailscale streaming Responses passed in 1.981/1.506/2.176 seconds, including source-domain filtering and stable event ordering. No search key, signup or paid request was used. The documented anonymous allowance is 1,000 requests/month per IP at one request/second; unavailable/quota-limited searches return explicit errors. Model settings, guards and worker/DSH service invocations are preserved. Direct iPhone UI confirmation remains pending. See [implementation and limits](evidence/RESPONSES-WEB-SEARCH-20261030.md) and [verification](evidence/validation-results/20261030-responses-web-search.json).

## Latest: OpenCat Responses API exposed — October 30

The router now exposes native POST /v1/responses alongside Chat Completions, fixing OpenCat's OpenAIResponses “Unknown endpoint” failure. Typed streaming events, model aliases and upstream errors are preserved through the same authentication, queueing and worker guards. All 232 CPU tests passed; live HyperQwen Responses passed in streaming/non-streaming modes over loopback and Tailscale without restarting the model. Direct iPhone confirmation is pending. Optional protocol diagnostics remain default-off and exclude content and credentials. See [compatibility](evidence/OPENCAT-RESPONSES-20261030.md) and [verification](evidence/validation-results/20261030-opencat-responses.json).


## Latest: OpenAI-compatible request retries repaired — October 30

The router now reuses a verified running worker and waits for its existing cold load after a client disconnect, avoiding repeated reloads and the reported “Native worker state is unavailable” error. Ownership, active-work and resource guards remain intact. All 224 CPU tests passed. Live loopback streaming/non-streaming and Tailscale requests completed in under half a second without restarting the worker. Only the router was restarted; the loaded worker and DSH were preserved. See [repair](evidence/API-RELIABILITY-20261030.md) and [verification](evidence/validation-results/20261030-api-reliability.json).


## Latest: Qwen resident mode qualified and selected — October 30

Qwen now keeps the non-GPU expert cache complement resident across both GPUs at 32K. The matched full-qualification screen measured 88.12 versus 78.74 decode tok/s, 628.8 versus 435.1 prefill tok/s, and 3.46 versus 4.99 seconds TTFT. Both arms passed JSON/arithmetic/image, 29,435-input uncached retrieval, over 120 seconds sustained generation and fresh reload. Two selected normal guarded loads passed. Guards, runtime pins, quantization, context and GPU selection remain unchanged. GLM's exploratory gain did not survive confirmation; DeepSeek fixed/auto both failed the specific JSON fixture, so neither profile changed. The Strata native tokenizer counter was repaired;27 targeted CPU regressions and the real saved-reference counter check passed. See [qualification](evidence/HARDWARE-TUNING-QUALIFICATION-20261030.md) and [numeric evidence](evidence/validation-results/20261030-hardware-tuning.json).


## Latest: forum-backed hardware tuning candidates — October 29

Research supports testing Qwen resident experts on both GPUs, GLM native calibration, and DeepSeek/Maya automatic CPU-lane selection on the restored 64GB system. These are unvalidated candidates; no runtime, model, guard or selected setting changed and no GPU test was started. The installed Qwen setup has a quant-specific budget restriction requiring a native launcher compatibility check. DeepSeek source warns against assuming partial RAM copies improve speed. See [research](evidence/HARDWARE-TUNING-RESEARCH-20261029.md) and [candidate evidence](evidence/validation-results/20261029-hardware-tuning-research.json).


## Latest: completed terminals close automatically — October 29

Harness and selector windows now close when the command finishes, including failures. Private transcripts and atomic exit-code receipts retain the results. Service viewers close after their own service stops; active work, router/DSH service processes, unknown state and unrelated terminals are preserved. Minimized/no-focus startup remains. All 207 CPU regressions and real PTY success/failure/service-stop checks passed; final project terminal inventory was zero. No model or guard setting changed and no GPU benchmark was repeated. See [terminal lifetime](evidence/TERMINAL-LIFETIME-20261029.md) and [verification](evidence/validation-results/20261029-terminal-lifetime.json).


## Latest: targeted 15% pressure guard and two-profile 64GB benchmark — October 29

Qwen/Strata and DeepSeek/Maya now use 15% full-memory-pressure thresholds, up from 10%, with the same 30-second active window and three-sample stop rule. All other profiles retain 10%. The 128/160 MiB/s SSD swap limits and every independent RAM/VRAM/thermal/telemetry guard remain unchanged, as do contexts, weights, precision, runtime pins, expert caches, swappiness 60, concurrency 1 and idle 600 seconds. Both profiles completed a warmup and three valid 128-output measured requests without a guard violation. Only Qwen/Strata and DeepSeek/Maya were repeated; HyperQwen, SGLang, GLM/Maya and DeepSeek/Strata rows are explicitly carried forward from their earlier October 29 records. This composite table is not a new six-profile matched run. See [report](evidence/BENCHMARK-PRESSURE-GUARD-64GB-20261029.md) and [numeric evidence](evidence/benchmark-results/20261029-pressure-guard.json). Workers are stopped; router idle; no GPU lock; DSH preserved; no fallback.


The earlier 10% stop records remain archived. Explicit model selection cleared the old invocation latches; neither profile has a new guard latch. Peak inference pressure was 0% for Qwen and 6.80% for Maya; the added allowance was not exercised in these short runs.

## Latest: four SSD profiles use 128/160 swap limits — October 29

Four SSD-streaming profiles now use bounded swap limits of 128 MiB/s writes and 160 MiB/s combined over 30 seconds. Dense and unknown profiles retain 1/8 MiB/s. All other resource guards, contexts, expert-cache settings, precision choices, runtime pins and model settings are unchanged. 2 of four SSD profiles completed three valid measured requests without guard violations on restored 64GB RAM. RAM remains DDR5-4200 MT/s across four 16GB DIMMs (61.3013GiB usable; 2100MHz DDR clock). The dense profiles were not repeated; their table rows carry forward the earlier October 29 full-RAM run. deepseek-maya did not pass: Sustained full-memory pressure during inference. Qwen reached three outputs but stopped on the unchanged pressure guard; its timings are diagnostic and no new passing median is selected. See [the new report](evidence/BENCHMARK-SSD-SWAP-64GB-20261029.md) and [numeric evidence](evidence/benchmark-results/20261029-ssd-relaxed-swap.json). The earlier DeepSeek/Maya guard failure and all prior measurements remain dated evidence; this speed screen does not repeat full-window quality qualification.


Workers are stopped; router idle; no GPU reservation; DSH preserved. Both pressure-stop latches are retained. No fallback was loaded. No benchmark work remains pending.

## Latest: all six current profiles benchmarked on 64GB — October 29

Firmware configured RAM speed is DDR5-4200 MT/s across four 16GB DIMMs
(equivalent DDR clock2100MHz); Linux sees61.3013GiB usable. No clock/BIOS change.
Five selected model/engine profiles completed one warmup and three valid
128-output fixed-fixture requests with current full-RAM caches and unchanged
guards. Fresh medians and ranges are in [the report](evidence/BENCHMARK-64GB-20261029.md)
and [numeric evidence](evidence/benchmark-results/20261029-full-ram.json); the registry
now points to five measured results and retains prior entries in history. DeepSeek/Maya failed its first measured request at5.31MiB/s swap writes above1MiB/s; no new speed median or pass is claimed. Its guard remains latched and source settings unchanged.
These approximately2.2K-input screens exclude model loading; they do not replace
full-window quality or long-duration qualification. Prior configurations/runs are
not paired controls for a RAM-only causal comparison. Source readiness/cleanup
corrections do not change model/runtime settings or the fixed measured fixtures.

## Latest: 64GB RAM restored — October 29

The owner confirmed hardware restoration. Linux sees 61.3013 GiB usable.
Saved full-RAM cache choices are restored: GLM 40 GiB, Strata DeepSeek 42 decimal
GB and Maya DeepSeek 8 GB warming with original mapped-expert mode. The newer
Maya binary/hash guard remains; its temporary 16 GiB file-cache target is inactive.
Qwen mapped experts/both GPUs and its separate 128/160 MiB/s swap allowance,
512 MiB native reserves, 2 GiB host floor, all independent guards, swappiness60,
concurrency one and idle600 remain unchanged. All six normal guarded startup/JSON
paths passed; the three cache restorations passed fresh reloads. No speed,
near-window, image or sustained benchmark was repeated. Older reduced-RAM
measurements retain their hardware/cache scope and are not current speed claims.
The daily 03:00 Toronto timer is resumed; next October30 03:00EDT. Router idle,
workers stopped, DSH preserved, no GPU reservation. See [restoration](evidence/FULL-RAM-RESTORATION-20261029.md).

## Latest: daily gated engine updates and qualified Qwen — October 29

The daily NVIDIA engine updater is installed and enabled for 03:00 local time
(America/Toronto), with no missed-night catch-up. Next run at installation:
October 30, 03:00 EDT. Six selected profiles are covered by independent components:
HyperQwen, heterogeneous SGLang, Strata Qwen, Maya GLM, Maya DeepSeek and Strata
DeepSeek. No engine was updated during setup. The read-only discovery found newer
sources for five components; discovery does not qualify them.

Production and candidate must pass matched speed, quality, near-window retrieval,
sustained generation, fresh reload and resource checks. Paired performance uses
the AMD 95% prefill/decode and bounded TTFT envelope. Patch drift, missing evidence,
failed production baselines or candidate gates block promotion. Durable preimages,
recovery-before-router ordering and exact reservation ownership protect existing
work. All 198 CPU regressions passed. See [schedule and gates](DAILY-ENGINE-UPDATE-POLICY.md)
and [daily ledger](DAILY-ENGINE-UPDATES.md).

Qwen Flash-Next now uses plain mapped experts and both GPUs at 32K, with its
qualified Qwen-only 128 MiB/s writes / 160 MiB/s combined swap allowance over
30 seconds. JSON/arithmetic/image, 29,450-token retrieval, separate 8,192-output
continuous generation (139.52s) and fresh reload passed. Other profiles retain
1/8 MiB/s swap limits. Independent guards and existing historical benchmarks are
unchanged. See [qualification](evidence/QWEN-RELAXED-SWAP-20261029.md).

DeepSeek/Maya retains its qualified 512 MiB reserve, 16 GiB periodic model-file
residency target and native 12 GB pinned hot cache. Reduced-RAM cache choices stay
temporary: full-RAM cache restoration still requires explicit hardware confirmation
and capacity verification. Older failure/pause/no-updater notes below are historical
and superseded for the specific configurations described here.

## Latest: current Qwen/Flash-Next reduced-RAM loading test — October 29

The unchanged normal Qwen/Flash-Next Strata preset was tested through the router
with the current guards. It failed during loading: native startup announced
about 47 GB of RAM experts and a 39.97 GiB expert arena; host available fell to 0.717 GiB
(free 0.408 GiB), below the 2 GiB supervisor floor. Peak temperature 42 C; no cgroup
high/max/OOM event. The RAM guard stopped it safely before readiness.

Loading swap peaked at 1.68 GiB, but this was not an active-inference swap stop:
no inference window was reached. JSON/image/retrieval/sustained/reload checks
were not reached. No speed benchmark was repeated;97.09 tok/s remains historical.

Source/cache/context settings and every guard remain unchanged. 44/48 GiB cgroup
limits and unlimited loading swap occupancy were read back. Router/DSH preserved,
worker stopped, router idle, no reservation/fallback. This is a current reduced-RAM
resident-allocation failure, not general incompatibility between Qwen and Strata.
The other five selections remain unchanged. Do not apply rejected pageable variants
or restore full-RAM settings without explicit human confirmation and Linux capacity
verification. Further cache tuning requires its own qualification.

See [current normal-profile test](evidence/QWEN-CURRENT-GUARDS-20261029.md) and
[numeric evidence](evidence/validation-results/20261029-qwen-current-guards.json).


## Latest: bounded DeepSeek/Maya cache qualifies at 512 MiB — October 29

DeepSeek/Maya passed at **512 MiB native VRAM reserve and unchanged 32,768-token context** on the 45.55 GiB reduced-RAM host. The selected temporary configuration combines a 16 GiB model-file cache target with a native 12 decimal GB pinned hot-expert cache. JSON, arithmetic, image, 29,467-input-token retrieval, 426.5s continuous generation, a fresh isolated process reload and two normal guarded loads all passed. Observed worker swap occupancy and swap read/write rates were zero.

The saved three-request screen measured **1.23 decode tok/s**, 42.5 prefill tok/s and 51.491s TTFT. Earlier full-RAM/historical rates remain preserved; no fresh paired 2,048 MiB control was produced, because the earlier reduced-RAM configuration failed its swap guard.

This supersedes the earlier unresolved DeepSeek/Maya reduced-RAM status only for
this qualified configuration. Other five selected settings/results remain unchanged;
Flash/Strata's earlier reduced-RAM failure remains unresolved. Native warming limits
did not bound demand mmap residency; the new controller targets clean model-file
residency, with overshoot possible between scans. Its qualified binary is hash-pinned.

The host 2 GiB floor, 46/48 GiB MoE worker budget, dense 512 MiB free-VRAM stop,
82 C thermal limit, owned swap/PSI/telemetry guards, swappiness 60, concurrency one
and idle 600s remain. Original native source/binary and archived preimages remain;
weights, precision and mathematical kernels are unchanged. Router idle, owned
workers stopped, no GPU reservation, DSH preserved and no fallback.

After explicit human RAM-restoration confirmation, verify Linux capacity, restore
appropriate full-RAM cache/prefill choices from preimages while preserving the
qualified VRAM reserve and guards, then verify normal guarded load/reload.
No timer or MemAvailable trigger.

See [demand-cache qualification and six selected results](evidence/MAYA-DEMAND-CACHE-20261029.md)
and [numeric evidence](evidence/benchmark-results/20261029-maya-demand-cache.json).


## Latest: DeepSeek/Maya 512 MiB follow-up rejected — October 29

Three additional DeepSeek/Maya 512 MiB candidates were rejected: disabled warming/prefetch,
256-token prompt chunks, and a native 12 GB copied/pinned expert cache. All hit the
unchanged owned-worker swap-write guard (7.23, 4.29 and 6.03 MiB/s over ~30 seconds;
write limit 1 MiB/s). Smaller chunks completed warm-up but failed during the first
measured response. No cgroup high/max/OOM event occurred; the engine's generic
OOM suggestion is not evidence of an OOM kill. File-cache/anonymous reclaim
competition is consistent with the observations; exact kernel victim selection
was not isolated.

Nothing was applied. DeepSeek/Maya retains 2,048 MiB reserve, 32K, original cache/
prefill settings and historical benchmark. GLM/Strata DeepSeek 512 MiB selections
and dense RAM-cap removal remain unchanged. No runtime, precision, worker budget,
swappiness 60, host 2 GiB, thermal/swap/PSI/telemetry guard, idle 600s or concurrency
change. Trial workers stopped, GPU reservation released, router idle and DSH
preserved; no fallback. No passing 512 MiB setup was found in these tested controls.
Full-RAM cache restoration still requires explicit human confirmation and Linux
capacity verification.

See [DeepSeek/Maya follow-up](evidence/MAYA-DS4-VRAM512-FOLLOWUP-20261029.md) and
[numeric evidence](evidence/benchmark-results/20261029-maya512-followup.json).


## Latest: dense RAM caps removed; MoE reserve study — October 29

HyperQwen and SGLang no longer have the 30/36 GiB per-worker RAM caps.
Their normal guarded launches passed JSON and actual MemoryHigh/MemoryMax
infinity readbacks (cgroup memory.high/memory.max=max). Ownership enforcement,
host-available floor 2 GiB, dense free-VRAM floor 512 MiB, temperature 82 C,
active owned-worker swap/PSI/telemetry stops, swappiness 60, concurrency one and
idle unload 600 seconds remain. MoE worker RAM budgets are unchanged.
Forty-two CPU guard/ownership/budget/runtime checks passed; no dense speed or
context measurements were repeated.

GLM and both DeepSeek engines were tested with 512 MiB native VRAM allocation
reserves on the current reduced-RAM machine. Only profiles passing isolated
quality, near-window retrieval, sustained generation, fresh-process reload and
normal guarded loading were applied:

- deepseek-maya: 512 MiB candidate not applied; original 2,048 MiB reserve retained.
- glm-maya: 512 MiB reserve qualified and applied.
- deepseek-strata: 512 MiB reserve qualified and applied.

Native allocation reserves and the dense minimum-free-VRAM stop are different
controls. All model/cache/context choices were preserved, and prior benchmark
values remain historical evidence. Only applied candidates have new selected
measurements. The two early GLM/Strata connection failures occurred before engine
loading because the router cached the old dense-budget validator; corrected
trials supersede those setup failures. One idle router reload loaded the new
validator with no worker interrupted; DSH was preserved.

Final router idle, owned workers stopped and no GPU reservation; no fallback
restored. Next action: after explicit human DIMM-restoration confirmation, verify
Linux capacity, restore appropriate full-RAM cache values and verify guarded
loading. Preserve the separately approved dense cap removal, host reserve and
qualified VRAM selections unless the human revises them. No timer trigger.

See [qualification and current results](evidence/MOE-VRAM512-20261029.md) and
[numeric evidence](evidence/benchmark-results/20261029-moe-vram512.json).


## Latest: all profiles use 2 GiB host reserve — October 29

The human approved a **2 GiB host-available RAM floor across all six maintained
profiles**. The registry now explicitly selects 2 GiB for each profile; the common
reader also defaults to 2 GiB. Both dense and MoE supervisors use the selected
value, and the benchmark monitor records and follows the same per-profile floor.
This supersedes earlier Qwen-only 2 GiB / other-profile 8 GiB instructions.

Forty-one CPU checks passed, including both dense engines at the 2 GiB boundary,
below-floor stops, the unchanged 512 MiB VRAM boundary, thermal and swap stops,
worker budgets, intentional shutdown ownership and benchmark metric parsing.
Supervisor three-reading hysteresis, 82 C, all native VRAM reserves, worker
RAM/swap budgets, active swap/pressure/telemetry guards, swappiness 60, concurrency
one and 600-second idle unload are unchanged. No GPU models or benchmarks were
rerun. Model/cache/context settings and historical benchmark values are unchanged.

Normal workers were inactive; the new floor is read at their next launch. No
router/DSH restart or job cancellation occurred. Router idle, DSH preserved,
no GPU reservation and no fallback restored. The earlier Qwen/Maya reduced-RAM
failures remain unresolved; this policy change does not qualify those setups.

After explicit human confirmation that the RAM DIMM is restored, verify Linux
capacity, restore appropriate full-RAM cache values and validate normal guarded
loading. Preserve the separately approved 2 GiB reserve unless the human changes
that direction, along with unrelated router/Desktop improvements and credentials.
No timer or MemAvailable trigger.

See [all-profile reserve change](evidence/ALL-PROFILES-HOST-RESERVE2-20261029.md) and
[verification](evidence/validation-results/20261029-all-profiles-host-reserve2.json).


## Latest: Qwen host-RAM reserve 2 GiB — October 28

The human explicitly lowered Qwen/Strata host-RAM headroom from 8 GiB to **2 GiB**.
The normal supervisor now reads this Qwen-only selected floor from the registry;
all other five profiles retain 8 GiB. Eight new boundary/thermal/swap checks and
18 existing budget/swap/supervisor regressions passed (26 total). Three low
readings still stop the worker; swap/pressure/telemetry, VRAM reserves, temperature
82 C, RAM/swap budgets, swappiness 60, idle 600s and concurrency one are preserved.
No router or DSH restart was needed.

The full-pageable lcz.me candidate was retested with native and isolated host
headroom 2 GiB. It loaded 35.38 GiB pageable expert RAM (zero pinned), completed
three benchmark screens (53.29 decode tok/s median), then hit the unchanged swap
guard at 76.90 MiB/s reads plus 18.81 MiB/s writes over 30.46 seconds. This is a
rejected screen, not a qualified operating benchmark. **The failed lcz.me cache/
execution setup was not applied.** Native launch config, selected benchmark fields,
contexts and the other five profiles are unchanged.

Test worker stopped, GPU reservation released, router idle, DSH ownership preserved;
no fallback restored. Preimages are archived privately with hashes. See
[guard selection and retest](evidence/QWEN-HOST-RESERVE2-20261028.md) and
[numeric evidence](evidence/benchmark-results/20261028-qwen-host-reserve2.json).
Next action: after explicit human RAM-restoration confirmation, verify Linux
capacity, restore appropriate full-RAM caches and verify normal guarded loading.
Preserve this separately approved reserve selection and unrelated router/Desktop
changes unless the human changes that direction. No timer/MemAvailable trigger.


## Latest: lcz.me Qwen/Strata follow-up — October 28

The user requested qualification of the lcz.me pageable Qwen/Strata setup on the
current reduced-RAM machine, with application only after a pass. Both candidates
failed and **nothing was applied**. Full pageable residency needed 31.88 GiB for
CPU experts but only 30.51 GiB fit after native 8 GiB headroom. A bounded 28 GiB
pageable candidate, fixed 4096 prefill, seven workers, adaptation/PCIe sharing off,
1536 MiB VRAM reserve and no conversation cache loaded, then hit active owned-worker
swap protection at 92.35 MiB/s reads over 30.43 seconds. Its one completed measured
request does not establish a benchmark median or reliable operating performance.

Qwen context stays 32K. Canonical launch config, registry, runtime, all guards and
other five profiles are unchanged; the temporary GLM/Strata DeepSeek settings remain.
Worker stopped, GPU reservation released, router idle, DSH ownership preserved;
no fallback restored. Prior tests were preserved rather than repeated.

See [candidate settings and failure evidence](evidence/QWEN-STRATA-LCZ-20261028.md) and
[numeric results](evidence/benchmark-results/20261028-qwen-strata-lcz.json).
The next action is to await explicit human RAM-restoration confirmation, verify
Linux capacity, then restore appropriate full-RAM caches and verify normal guarded
loading. No timer/MemAvailable trigger, guard relaxation or unrelated rollback.


## Latest: reduced-RAM SSD qualification — October 28

2 of the four SSD-streaming profiles now have bounded qualification with one 16 GiB
DIMM removed (45.55 GiB usable): unchanged contexts, JSON/arithmetic, near-window
retrieval, supported images, sustained generation, fresh-process reload and normal
router loading. Qualified cache choices are deployed temporarily. This supersedes earlier
reduced-RAM caveats only for these selected settings and this
bounded workload; it does not establish multi-hour reliability or an exhaustive
cache optimum. Dense measurements were carried forward without retesting.

- `glm-maya`: 2.11 decode tok/s (-56.1% against saved full-RAM fixtures), 65,536 context; 231.1s continuous generation and fresh-process reload passed.
- `deepseek-strata`: 1.80 decode tok/s (-39.2% against saved full-RAM fixtures), 131,072 context; 381.1s continuous generation and fresh-process reload passed.

Comparisons use saved historical full-RAM fixtures, not a fresh paired full-RAM
control. Preserve swappiness 60, 512 MiB dense reserve, native MoE GPU reserves,
8 GiB host floor, 82 C temperature limit, unchanged worker budgets and active
swap/churn/pressure/telemetry guards, concurrency one and 600-second idle unload.
Normal validation finished idle; router and DSH ownership were preserved and no
fallback was restored. Original credential-redacted settings are archived privately
with hashes; raw credentials and study evidence stay local.

Restore the appropriate full-RAM cache settings only after explicit human
confirmation that the DIMM is restored and Linux capacity verification, followed
by normal guarded loading checks and selected-setting metadata updates. A rise
in MemAvailable or elapsed time does not trigger restoration. Preserve unrelated
router/desktop improvements, credentials, guards and independent speed history.

See [qualification and all six current results](evidence/REDUCED-RAM-20261028.md) and
[machine-readable evidence](evidence/benchmark-results/20261028-reduced-ram.json).

Unresolved on reduced RAM: `deepseek-maya`, `flash-next-strata`. Their original cache settings and historical full-RAM table values are retained; they may stop at the unchanged guards. No passing reduced-RAM operating configuration or reliable slowdown percentage was established for them.

Earlier dated qualification statements below remain historical evidence.

Read [README.md](../README.md) for standing policy, then
[the current takeover state](CURRENT-STATE.md) before acting. The registry is
`config/maintained-profiles.json`; historical measurements are evidence, not live
settings. Update these entry points, the benchmark ledger and both NVIDIA repos
after meaningful changes so another agent can resume without chat history.

Before yielding, record the objective, selected versus candidate settings,
completed verification, actual blockers, active jobs/locks, unfinished steps and
one concrete next action in the canonical takeover handoff. Verify both pushes
or record the exact outstanding sync step. Do not rerun completed GPU tests for docs.

Latest router update: bounded FIFO admission and separate backend transport are
deployed; one active operation/eight waiters. Same-model concurrency is NOT enabled:
all maintained engines are configured for one execution slot. Preserve that limit
until separate engine/resource/state-isolation qualification. 94 CPU regressions
and normal nonstream/SSE smoke passed; see docs/ROUTER-IMPROVEMENTS-20261028.md.
Desktop integration, all guards and DSH ownership remain unchanged.

Four qualified context upgrades and the approved lifecycle controls are deployed.
All six normal launch paths passed functional/limit checks. Actual GLM/dense idle
expiry and normal reload, plus isolated Strata idle/reload, are verified. No test
coordinator remains active. Maya sustained-swap qualification remains unresolved;
retain its guarded 32K setting and do not relabel short API success as qualification.
Do not repeat completed measurements. CURRENT-STATE.md records exact evidence.

The user accepted GLM 65,536 and Strata DeepSeek 131,072 despite the recorded
speed tradeoffs. Resource and near-window quality qualification still applies.
That historical no-loss gate is superseded by the shared proportional-tradeoff policy below.
The AMD repository is read-only reference for the requested gap audit; ask before
filling optional cross-repository feature/model gaps. No new unlock tests or
hardware changes are authorized by that audit.

The user approved three operational additions after context rollout: guarded
ten-minute idle unload, full lifecycle telemetry and manual candidate staging.
Do not ask again for those additions. Model coverage stays unchanged.

Read the [additional AMD parity task background](evidence/AMD-PARITY-HANDOFF-20261027.md)
as a dated backlog. CURRENT-STATE.md is authoritative for live jobs and completion.

The user approved unlimited worker swap occupancy with active churn protection.
The maintained guarded paths implement this; preserve RAM/GPU limits and consult
[the policy and rollout evidence](INFERENCE-SWAP-POLICY.md).

The latest user instruction supersedes the earlier VM10 trial approval: keep host
swappiness at 60. Do not launch or persist swappiness10. Continue remaining
qualification and deployment at 60 with the existing worker swap/churn guards.

## GPU unlock persistence after updates

As part of every kernel or NVIDIA driver update, automatically check that the
existing GPU unlock remains installed and configured for the next boot. Also
perform this check when resuming on a different kernel/driver version. Follow
[the update verification procedure](evidence/UNLOCK-SETUP-20261026.md#required-checks-after-kernel-or-nvidia-driver-updates).
Verify DKMS for the target kernel, GRUB targets and early initramfs loading; after
the user's next reboot, confirm successful unlock on both selected GPUs before
NVIDIA binds and record the running kernel/driver and boot evidence. Do not call
next-boot preparation post-boot verification. Keep incomplete/failed checks visible
in CURRENT-STATE.md. The user controls reboot; this requirement does not authorize
driver updates, new unlock benchmarks, firmware changes or switching unlock source.

The user subsequently requested OS-level automatic checks independent of agents.
The [health checker](GPU-UNLOCK-HEALTH.md) is installed and enabled. Boot and
package-update events run root-owned services without an agent. Initial boot and
update-hook audits passed. Inspect `gpu-unlock-health status --brief`, root-written
results and failed units rather than relying on this reminder. Preserve the
root-owned installed copy and event hooks; agents must not silently substitute
user-writable service code. Actual updates/reboots remain user-controlled.

## SGLang pipeline and recurrent-state study

The user-approved 34/30 and 36/28 pipeline splits failed the unchanged 1 GiB
GPU-headroom requirement. BF16 on 32/32 passed the tested quality checks but
showed only +0.9% decode with slightly slower prefill/TTFT. No candidate was
promoted. Retain 32/32 FP32 and HyperQwen as default; do not repeat these
completed settings or weaken the guard. See docs/SGLANG-TUNING-20261027.md.

## Isolated SGLang W4A8 study and temporary RAM maintenance

The user subsequently approved an isolated MLP-only W4A8 patch test. The final
compressed-tensors adapter activated exactly 128 decoder MLP projections and
passed 18 standalone GPU kernel checks plus JSON, arithmetic and 29,434-input
retrieval. Prefill improved 21.6% and TTFT 17.5%, but decode regressed 1.4%;
no production promotion. The first AutoRound-loader attempt was rejected by its
zero-activation audit before benchmarking; preserve that diagnostic evidence.
Retain the existing W4A16 SGLang package and HyperQwen default. See
docs/evidence/SGLANG-W4A8-20261027.md; candidate source/cache is private evidence.

One RAM stick is temporarily removed; Linux currently sees 45.55 GiB usable.
This dense study used fresh controls and retained all guards at swappiness 60.
MoE profiles have not been qualified on reduced RAM; check capacity and budgets
before any future MoE work. GPU unlock health reports VERIFIED after reboot.

## Heterogeneous TP2/MTP follow-up — October 28

The user accepted the W4A8 tradeoff and authorized an isolated heterogeneous
TP2/MTP study. The earlier decode regression is not a reason to reject that
accepted tradeoff. This authorization does not silently promote the fork.
The pinned fork, separate native runtime, reproducible local compatibility patch,
all startup failures and completed controls are recorded in
[the study report](evidence/SGLANG-HETERO-MTP-20261028.md). That study used a
1 GiB GPU-free guard (superseded by the user-approved 512 MiB floor below), 8 GiB host floor, 30/36 GiB worker limits, active swap-churn
protection and swappiness 60. No generic CPU weight offload is permitted.
The benchmark metric reader now counts one canonical TP replica after the final
PP stage; seven regression tests cover parallel-rank accounting. Do not recompute
historical measurements or repeat completed variants because the reader changed.

Final outcome: MTP3 qualified at 16K (84.63 decode tok/s, +32.51% over its
matched TP2 control; 14,686-input retrieval). Corrected MTP1/MTP3 failed 32K
GPU-headroom qualification. HyperQwen and normal worker were restored; no
experimental coordinator or GPU-LOCK remains. See CURRENT-STATE.md for details.

## Visible terminals and test cleanup — user direction, October 28

All backend and harness launches must have visible desktop terminals so the user
can monitor progress. Guarded services keep their resource limits; live terminal
consoles display their journals and redirected engine logs. Dense bounded launches,
router MoE launches, router startup and DSH web startup open consoles automatically.
A failed visible-console handshake must not silently fall back to a hidden launch.
Closing a console leaves the guarded service running; its stop command is printed.

Run every future benchmark/test coordinator through the visible minimized wrapper (use `--attention` only for an actual input/authentication step):
`python3 scripts/visible_terminal.py run --title "Test name" -- /absolute/command args`.
For custom worker units, open a console with `visible_terminal.py open --title
"Backend" --unit NAME.service --log /absolute/engine.log` before starting them.
Preserve dated logs/results as well as visible output. Do not run new harnesses
silently through detached API commands. Completed harness and selector terminals close automatically after the command exits,
including failures. Private transcripts and exit-code receipts retain the results;
do not wait for Enter merely to keep a finished terminal open.

Do not automatically reload HyperQwen after an isolated experiment. Unload the
owned test worker, release its reservation and report the idle state unless the
user explicitly requests a backend to be left running. HyperQwen's existing
catalog/default metadata is not permission to repeatedly reload it after tests.

## Standing repository publication authorization — October 28 clarification

The user explicitly authorized publication of all pending reports, handoffs,
experimental patches and visible-terminal changes to
`Biegle-W/linux-llm-nvidia-public`, and reaffirmed that both repositories and
Markdown documentation must always stay updated. Routine publication of reviewed, sanitized project reports, handoffs,
reference code and experimental patches is included in that standing direction;
do not ask for a separate approval after every study or implementation change.
Continue the existing export allowlist, privacy review, nonpersonal commits and
independent pushes. A platform automatic-review rejection is an external tool
restriction, not a user-requested approval policy. Describe it accurately and
never attribute that restriction to the user or bypass a rejection.

## Dense VRAM reserve update — October 28

The user explicitly lowered the dense GPU free-memory guard from 1,024 MiB to
512 MiB and authorized a visible-terminal TP2/MTP3 32K retest. The normal dense
supervisor and isolated retest share DENSE_GPU_FREE_MIB=512. Normal workers stop
after three low-headroom checks; isolated trials also require at least 512 MiB
at readiness. Swappiness stays 60; host reserve 8 GiB, worker RAM 30/36 GiB,
temperature 82°C, unlimited swap occupancy and active swap-churn guards are unchanged.
Earlier 1 GiB failures remain historical evidence under their original guard.
This approval does not promote the experimental fork or change the selected
engine settings. Future tests still run visibly and finish idle after cleanup.

The [512 MiB retest](evidence/SGLANG-MTP3-512MIB-20261028.md) passed at 32K: 82.79
decode tok/s, JSON/arithmetic and 29,434-input retrieval, minimum sampled free
VRAM 802/997 MiB. No production fork promotion; prior 1 GiB failures are preserved.
The visible test finished idle, with no automatic HyperQwen restoration.

## Desktop shortcut names — October 28

Managed Desktop shortcuts are named HyperQwen vLLM, SGLang, Strata and Maya,
without an LLM prefix. Their filenames omit that prefix too; the installer migrates
only project-owned legacy entries. Preserve DSH and unrelated shortcuts. CLI
llm-* command names remain unchanged. See network/README.md for current routing:
DSH/API model IDs select fixed engine profiles; the experimental TP2/MTP3 fork
now backs the maintained qwen27b-sglang profile after verified deployment.

## Latest: SGLang production deployment — October 28

The user explicitly deployed the fastest tested SGLang generation architecture:
TP2 + MTP3, decoder MLP W4A8, BF16 state/KV, one Mamba slot, 32K. It now backs
the existing qwen27b-sglang ID, shortcut and DSH provider. Earlier PP2/FP32 and
“no promotion” statements describe historical stages; do not restore PP2 as the
normal profile. Source/dependency pins are in config/sglang-runtime.json; the
normal launcher verifies hashes, import location and versions. env-sglang is still
an active general-dependency fallback; do not delete it. Source/caches are in
stable `runtimes/` paths, not dated trial folders. Previous source/settings were
archived privately at 733820f; keep only the retirement pointer in the active registry.

Fifty CPU regressions, normal-router streaming JSON/tool call, 29,434-input
retrieval, a 4,096-output, 39.62 s continuous check and a normal unload/reload check
passed. Four complete active swap windows had zero owned swap I/O. Keep the
512 MiB dense reserve, swappiness 60, all other guards and visible terminals.
The router supplies non-thinking defaults while preserving explicit overrides.
The original 82.79 tok/s qualification median is carried forward, not remeasured.
SGLang is intentionally selected after deployment; the ordinary 10-minute idle
unload still applies. HyperQwen was not restored and saved DSH defaults were not
changed. See docs/evidence/SGLANG-DEPLOYMENT-20261028.md and CURRENT-STATE.md.

## Context expansion authorization — October 28

The user authorized larger deployed SGLang context only without losing generation
speed. Preserve the512 MiB reserve, swappiness 60 and visible terminals. Use fresh
matched controls and confirmation, full KV capacity and near-window quality/resource
checks before promotion; do not equate a larger advertised limit with usable KV.
Current study evidence: data/sglang-context-20261028/. Keep both repositories and
Markdown documentation current and preserve previous benchmark attribution.

Context study completed: retain 32K. Fresh control 84.76 decode; 38K/36K screens
regressed 1.70%/1.49% and did not proceed to long-window qualification. Advertised 40K
backed only 40,760 KV tokens and was rejected before timing. No candidate qualified
for promotion or confirmation. These small screens do not prove other tuning is
impossible. Production settings/runtime are unchanged; router is idle after owned
cleanup. See docs/SGLANG-CONTEXT-20261028.md. Do not rerun rejected measurements
merely to refresh repositories or obtain a passing median.

## Latest user clarification — proportional context tradeoffs

The user accepts a proportional context/performance tradeoff; the prior strict
zero-generation-loss gate is no longer the acceptance rule for future work.
Assess percentage context gain against measured generation slowdown and report
both. The 38K screen offers 18.75% more allocated context for 1.70% slower generation;
36K offers 12.5% more for 1.49% slower. These screens remain unqualified for promotion:
tool/near-window quality and full-workload resource checks were skipped under the
old gate. 38K is the stronger next qualification candidate; no new speed result,
quality pass or context deployment is implied by this reassessment. Keep 32K until
qualification is complete. The 512 MiB reserve, swappiness 60 and visible terminals
remain mandatory; no further guard relaxation was authorized.

## Shared policy for every maintained engine/model — October 28

config/inference-policy.json is authoritative: automatic 600-second idle unload,
required visible terminals/lifecycle telemetry and proportional context/speed
tradeoffs requiring quality/resource qualification. Applies to all six profiles
across HyperQwen-vLLM, SGLang, Strata and Maya. Active/queued/loading/vision work,
reservations and unknown state defer teardown; health/model listing does not
refresh the timer. Next request reloads; do not preload a fallback model.

Router/native wrappers/lifecycle logger read the shared file. The installer now
preserves 600s on reinstall. Normal dense CLI enters router ownership; its marked
internal worker path avoids recursion while retaining original preflight/guards.
No contexts or model/cache settings changed. Preserve 512 MiB dense reserve,
swappiness 60, all RAM/thermal/swap guards and the reduced-RAM MoE caveats.
See docs/evidence/ALL-ENGINE-POLICY-20261028.md for coverage and actual idle/reload proof.


## Latest: SGLang 38K qualification completed, 32K retained — October 28

The user resumed 38,912 under the proportional context/speed policy. Isolated
GPU-only placement, W4A8/MTP audits and all four 38,912-token KV pools passed.
JSON/arithmetic, parsed tool call and tool-result roundtrip, 34,964-input retrieval
and 35,063-input full-history checks passed. A 34,973-input/3,072-output stream ran
for 163.28 s, including 135.81 s continuous generation. Sampled GPU free memory never
fell below 560/795 MiB; worker swap and active-window I/O were zero. Keep the existing
512 MiB reserve, swappiness 60, 600s idle policy and all other guards.

Normal-router retrieval and automatic request reload worked, but the reloaded
worker advertised 38,912 while all four KV pools backed only 37,501. The deployment
check rejected that shortfall and restored 32,768 in the maintained profile and
DSH web/headless providers. Saved DSH defaults were preserved. 39 CPU regressions
passed after correcting an old visible-console test fixture; production launcher
and guards were unchanged. A correct fenced tool answer was accepted using the
existing JSON convention; passed quality checks were reused rather than rerun.

The earlier 83.32 versus 84.76 decode medians remain saved fixed-input screens:
18.75% more capacity for 1.70% slower generation. No speed measurements were
repeated. Near 35K actual input, the long resource stream observed 22.61 decode tok/s, a different workload; this does not replace the fixed-input benchmark.
The failure is normal-reload KV coverage, not speed, OOM or an isolated guard stop.

Final router is idle, DSH active, no GPU-LOCK or test coordinator remains; visible
review consoles may remain open. No fallback model was restored. No context,
runtime, precision, budget or model coverage change remains deployed. Keep both
repos and this canonical handoff current. The 38K quality/resource checks are now
complete; the remaining blocker is reliable full-KV backing on normal reload.
Next action: investigate startup memory/capacity variability without relaxing
guards; do not repeat completed speed screens for luck. Reduced-RAM MoE/Maya
sustained-swap caveats remain separate unresolved work. See [qualification](evidence/SGLANG-38K-QUALIFICATION-20261028.md).


## Latest: automatic engine switch closes only its backend — October 28

Normal model/engine selection drains an active API reply, stops the previous
recognized guarded worker, verifies resources released and starts the new one.
Backend consoles now follow the worker invocation and close on stop/switch;
completed Desktop selection launchers no longer remain waiting for Enter.
Only the registered backend viewer is signaled after path/mode/unit validation.
Router, DSH, harness/review consoles and unrelated processes remain. Protected
GPU-LOCK owners block selection; their reservations are never removed by switching.

A real SGLang 32K→HyperQwen 56,320 switch completed a 512-token active stream first,
closed old worker/viewer, opened the new backend console and passed API JSON.
Router/DSH invocations stayed unchanged. Normal unload closed the replacement
backend/viewer; final router idle, DSH active, no GPU-LOCK or coordinator. 53 engine/ownership
CPU regressions cover native busy/loading/vision, unknown state, ownership changes,
viewer PID reuse and protected harnesses. No new MoE loads or benchmarks.
Keep 512 MiB reserve,swappiness 60, 600s idle and all other guards; SGLang remains 32K.
See [engine switching verification](evidence/ENGINE-SWITCHING-20261028.md). Next action: follow the next user task;
do not repeat completed GPU qualification or restore a fallback automatically.


## Historical: all-terminal minimization — October 28 (superseded October 31)

The earlier all-terminal minimization preference is superseded: only backend
monitors default to minimized. Attention/authentication tasks, tests and selectors
open in front and activate their owned windows. The shared launcher still uses
the SHA256-pinned project-local XTerm runtime; backend startup remains native-iconic.
No global desktop focus-policy setting is changed.
System packages and inference environments were not modified. Setup is reproduced
with scripts/install_visible_terminal_runtime.py and config/terminal-runtime.json.

All four engine shortcuts use Terminal=false and the shared selector. The selector
now opens in the foreground for user interaction; backend monitors remain minimized. Successful selectors close after
readiness; failures remain available for inspection. Native engine readiness prints
a web URL instead of activating a browser. Explicit UI opening remains user-controlled.
Backend-only auto-close and protected router/harness ownership rules remain.

A live window-manager audit verified initial Iconic,hidden and not-active state for
the test harness, router, DSH and actual SGLang backend. The real SGLang Desktop
shortcut passed API JSON; router/DSH invocations stayed unchanged during selection.
The DSH service was not restarted when its viewer was migrated. Router was activated
once while idle to load the launcher change. 53 engine/ownership regressions passed;
no benchmark, driver, precision, budget or context change. Final router idle, DSH active,
no GPU-LOCK. Dense 512 MiB, swappiness 60, 600s idle and other guards remain unchanged.
See [switching and minimized-window evidence](evidence/ENGINE-SWITCHING-20261028.md).

## Route and engine notes, November 15 to December 12, 2026

- **Dec 12:** Paired DSH checks reuse the baseline proof per profile. The installed Maya MMQ test and builder select the reference by CUDA capability. Both GPUs passed the original tolerance. [Runbook](ENGINE-UPDATE-RUNBOOK.md)
- **Dec 12:** Maya 1.2.14 (`7feea0ab`) passed the short DSH and unload checks on GLM, DeepSeek and Hy4. The GLM MMQ test used the V100 reference on Ampere. Selecting the MMA reference in a diagnostic copy resolved the mismatch on both cards without changing the kernel or tolerance. [Maya 1.2.14 and the GLM kernel investigation](evidence/MAYA-1214-20261212.md)
- **Dec 12 (earlier):** Maya 1.2.13 (`b770796`, first install from the reduced build and through the fixed `engine_update.py`) and HyperQwen `055c7de`; all four entries pass the short DSH check. One Maya build test (`glmd_mmq_ids_test`) failed on both cards. See the investigation above. [Evidence](evidence/ENGINE-UPDATES-20261212-DAILY.md)
- **Dec 11 (evening):** `scripts/engine_update.py` fixed (owner: "Yes"): a hands-on swap is no longer rolled back by the recovery that its own after-check starts, and `commit` fails when production does not hold what the swap installed. 12 new tests; no runtime change. [Ledger](DAILY-ENGINE-UPDATES.md)
- **Dec 11:** HyperQwen environment rebuilt at `f7230da` (two JSON encoder packages added upstream; vLLM 0.34.0 and patches unchanged); `qwen27b-hyperqwen` passes twice at 63.5 tok/s. [Evidence](evidence/ENGINE-UPDATES-20261211-DAILY.md)
- **Dec 11:** NVIDIA driver 620.73.04 (a system update at 03:01, owner's reboot at 07:09; unlock VERIFIED): every route but the pinned Qwen4 passes the short DSH check on it. Maya 1.2.11 (`fd5ebf6`) installed by hand; all three Maya entries pass. The first swap with `scripts/engine_update.py` was undone by the updater's recovery; reinstalled with pre-images. [Evidence](evidence/ENGINE-UPDATES-20261211-DAILY.md)
- **Dec 10:** daily engine run (validation test only): only HyperQwen had a new commit (`bb2bfed`, Qwen4 files only; Qwen3.8 patch stack and requirements identical), so its pin moved without a rebuild and `qwen27b-hyperqwen` passes the short DSH check (63.5 tok/s). Maya, Strata and sglang unchanged. [Ledger](DAILY-ENGINE-UPDATES.md)
- **Dec 9:** Strata 0.2.29 (control 0.1.78; engines unchanged) promoted, all four Strata entries pass. `flash-next-strata` had stopped loading because the December 5 clean-up removed the staging folder holding its Qwen engine 0.1.65; restored from the signed package and moved to `runtimes/strata-qwen/` (`config/flash-next-strata-runtime.json`). HyperQwen pin moved to `b5f89fb` without a rebuild (upstream only moved folders). [Evidence](evidence/ENGINE-UPDATES-20261209-DAILY.md)
- **Dec 9:** daily engine run (validation test only; the server was off on December 8): Maya 1.2.9 (`5353726`; Qwen4 engine work only) installed by hand; `glm-maya`, `deepseek-maya` and `hy4-flash-maya` pass the short DSH check at the same speed. [Evidence](evidence/ENGINE-UPDATES-20261209-DAILY.md)
- **Dec 7:** daily engine run (validation test only): Maya 1.2.5 (`0131599`; Qwen4 engine speed and refusal ablation, small DeepSeek, Hy4 and server fixes) installed by hand; `glm-maya`, `deepseek-maya` and `hy4-flash-maya` pass the short DSH check at the same speed. Strata, HyperQwen and sglang unchanged. [Evidence](evidence/ENGINE-UPDATES-20261207-MAYA-125.md)
- **Dec 7:** **Tela MiniMax H3 added as a desktop entry** at the owner's request ("add the Tela entry"), after a same-day trial. Tela v0.5.1 `tela serve` runs on the 3080 Ti only, with the Tela-only host-RAM streaming exception. Weights (44.8 GB) moved from the trial folder to `models/tela-h3` on SATA, and ffmpeg is pinned under `runtimes/tela`. The engine is tracked in `daily-update.json`; v0.5.4 is available and not installed. Validation passed: 1024² image and 512x288 clip with audio through the API, both byte-identical to the trial outputs. In the trial, DiT sampling was 2.8x (1024²) and 2.0x (2048²) faster than the ComfyUI `minimax-h3-image` entry, which stays. [Entry](evidence/TELA-H3-ENTRY-20261207.md) · [Trial](evidence/TELA-H3-TRIAL-20261207.md)
- **Dec 7:** `qwen4-35b-strata` moved to a Strata 0.2.28 source build with pull request #7797 and the DFlash2 drafter (owner: "switch both"). Side test on the same prompts, medians of 3: chat 212 against 197 tok/s, agent 381 against 321, prefill 4,305 / 7,261 against 2,947 / 4,907 at 4K / 16K. Strict DSH check passed: prompt read 3,792 tok/s (2,734), first token 1.62 s (2.17), decode 132.1 tok/s on its short tool call (153.0). Seppia 0.5.0 was tried on the 3080 Ti alone and is slower here. Still pinned; the 0.2.27 release stays for rollback. [Evidence](evidence/QWEN4-STRATA-DFLASH2-20261207.md)
- **Dec 6:** daily engine run (validation test only): Maya 1.2.1 (`6c46c34`; adds a Qwen4 engine no entry here uses) installed by hand; `glm-maya`, `deepseek-maya` and `hy4-flash-maya` pass the short DSH check (`deepseek-maya` 7.9 against 8.4 tok/s, warning). Strata, HyperQwen and sglang unchanged. [Evidence](evidence/ENGINE-UPDATES-20261206-MAYA-121.md)
- **Dec 5:** `kolibri-llamacpp` retired at the owner's request ("retire Kolibri 1.1 and Ripple-65B from both server"; Ripple-65B only ran on AMD). Registry entry, pinned llama.cpp runtime manifest and launcher, the shared llama.cpp worker code (no route uses llama.cpp any more), guards, launcher, DSH listing and tests removed; the shared API name `kolibri-1.1-llamacpp` is gone from `benchmarks/shared/models.json` (six shared models now). Saved web-client selections move to `qwen27b-hyperqwen`. The 53.4 GB GGUF (`models/engine-tests/kolibri-1.1-gguf`, SATA) and the PR 32891 build under `runtimes/llamacpp-manual/` were deleted the same day at the owner's request (about 51 GB freed on SATA). Afterwards the hub and router were restarted: `/v1/models` lists the ten remaining names and none of the retired ones, and `kolibri-1.1-llamacpp`, `kolibri-llamacpp` and `ripple-65b-vllm` get `model_not_found` (HTTP 404). Validation test on `inkling-strata` passed after the stale active-model state left by the restart was cleared with the owned unload (owner: "fix them"). [KOLIBRI-RETIRED-20261205.md](evidence/KOLIBRI-RETIRED-20261205.md)
- **Dec 5 (later):** HyperQwen moved to `ecec722` (vLLM 0.34.0) on the owner's word ("switch hyperqwen"): int8 MLP activations now run through Humming (`--hf-overrides`, as upstream's launchers do) instead of the removed Marlin int8 path; same weights. Short DSH check passed at the same speed (63.4 against 62.7 tok/s). [Evidence](evidence/HYPERQWEN-ECEC722-HUMMING-20261205.md)
- **Dec 5:** daily engine run (validation test only): Strata 0.2.29 (control 0.1.78; no new Linux CUDA engine) promoted, every Strata entry passes at the same speed. HyperQwen `ecec722` (vLLM 0.34.0) did not load: vLLM 0.34 removed `VLLM_MARLIN_INPUT_DTYPE`, which the profile uses for int8 activations; rolled back to `cb84f44` (passes, 62.7 tok/s). [Evidence](evidence/ENGINE-UPDATES-20261205-DAILY.md)
- **Dec 4:** `qwen4-35b-strata` moved from the PR #7774 build to the Strata 0.2.27 release (owner: "yes, update both"): signed q4_lite CUDA 13 engine 0.1.74 and control 0.1.74.4, same weights, flags and MTP. Strict DSH check passed; first token 2.17 s (2.40), decode 153.0 tok/s (139.5). Still pinned. [Evidence](evidence/QWEN4-STRATA-0227-20261204.md)
- **Dec 4:** daily engine run (owner: latest versions every day, validation test only): Strata 0.2.25 (control and `strata-inkling` 0.1.73; Hy4 engine unchanged; `flash-next-strata` keeps Qwen engine 0.1.65), Maya 1.1.94 and HyperQwen `cb84f44` (environment rebuilt) installed by hand; every touched entry passes the short DSH check at the same speed (`hy4-flash-maya` generation 16.0 against 20.0, warning). [Evidence](evidence/ENGINE-UPDATES-20261204-DAILY.md)
- **Dec 4:** `qwen4-35b-strata` added at the owner's request: Qwen4-35B-A3B UD-IQ4_XS on the Strata pull request 7774 build (`ac85058`, engine 0.1.73), MTP spec 2, both cards, int8 K/V, 131,072 context, NVMe (56.79 GB). NVIDIA-only extra route in the shared model list. Validation through the router: 5,724-token prompt read at 2,509 tok/s, first token 2.40 s, 139.5 tok/s generation, tool call and follow-up passed, owned unload. Pinned outside the signed Strata updates. [QWEN4-35B-A3B-STRATA-ENTRY-20261204.md](evidence/QWEN4-35B-A3B-STRATA-ENTRY-20261204.md)
- **Dec 4:** two test types on both servers (owner): the **validation test** (the paired short DSH check with owned unload, minutes per entry) runs after every engine update, new model, new weights or route setting change; **quality tests** (shared rank tier as main ranking, short tool-use test as tool-calling ranking, gBench's six cases, mix test, archived 390-item test) run only when the owner asks. [Shared tests](../benchmarks/shared/README.md#tests)
- **Dec 4:** Rank tier on all ten other enabled routes (owner: "go"), one after another through the router, 12:43-16:33 UTC, no route skipped. Common checkpoint 75: the Qwen3.8 routes lead at 62, Inkling last at 27 (22 unreadable double answers). [RANK-TIER-ALL-ROUTES-20261204.md](evidence/RANK-TIER-ALL-ROUTES-20261204.md)
- **Dec 4:** The rank tier is shared with the AMD server and is the main quality ranking on both (owner: "they should be the same"); first run here `qwen4-35b-strata`: 21/30 core, 32/45, 101/144 in 6.4 minutes; short tool-use test 56.2, gBench 6/6. [QWEN4-QUALITY-20261204.md](evidence/QWEN4-QUALITY-20261204.md)
- **Dec 2:** Strata 0.2.24 installed by hand (control 0.1.72, `strata-inkling` 0.1.72 with FP8 K/V by default); the `.strata` Hy4 engine is unchanged (the release's Hy4 work is a new GGUF path for other weights) and `flash-next-strata` keeps Qwen engine 0.1.65 (0.1.72: 57.1 and 54.6 against 69.0 tok/s). All four Strata entries pass the short DSH check and gBench 6/6 at the same speed. [Strata](evidence/ENGINE-UPDATES-20261202-STRATA-0224.md)
- **Dec 1:** Maya 1.1.89 installed by hand for all three Maya entries; all pass the short DSH check and gBench 6/6 at the same speed (`hy4-flash-maya` first token 39.1 s settled; generation 16.2 against 20.5 tok/s on a measuring start, warning). Both Maya patches applied with line offsets only. Strata, HyperQwen and sglang unchanged. [ENGINE-UPDATES-20261201-MAYA-1189.md](evidence/ENGINE-UPDATES-20261201-MAYA-1189.md)
- **Nov 30:** Strata 0.2.23 (control 0.1.70, `strata-inkling` 0.1.71; no new Linux Qwen or Hy4 engine) and Maya 1.1.86 installed by hand; all seven Strata and Maya entries pass the short DSH check and gBench 6/6 at the same speed (`hy4-flash-strata` generation 27.8 against 24.1, `hy4-flash-maya` first token 39.9 against 142.8 s). Both Maya patches applied with line offsets only. The gBench check now asks for the shared API name of each route; since November 26 it failed before running a case on every route whose shared name differs from the route id. [Strata](evidence/ENGINE-UPDATES-20261130-STRATA-0223.md) · [Maya](evidence/ENGINE-UPDATES-20261130-MAYA-1186.md)
- **Nov 26:** ComfyUI 0.46.0 installed by hand in both the image and video trees (owner's request), with the new bundled web page (frontend 1.59.6) and templates; PyTorch unchanged. All image and video checks pass at the same speed, images and the Wan entry byte-identical. [ENGINE-UPDATES-20261126-COMFYUI-046.md](evidence/ENGINE-UPDATES-20261126-COMFYUI-046.md)
- **Nov 26:** the router's `/v1/models` now lists the model names shared with the AMD server ([`benchmarks/shared/models.json`](../benchmarks/shared/README.md#api-names)), for example `qwen3.8-27b-vllm` for `qwen27b-hyperqwen` and `deepseek-v4.1-flash-maya` for `deepseek-maya`, with the registry id in a `route` field. Requests take either name, and responses carry the name the client sent. The registry, the hub, launchers and DSH keep the ids in the table above, and `hy4-flash-maya` keeps its name. Live after a restart of `nvidia-model-router.service` and `nvidia-model-hub.service`.
- **Nov 26:** models and benchmarks aligned with the AMD server (owner: same models and benchmarks on both; different weights are fine). New [`benchmarks/shared/`](../benchmarks/shared/README.md), byte-identical in both repos: the shared model set (7 models on both; `hy4-flash-maya` stays as an NVIDIA-only route), the benchmark definitions and `check_shared.py`. The short tool-use item list from `~/quality-eval-build/quality/fast/manifest.json` is committed there and the AMD server now uses it. Nothing changed on this server and nothing was run on the GPUs. [QUALITY-FAST-TEST-PLAN.md](QUALITY-FAST-TEST-PLAN.md)
- **Nov 26:** The new mix quality test (36 items: knowledge, maths, code, following instructions, reasoning, tool calls; 15-minute limit for smaller models, 30 for larger) ran live on all ten routes. Every route finished inside its limit (longest `hy4-flash-maya`, 18 of 30 minutes) and scored all items, but the form is too easy to rank these models: scores 85.6-97.2, no pair separated, 24 of 36 items right on every route. The ranking stays on the short tool-use test. [QUALITY-MIX-TEST-PLAN.md](QUALITY-MIX-TEST-PLAN.md) · [results](evidence/MIX-TEST-LIVE-20261126.md)
- **Nov 26:** Strata 0.2.22 and Maya 1.1.81 installed by hand after the owner rebooted into kernel 7.0.0-44 (an unattended Ubuntu update had left the GPU unlock check pending). Control 0.1.69 and `strata-inkling` 0.1.69 promoted at the same speed; `flash-next-strata` stays on Qwen engine 0.1.65 because 0.1.69 generates 13-17% slower on two runs. All three Maya entries pass; `hy4-flash-maya` generated 13.4 against 16.1 tok/s on one run (warning, just below its earlier low of 13.5). [Strata](evidence/ENGINE-UPDATES-20261126-STRATA-0222.md) · [Maya](evidence/ENGINE-UPDATES-20261126-MAYA-1181.md)
- **Nov 25:** Retired weights deleted at the owner's request: the `flash-next-iq4xs-strata` UD-IQ4_XS checkpoint and pack (95.2 GB, NVMe) and the `inkling-llamacpp` GGUF and projector (17.25 GB, SATA). NVMe now has 205 GB free, SATA 554 GB. No enabled route changed. [STORAGE-POLICY.md](STORAGE-POLICY.md)
- **Nov 25:** Short tool-use test rerun on all ten enabled routes through the router (owner's request), all 49 items scored for each. New order by best route per model: deepseek-maya 70.3, qwen27b-sglang 67.2, hy4-flash-strata 58.5, glm-maya 49.3, inkling-strata 47.5, kolibri-llamacpp 41.8, flash-next-strata 40.6. Largest moves: GLM 60.4 to 49.3 and Inkling 59.3 to 47.5 (fewer episodes passed); DeepSeek on Maya now leads at 70.3. [SHORT-TEST-RERUN-20261124.md](evidence/SHORT-TEST-RERUN-20261124.md)
- **Nov 24:** The short tool-use test is now the quality ranking (owner's decision); the 390-item test is archived. Every model is scored on the same 49 items, so `hy4-flash-maya` now shows 45.6 (it showed 43.3 on the 55-item larger-model scale). [WEBSITE-SUMMARY.md](WEBSITE-SUMMARY.md)
- **Nov 24:** `kolibri-llamacpp` added at the owner's request: Kolibri 1.1 Q5_K_M on the llama.cpp pull-request build from the trial, same settings, engine pinned until the merge. Router checks pass: tool call and follow-up, gBench 6/6, owned unload. The web-client prompt reads at about 520 tok/s because llama-server splits it at checkpoint boundaries (plain prompts 1,316 tok/s); generation 43 tok/s on longer answers. [KOLIBRI-1.1-ROUTER-ENTRY-20261124.md](evidence/KOLIBRI-1.1-ROUTER-ENTRY-20261124.md)
- **Nov 24:** Kolibri 1.1 Q5_K_M trialled on a separate llama.cpp build from pull request 32891 (no router entry). Both cards, experts of 10 layers on the GPUs and the rest in RAM, 131,072 context: prompt reading 1,030-1,230 tok/s, generation 44 tok/s short and 11 tok/s at 111K (CPU-bound sparse-attention masks), recall correct to 119K, tool calls and follow-ups pass. Short tool-use test 41.8 thinking off, 60.0 at medium; it rarely makes parallel calls. [KOLIBRI-1.1-TRIAL-20261124.md](evidence/KOLIBRI-1.1-TRIAL-20261124.md)
- **Nov 24:** Maya 1.1.78 installed by hand for all three Maya entries; GLM and DeepSeek pass at the same speed. `hy4-flash-maya` now spends 5-7 minutes measuring a prompt route on every start (first token 209 s against 116 s in the short check, generation 16% faster); its first start failed the owned unload during that measurement and passed on the re-run. [ENGINE-UPDATES-20261124-MAYA-1178.md](evidence/ENGINE-UPDATES-20261124-MAYA-1178.md)
- **Nov 24:** Strata 0.2.21 installed by hand: control 0.1.67, `strata-inkling` 0.1.67 (prompt reading 8% faster, first token 3.4 against 4.8 s) and `strata-hy4` 0.1.67 (same speed) promoted; the Qwen engine stays at 0.1.65 because 0.1.67, like 0.1.66, slows `flash-next-strata` 11-12%. [ENGINE-UPDATES-20261124-STRATA-0221.md](evidence/ENGINE-UPDATES-20261124-STRATA-0221.md)
- **Nov 24:** `flash-next-iq4xs-strata` retired at the owner's request; `flash-next-strata` (IQ3_XXS) stays the only Flash-Next entry. The larger quant was about 40% slower at writing (43.5 against 69.5 tok/s) with no measurable quality gain. Saved web-client selections move to `flash-next-strata`; its 88 GB checkpoint and 1.4 GB pack stay on NVMe as unused weights. [FLASH-NEXT-IQ4XS-RETIRED-20261124.md](evidence/FLASH-NEXT-IQ4XS-RETIRED-20261124.md)
- **Nov 24:** `inkling-strata` added back at the owner's request, now on both cards with 131,072 context (Strata `strata-inkling` 0.1.66, layer split), and `inkling-llamacpp` retired (its 17.25 GB GGUF stays on SATA, unused). Router checks pass: prompt reading 1,989 tok/s, generation 66 tok/s, gBench 6/6. Short tool-use test 59.3 (llama.cpp entry: 32 of 40 single-turn items, 1 of 9 episodes). [INKLING2-MINI-STRATA-ENTRY-20261124.md](evidence/INKLING2-MINI-STRATA-ENTRY-20261124.md)
- **Nov 23:** Engine updates now also run the six chat-template and tool-call cases of gBench's Golden Set (`scripts/gbench_template_check.py`, about 3-45 s after warm-up). Baseline: all 10 entries pass 6/6. [GBENCH-TEMPLATE-CHECK-20261123.md](evidence/GBENCH-TEMPLATE-CHECK-20261123.md)
- **Nov 23:** Strata 0.2.20 installed by hand: control 0.1.66 and the Hy4 engine 0.1.66 promoted; the Qwen engine stays at 0.1.65 because 0.1.66 broke `flash-next-iq4xs-strata` on its first prompt and slowed `flash-next-strata` 12-14%. Inkling 2 Mini retested on the new `strata-inkling` 0.1.66: on both cards with the new layer split it holds 128K context and writes 55-71 tok/s (llama.cpp entry 41-44); not added as an entry yet. [ENGINE-UPDATES-20261123-STRATA-0220.md](evidence/ENGINE-UPDATES-20261123-STRATA-0220.md)
- **Nov 23:** At the owner's request `bolt-llamacpp` was retired and its 22.0 GB IQ2 GGUF (`models/engine-tests/bolt-iq2`, SATA) deleted. The Inkling SQ-10 Strata weights (11.1 GB, NVMe) left by the dropped `inkling-strata` entry were deleted too. Saved web-client selections of Bolt move to `qwen27b-hyperqwen`.

- **Nov 23:** `hy4-flash-maya` (the [Hy4 Maya-L trial](evidence/HY4-FLASH-MAYA-L-TRIAL-20261122.md) setup) added as a text entry at the owner's request. It passed the router checks once its soft memory cap was lifted to the hard limit, at the owner's choice: load 386 s, tool call and follow-up, 13.1 tok/s generation, owned unload. Its short tool-use test scored 43.3 and was cut short by the memory-pressure guard at minute 30. An `inkling-strata` entry ([Inkling SQ-10 trial](evidence/INKLING2-MINI-STRATA-TRIAL-20261122.md)) was added and dropped at the owner's choice: the web client keeps 4,096 tokens free beyond its ~7K-token prompt, so it needs about 11.5K of context, and the 12 GB card holds 8K at most.
- **Nov 22:** Inkling 2 Mini tried on Strata 0.2.19's new own engine (SQ-10 pack, 3080 Ti alone). It writes 64-72 tok/s and reads 2,100 tok/s (the llama.cpp entry: 41-44 and 810) but holds only an 8K context on the 12 GB card; 16K and 32K run out of VRAM and the two-card mode writes 3 tok/s and crashed. [INKLING2-MINI-STRATA-TRIAL-20261122.md](evidence/INKLING2-MINI-STRATA-TRIAL-20261122.md)
- **Nov 22:** Hy4-Flash tried on Project Maya's own engine (Maya-L, 162.5 GB on the SATA SSD) across both cards, at the owner's request. It writes 11-13 tok/s against 18-22 on the Strata entry, reads a 127.9K-token prompt at 163 tok/s against 272, uses the same 80-83 GiB of RAM and took 12-14 minutes to start in the trial. Only 1-9% of the experts fit on the two cards. [HY4-FLASH-MAYA-L-TRIAL-20261122.md](evidence/HY4-FLASH-MAYA-L-TRIAL-20261122.md)
- **Nov 22:** Both Flash-Next entries tuned on Strata 0.2.19 after a source review and 37 A/B runs: `STRATA_PREFILL_CPU_SHARE_AUTO=1` reads a 5.7K-token prompt 18% faster on `flash-next-strata` (1,386 to 1,639 tok/s) and 39% faster on `flash-next-iq4xs-strata` (1,038 to 1,445). Generation is unchanged; ten other settings gave nothing or were worse. Most of the release's advertised gain needs a card above 16 GiB without a layer split. [FLASH-NEXT-0219-TUNING-20261122.md](evidence/FLASH-NEXT-0219-TUNING-20261122.md)
- **Nov 22:** `hy4-flash-strata` tested further at the owner's request. Through the router, at the 32K setting it had then: picture input, three long outputs (18.6-22.0 tok/s), a 12-turn conversation (later turns 1-3 s) and the 600 s idle unload all pass. The short tool-use test completed on the entry as served at 32K: all 55 items in 42 minutes, 33 of 40 single-turn, 4 of 15 episodes, score 57.9 on the shared scale (other entries 40.6 to 66.0). On a trial server 64K and 128K context both work: a 127.9K-token prompt was read at 274 tok/s (467 s). Through the router 128K with the engine default is stopped by the free-VRAM guard on long prompts; with the context memory reserved at start a 127.9K-token prompt passes (272 tok/s) but pictures of 1024 pixels and larger are refused. **The owner chose that setting: the entry now serves 131,072 tokens, small pictures only.** [HY4-FLASH-SQ96-TRIAL-20261122.md](evidence/HY4-FLASH-SQ96-TRIAL-20261122.md)
- **Nov 22:** `hy4-flash-strata` added as the tenth text entry, at the owner's request: Tencent Hy4-Flash 220B (Strata build SQ-96) with its own engine program, on the 12 GB card with all experts in RAM (worker at 79.8 GiB of the 87.77 GiB limit), 32K context, text and pictures, prompt reuse between turns on. Through the router it loads in 26 s and passes a chat request, a tool call with follow-up, the short check (211 tok/s prompt reading, 27 tok/s generation) and an owned unload. In the trial it generated 18-22 tok/s and read a 16.8K-token prompt at 270 tok/s. On the short tool-use test it was cut by the one-hour limit: 33 of 40 single-turn items correct, 5 of 15 episodes reached. While it is loaded only about 8 GiB of RAM is free, and the system disk is at 85% (158 GB of new files). [HY4-FLASH-SQ96-TRIAL-20261122.md](evidence/HY4-FLASH-SQ96-TRIAL-20261122.md)
- **Nov 22 (second run):** llama.cpp `b12631`, Maya 1.1.74 and Strata 0.2.19 installed by hand; all 16 short checks pass. `bolt-llamacpp`, both Maya entries and `hy4-flash-strata` run at the same speed. `flash-next-strata` generates about 4% faster (68.9 and 68.6 tok/s against 65.8); `flash-next-iq4xs-strata` was 5% slower on its one run (44.8 against 47.2). GLM now keeps 224 MiB more VRAM free per card (the upstream fix DeepSeek got in 1.1.73). Hy4 keeps its engine 0.1.64: Strata 0.2.19 has no newer CUDA 13 Hy4 package. Strata 0.2.19 also ships its own Inkling 2 Mini engine, not installed here. [ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md](evidence/ENGINE-UPDATES-20261122B-MAYA-1174-STRATA-0219-LLAMACPP-B12631.md)
- **Nov 22:** llama.cpp switched to the latest release, not only the stable one (owner's rule): the upstream check then read the newest published release, rolling builds included. `bolt-llamacpp` moved from main `19bc41d` to release `b12628` and passed twice at the same speed. [ENGINE-UPDATES-20261122-MAYA-1173.md](evidence/ENGINE-UPDATES-20261122-MAYA-1173.md)
- **Nov 22:** Maya 1.1.73 installed by hand for `glm-maya` and `deepseek-maya`; both pass at the same speed. GLM's engine is unchanged. DeepSeek gets upstream's fix for running out of VRAM after long use: it now keeps 192 MiB more free on each card. One local patch had to be re-anchored for the new source. Maya's Inkling engine still cannot use both cards or read the quant served here. [ENGINE-UPDATES-20261122-MAYA-1173.md](evidence/ENGINE-UPDATES-20261122-MAYA-1173.md)
- **Nov 22:** Added `inkling-llamacpp` as the ninth text entry on Unsloth's llama.cpp build, with 32K context and thinking always on. It loads through the router in 11 s and passes the short check (805 tok/s prompt reading, 42 tok/s generation) and an owned unload. On the short tool-use test it was cut by the 15-minute limit, as expected for a model that always reasons: 32 of 40 single-turn items correct, only 1 of 9 episodes reached. The larger `UD-Q4_K_XL` file (17.6 GB) and the drafter (0.4 GB), used by no entry, were deleted with the owner's yes; 17 GB of Inkling weights remain. [Inkling trial](evidence/INKLING2-MINI-TRIAL-20261121.md)

- **Nov 22:** disk cleanup with the owner's yes: 15 old engine-update folders under `data/`, old staged runtimes (Maya 1.1.58 to 1.1.70, Strata 0.2.14 and 0.2.15, two llama.cpp clones) and the Inkling trial build tree and download were deleted, about 58 GB; the system disk went from 74% to 68% used. Kept: the latest rollback folder per engine with the staged version it points at, and, at that point, all four Inkling weight files (two were deleted later the same day). Rollback now reaches one version back per engine.
- **Nov 22:** quality testing moved to a short tool-use test: 49 items in 15 minutes for smaller models, 55 items in 1 hour at most for larger ones, run only for new models and new weights. Existing entries are scored on it from their stored records, with no reruns: Qwen 27B 66.0 and 61.7, DeepSeek 64.7 and 63.5, GLM 60.4, Bolt 53.6, Flash-Next 47.4 and 40.6 (out of 100; one run separates only differences of 20-25 points). The 390-item ranking above stays as measured and is no longer extended. [QUALITY-FAST-TEST-PLAN.md](QUALITY-FAST-TEST-PLAN.md)
- **Nov 22:** the Inkling 2 Mini quality rerun on Unsloth's build with larger token limits was stopped by the owner at 111 of 390 items; the first run stands. On those 111 MMLU-Pro items the rerun had 97 correct against 82 in the first run. [INKLING2-MINI-TRIAL-20261121.md](evidence/INKLING2-MINI-TRIAL-20261121.md)
- **Nov 21 (afternoon):** second update of the day, asked for so the backends support Inkling 2 Mini: Maya 1.1.71 and then 1.1.72, Strata 0.2.18 and llama.cpp main `19bc41d` installed by hand. All 15 short checks pass at unchanged speed. `bolt-llamacpp` ran a main-branch commit ahead of the stable release 1.0.0, because Inkling support exists only there. [ENGINE-UPDATES-20261121B-MAYA-1172-STRATA-0218-LLAMACPP-MAIN.md](evidence/ENGINE-UPDATES-20261121B-MAYA-1172-STRATA-0218-LLAMACPP-MAIN.md)
- **Nov 21:** Inkling 2 Mini (Thinking Machines, 26B looped MoE) trial measured; it ran outside the router. Quality: 60.0% macro on the 390 items with thinking on (cannot be turned off), which would sit seventh of nine, between `flash-next-strata` and `glm-maya`; 95 of 131 misses are answers cut off at the token limit, nearly all while still reasoning, so it is not like for like and not in the ranking table. Speed: 24-27 tok/s on production llama.cpp (12.8 after a 19.6K prompt), 41-44 tok/s on Unsloth's llama.cpp build, 57-71 on short answers with its DSpark drafter but 38 on free writing. [INKLING2-MINI-TRIAL-20261121.md](evidence/INKLING2-MINI-TRIAL-20261121.md)
- **Nov 21:** Maya 1.1.70 and Strata 0.2.17 installed by hand. All five affected profiles pass. Maya is unchanged in speed. Strata brings a new engine (0.1.63, Strata's own code) to both Flash-Next entries: prompt reading is 9% faster, and **`flash-next-strata` generates about 20% slower in the short check (64.5-67.5 against 81-85 tok/s)** because upstream now leaves the route tail skip off for quality; `"env": {"STRATA_ROUTE_TAIL_SKIP": "7"}` in its preset would turn it back on (owner's decision, not made). ComfyUI `v0.46.0` is available and not installed. [ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md](evidence/ENGINE-UPDATES-20261121-MAYA-1170-STRATA-0217.md)
- **Nov 18:** Maya 1.1.67 installed by hand for `glm-maya` and `deepseek-maya`. Both pass at the same speed. It fixes GLM silently computing an expert with another expert's weights when part of the experts sit in RAM (this server's case), so `glm-maya` answers can differ from 1.1.65; DeepSeek's drafter experts are now placed by use. [ENGINE-UPDATES-20261118-MAYA-1167.md](evidence/ENGINE-UPDATES-20261118-MAYA-1167.md)
- **Nov 18:** `flash-next-iq4xs-strata` added: Flash-Next in the larger Unsloth UD-IQ4_XS-v31 quant, next to the IQ3_XXS entry (owner's choice to keep both; `flash-next-strata` is unchanged and stays the default). On 390 quality items it scored 65.5% against 62.0% for IQ3_XXS, a lead that is not statistically established, and it is slower: about 1,600 against 2,200 tok/s reading a 20K-token prompt and 81-94 against 109-128 tok/s writing on short prompts. Through the router it passed the short checks, a 113K-token retrieval, the DSH tool round trip and a fresh reload. Launch: `./scripts/start_model.sh qwen-iq4xs`. [FLASH-NEXT-IQ4XS-PROFILE-20261118.md](evidence/FLASH-NEXT-IQ4XS-PROFILE-20261118.md), [FLASH-NEXT-IQ4XS-TRIAL-20261117.md](evidence/FLASH-NEXT-IQ4XS-TRIAL-20261117.md)
- **Nov 16:** Strata 0.2.15 installed by hand for `flash-next-strata` (control 0.1.61; the engine stays 0.1.60). Same speed. It brings two server fixes: boolean tool arguments are returned as booleans, and requests arriving during a shutdown are refused cleanly. Also from Nov 16: every generated image and clip is now kept in `assets/samples/comfy/`. [ENGINE-UPDATES-20261116-STRATA-0215.md](evidence/ENGINE-UPDATES-20261116-STRATA-0215.md)
- **Nov 15:** MiniMax H3 Image added as a third image model (`minimax-h3-image`, launcher "ComfyUI MiniMax H3 Image"): 3-bit GGUF denoiser fully on the 3080 Ti, VAE on the 3080, and the 27 GB text encoder kept in system RAM and streamed through the 3080. That last part is an owner-approved exception to the all-on-GPU rule, for this model's encoder only. 1024², 2048² and 4096² pass (6, 13.5 and 58 s of sampling). The licence has territory limits. [MINIMAX-H3-IMAGE-20261115.md](evidence/MINIMAX-H3-IMAGE-20261115.md)
- **Nov 15:** Maya 1.1.65 and Strata 0.2.14 installed by hand after a review of the upstream fixes. All four profiles pass. Flash-Next reads prompts 4-5% faster; its generation measured 79-84 tok/s against 87 before (warning, inside the spread of earlier days). **Strata 0.2.14 no longer runs DeepSeek**, so `deepseek-unsloth-strata` stays on its 0.2.13 runtime and gets no further Strata updates. [ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md](evidence/ENGINE-UPDATES-20261115-MAYA-1165-STRATA-0214.md)
