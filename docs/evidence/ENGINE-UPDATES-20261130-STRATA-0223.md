# Strata 0.2.23 installed by hand — November 30, 2026

At the owner's request ("run engine updates for both servers"), Strata was updated from v0.2.22 to v0.2.23 (`4560d0379348`, signed feed sequence 139). The GPU unlock check read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before any GPU work.

| Component | From | To | Result |
|---|---|---|---|
| Control (serves every Strata entry) | 0.1.69 | 0.1.70 | **promoted**; the local idle-reservation patch applies to the new `server.py` |
| `strata-inkling` (`inkling-strata`) | 0.1.69 | 0.1.71 (`8db8753d5585`) | **promoted** |
| `strata-hy4` (`hy4-flash-strata`) | 0.1.67 | unchanged | the feed names the same Hy4 package; passes under control 0.1.70 |
| Qwen engine (`flash-next-strata`) | 0.1.65 | unchanged | the release has no new Linux Qwen engine (the feed still names the 0.1.69 package from v0.2.22, which slowed this entry); passes under control 0.1.70 |
| DeepSeek on Strata | v0.2.13 | unchanged | frozen; passes under control 0.1.70 |

## Review before the install

The v0.2.23 release notes, the 256 commits v0.2.22..v0.2.23 and the issues filed since were read first. What applies here:

- **Linux packages:** control 0.1.70; `strata-inkling` 0.1.71 for CUDA 13 (the HIP, SYCL and Metal builds are 0.1.70); no new Linux Qwen engine (only Windows and Mac got 0.1.70, upstream issue #7506); `strata-hy4` 0.1.67 unchanged.
- **Inkling engine 0.1.71:** a large CUDA rewrite (DFlash 2 drafter, sm_120 FP4/FP8 paths, tensor-core attention, elastic KV). DFlash 2 replaces DSpark as the default drafter and needs an extra 0.55 GB file; it is never created with multi-GPU `--layer-split` (#7432, open). This entry runs `--layer-split` with `--draft off`, so drafting stays off as before. The sm_86 "fast mode" rows for the 3080 Ti and 3080 are unmeasured candidates and off by default. Cards under 24 GB now read pictures on the CPU (`--vision-reader` overrides it); this entry serves no vision file.
- **Control `server.py`:** Inkling slot routing (#7226; `STRATA_INKLING_KEEP_CHATS` now on by default), engine crashes reported as engine faults rather than RAM shortage (#7245), an opt-in tail role token for Inkling thinking (#7241). No sampling-default change.
- **Defaults and settings:** no setting was removed or renamed. `STRATA_ROUTE_TAIL_SKIP` is unchanged. `STRATA_DOT_X4` (CPU expert kernels) changed in the Qwen engine source, which is not installed here.
- **Open issues to watch:** Flash-Next decode stalls on 0.1.69/0.1.70 (#7468), prefill segmentation ending a turn early (#7526), a crash with `STRATA_PREFILL_CPU_SHARE_MAX=6144` on sm_86 (#7392; the default 3072 is used here).

All packages were verified against the signed feed with upstream's signing code and staged under `runtimes/strata-manual/0.2.23-20261130/`. Pre-images and `rollback.sh`: `data/strata-update-20261130/`. The install changed only the planned preset fields (the Flash-Next working folder and the Inkling program path); the Hy4 preset hash is unchanged.

## Checks

Short DSH check (one real tool call, tool result and follow-up, owned unload) and the gBench chat-template check, one profile at a time, GPUs at 1 MiB before and after. Single runs.

| Profile | Version | Prompt reading (tok/s) | First token (s) | Generation (tok/s) | gBench |
|---|---|---:|---:|---:|---|
| `flash-next-strata` | 0.2.22 (control 0.1.69, engine 0.1.65) | 1,246.2 | 4.64 | 68.7 | 6/6 (rerun after the harness fix) |
| `flash-next-strata` | 0.2.23 (control 0.1.70, engine 0.1.65) | 1,271.7 | 4.54 | 68.7 | 6/6 |
| `inkling-strata` | 0.1.69 | 2,135.9 | 3.43 | 66.8 | 6/6 |
| `inkling-strata` | 0.1.71 | 2,118.7 | 3.38 | 66.9 | 6/6 |
| `hy4-flash-strata` | control 0.1.69 (engine 0.1.67) | 212.6 | 26.52 | 24.1 | 6/6 |
| `hy4-flash-strata` | control 0.1.70 (engine 0.1.67) | 214.1 | 26.29 | 27.8 | 6/6 |
| `deepseek-unsloth-strata` | control 0.1.69 (engine 0.1.59) | 27.8 (prompt reuse) | 6.07 | 12.1 | 6/6 |
| `deepseek-unsloth-strata` | control 0.1.70 (engine 0.1.59) | 28.1 (prompt reuse) | 6.02 | 12.2 | 6/6 |

- Every entry runs at the same speed; `hy4-flash-strata` generation 27.8 against 24.1 tok/s is within its earlier range (23.7-27.9).
- **gBench harness fix.** The first before-run of gBench on `flash-next-strata` stopped before any case: since the shared API names of November 26, `/v1/models` lists `qwen3.8-flash-next-strata`, and gBench refused the route id as "not served by the endpoint" (a harness error, not a model result). `scripts/gbench_template_check.py` now passes the shared name from `benchmarks/shared/models.json` as gBench's served model id (route ids without a shared name are passed unchanged); every later run used it.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: every Strata entry loads, calls tools, follows up, passes gBench and unloads, at the same speed. Rollback: `data/strata-update-20261130/rollback.sh` (router idle) restores 0.2.22.
