# Strata 0.2.24 installed by hand — December 2, 2026

At the owner's request ("the latest version of strata is optimized for hy4"), Strata was updated from v0.2.23 to v0.2.24 (`70ac2f24647c`, signed feed sequence 140). The GPU unlock check read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before any GPU work.

| Component | From | To | Result |
|---|---|---|---|
| Control (serves every Strata entry) | 0.1.70 | 0.1.72 | **promoted**; the local idle-reservation patch applies to the new `server.py` |
| `strata-inkling` (`inkling-strata`) | 0.1.71 | 0.1.72 (`de049c2208cb`) | **promoted** |
| `strata-hy4` (`hy4-flash-strata`) | 0.1.67 | unchanged | the feed names the same CUDA 13 package (manifest `274631d3…`); passes under control 0.1.72 |
| Qwen engine (`flash-next-strata`) | 0.1.65 | unchanged | engine 0.1.72 tried: generation 57.1 and 54.6 tok/s against 69.0 on 0.1.65 under the new control; kept 0.1.65 |
| DeepSeek on Strata | v0.2.13 | unchanged | frozen; passes under control 0.1.72 |

## Review before the install

The v0.2.24 release notes, the 317 commits v0.2.23..v0.2.24 and the signed feed were read first. What applies here:

- **Hy4.** The Hy4 work in this release is a new Hy4-Flash **GGUF** path (AngelSlim's Q4_K_M with MTP, 2 files, 165 GB; `strata launch --family hy4-flash`), with Strata's own clean-room kernels (MLA latent attention, prompt GEMM, decode matvec, CPU expert rows) and no ggml. It is NVIDIA-only and terminal-only and needs about 128 GB of free RAM. It does not run the `.strata` SQ-96 files that `hy4-flash-strata` serves: the release notes say the Hy4 engine for `.strata` files (0.1.67) has no changes, and the feed's CUDA 13 `strata-hy4` entry still points at the v0.2.21 package with the installed manifest hash. Moving to the GGUF path would be a new model and new weights, outside an engine update; it was not done.
- **Inkling engine 0.1.72.** The K/V cache is now FP8 by default on NVIDIA (`--kv auto`). The RTX 3080 Ti and 3080 have no FP8 hardware; upstream measured 0.9-2.3% lower decode on an RTX A6000 and changed text, and `--kv fp16` restores 0.2.23's answers. `inkling-strata` names no `--kv`, so it takes the new default. Also merged: Inkling end-token batch drain (#7246), architecture detection from the config (#7321), the UD-Q8_K_XL preset no longer refused as DeepSeek (#7042). The first K/V cache of a single request now grows through CUDA virtual memory (#6770).
- **Qwen engine 0.1.72.** Upstream: 50.0 → 52.1 tok/s on an A6000 (IQ3_S, MTP 4, median of 4), an opt-in `--deterministic`. Tried on `flash-next-strata` before moving its preset (see below).
- **Control `server.py`.** Thinking-level requests with 2 slots reuse the chat prompt; serve-side Inkling fixes above. No sampling-default change; `STRATA_ROUTE_TAIL_SKIP` unchanged.
- **Not for this hardware:** RTX 50 fast-mode changes, the Windows CUDA 12 package, R9700 (gfx1201) kernels and `--fast-kernels`, Metal, SYCL, the new app.

All packages were verified against the signed feed with upstream's signing code and staged under `runtimes/strata-manual/0.2.24-20261202/`. Pre-images and `rollback.sh`: `data/strata-update-20261202/`. The install changed only the planned preset fields (the Flash-Next working folder and the Inkling program path); the Hy4 preset hash is unchanged (`a611d062361c` before and after). After the Qwen trial the Flash-Next preset was put back on engine 0.1.65 and is byte-identical to the post-install file.

## Checks

Short DSH check (one real tool call, tool result and follow-up, owned unload) and the gBench chat-template check, one profile at a time, GPUs at 1 MiB before and after.

| Profile | Version | Prompt reading (tok/s) | First token (s) | Generation (tok/s) | gBench |
|---|---|---:|---:|---:|---|
| `flash-next-strata` | 0.2.23 (control 0.1.70, engine 0.1.65) | 1,242.7 | 4.65 | 65.1 | 6/6 |
| `flash-next-strata` | 0.2.24 (control 0.1.72, engine 0.1.65) | 1,270.6 | 4.55 | 69.0 | 6/6 |
| `flash-next-strata` | control 0.1.72, Qwen engine 0.1.72 (trial) | 1,170.7 / 1,170.3 | 4.95 / 4.94 | 57.1 / 54.6 | 6/6, 6/6 |
| `inkling-strata` | 0.1.71 | 2,130.2 | 3.36 | 66.8 | 6/6 |
| `inkling-strata` | 0.1.72 (FP8 K/V default) | 2,127.0 | 3.35 | 65.7 | 6/6 |
| `hy4-flash-strata` | control 0.1.70 (engine 0.1.67) | 209.9 | 26.82 | 26.0 | 6/6 |
| `hy4-flash-strata` | control 0.1.72 (engine 0.1.67), two runs | 210.3 / 210.9 | 26.84 / 26.71 | 22.6 / 25.6 | 6/6, 6/6 |
| `deepseek-unsloth-strata` | control 0.1.70 (engine 0.1.59) | 27.8 (prompt reuse) | 5.96 | 11.8 | 6/6 |
| `deepseek-unsloth-strata` | control 0.1.72 (engine 0.1.59) | 28.3 (prompt reuse) | 5.97 | 12.2 | 6/6 |

- `inkling-strata` generation 65.7 against 66.8 (-1.6%) matches upstream's FP8 K/V cost on cards without FP8 hardware; not a break.
- `hy4-flash-strata` generated 22.6 tok/s on the first run under the new control and 25.6 on the repeat; its engine is unchanged. 22.6 is just under its earlier low (23.7 to 27.9 since November 21); the repeat is inside that range. A warning, not a break.
- Qwen engine 0.1.72 is 17-21% slower on this entry, as every Qwen engine since 0.1.66 has been (12-17%); `flash-next-strata` keeps engine 0.1.65.
- The after-swap run stopped once after Flash-Next with "unlock not verified": unattended upgrades were installing user-space packages (git, sqlite, rsync and others; no kernel or driver) at 06:23. The check read VERIFIED again at once and the remaining three entries were run from there.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: every Strata entry loads, calls tools, follows up, passes gBench and unloads, at the same speed. Rollback: `data/strata-update-20261202/rollback.sh` (router idle) restores 0.2.23.
