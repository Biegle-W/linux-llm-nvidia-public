# Daily engine update — December 9, 2026

Owner's standing daily task: engines to the latest version, verified only by the short tool-call validation test (the short DSH check: one real tool call, tool result, follow-up, owned unload) on each touched entry, one at a time. No gBench and no quality ranking. The server was off from December 8, 02:36 (clean shutdown) until December 9, 14:25, so this run also covers December 8. The GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before each step.

Upstream check (`--check-only`): Maya, Strata and HyperQwen had new revisions. sglang unchanged; comfyui `v0.47.0`, raylight `1.12.0` and tela `v0.5.18` review-required, not installed; mesh and gguf pinned-current; `qwen4-35b-strata` pinned and not touched.

## Maya 1.2.9

| Component | From | To | Result |
|---|---|---|---|
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `0131599a9178` (v1.2.5) | `5353726f4643` (v1.2.9) | **promoted**; both local patches applied with line offsets only |

Review: 1.2.6 to 1.2.9 are work on the separate Qwen4 engine `maya-qwen4moe` (multi-GPU layer split, AMD and Intel kernels, a separate MTP drafter file, GSQ-RCO quants, fixes) plus `maya.py`, setup and `serve/server.py` changes for it. No GLM, DeepSeek or Hy4 kernel source changed and no setting was renamed. No entry here runs the Qwen4 engine. `maya-ds4-file-cache-target-v1173.patch` (offsets 1, 21, 62) and `maya-qualification-v1178.patch` (offset 563) apply without fuzz.

Staging: `runtimes/maya-manual/v1.2.9-20261209/`. Pre-images and `rollback.sh`: `data/maya-update-20261209/`. Raw numbers: [20261209-maya-129.json](validation-results/20261209-maya-129.json).

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `glm-maya` | 534.5 → 528.4 | 10.38 → 10.49 | 14.0 → 14.2 |
| `deepseek-maya` | 186.2 → 190.0 | 31.75 → 31.23 | 7.9 → 8.1 |
| `hy4-flash-maya` | 30.5 → 142.2 | 181.19 → 39.06 | 18.9 → 16.6 |

- `hy4-flash-maya`: the before-run measured its prompt route (first start after the boot, 181 s first token), as on December 4, 6 and 7. Settled runs give 16.0-17.0 tok/s; 16.6 is in that range.
- The three Maya runtime configs carry the new source commit and binary hashes; `maya-hy4` from the same build as the installed `serve/server.py`.
- The checks ran headless and detached over SSH. Serving left idle and unloaded.

**Promoted**: every Maya entry loads, calls its tool, follows up and unloads, at the same speed. Rollback: `data/maya-update-20261209/rollback.sh` (router idle).

## Strata 0.2.29

| Component | From | To | Result |
|---|---|---|---|
| Strata (`flash-next-strata`, `inkling-strata`, `hy4-flash-strata`, `deepseek-unsloth-strata`) | `e654c31512de` (v0.2.28, control 0.1.75.0) | `3f72fa282604` (v0.2.29, control 0.1.78) | **promoted**; control only |

Review: 0.2.29 is control work (app and Terminal fixes, a quoted `</think>` parser fix, Qwen4 `.strata` tiers and their MTP sidecar, a STOP sent right after a GEN line is no longer lost). The release tag carries control 0.1.77; the signed feed of the release (sequence 154) names control 0.1.78, the Qwen engine 0.1.73, `strata-inkling` 0.1.73 and `strata-hy4` 0.1.67 for Linux CUDA 13, the same engine packages as before (manifest hashes checked against what is installed). So only the control changes: `flash-next-strata` keeps Qwen engine 0.1.65, `deepseek-unsloth-strata` its frozen engine. Feed and control verified with upstream's signing code. `serve/server.py` passed through the idle-policy transform; the three private presets have the same hashes before and after the install except the Flash-Next preset's `cwd`.

Staging: `runtimes/strata-manual/0.2.29-20261209/`. Pre-images and `rollback.sh`: `data/strata-update-20261209/`. Raw numbers: [20261209-strata-0229.json](validation-results/20261209-strata-0229.json).

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `flash-next-strata` | 1224.1 → 1267.5 | 4.71 → 4.56 | 64.3 → 69.0 (second run 64.9) |
| `inkling-strata` | 2131.9 → 2129.2 | 3.34 → 3.34 | 65.6 → 65.5 |
| `hy4-flash-strata` | 210.9 → 212.5 | 26.73 → 26.52 | 26.2 → 21.9 (second run 27.9) |
| `deepseek-unsloth-strata` | 28.0 → 28.5 | 5.71 → 5.82 | 12.0 → 11.9 |

- `hy4-flash-strata` generated 21.9 tok/s on the first run after the install and 27.9 on a second one, against 26.2 before: run-to-run spread, as on December 2 (22.6 then 25.6).
- `flash-next-strata`: its before-run is the one taken after the repair below, while the Maya build was compiling.

**Promoted**: every Strata entry loads, calls its tool, follows up and unloads at the same speed. Rollback: `data/strata-update-20261209/rollback.sh` (router idle).

## flash-next-strata: engine restored, then given its own folder

The first baseline of the day failed on production: `flash-next-strata` did not load. Its Qwen engine 0.1.65 lived in the staging folder `runtimes/strata-manual/0.2.19-20261122/packages/qwen` and its expert profile in the old control folder `runtimes/strata-terminal/terminal/0.1.51/data/`; both were removed with other old staging and control folders by the December 5 clean-up of unused builds, which did not know a live route ran from them. The route had last passed that morning.

- Restored by running the original November 22 staging script again (`data/flash-next-engine-restore-20261209/`): the same `strata-engine-0.1.65-linux-x86_64-cuda-cuda13.tar.gz` from the v0.2.19 release, checked against that release's signed feed and its signed manifest; `strata` reports 0.1.65. The expert profile is byte-identical in every control version on disk (`8f59b4aa8873`), so a copy went back to the old path. The route passed again: 64.3 tok/s (68.0 on December 5).
- Then the engine and the profile got a home of their own, `runtimes/strata-qwen/` (like `runtimes/strata-hy4/` and `runtimes/strata-inkling/`): a file-for-file identical copy, the private preset repointed (pre-image and `rollback.sh` in `data/flash-next-engine-pin-20261209/`), the files recorded in `config/flash-next-strata-runtime.json` and a `PINNED.md` beside them. Check from the new paths: pass, 64.9 tok/s. The three runs of the day gave 64.3, 69.0 and 64.9.
- Other routes checked for files in staging or old-version folders: none of the enabled routes has one. `config/qwen4-35b-strata-runtime.json` still names `runtimes/strata-manual/0.2.27-qwen4-20261204` (the folder exists); the vision reader of `flash-next-strata` is the `strata-vision` binary in Strata's own component store (engine 0.1.50), outside the repo.

## HyperQwen b5f89fb: no rebuild

`ecec7220618a` → `b5f89fbe1ab5` moves the Qwen3.8-27B track into `qwen3.8/` (renames) and adds a Qwen4 track. The parts the environment is built from are unchanged: the git trees of `patches/` and `docker/` are identical before and after the move (`6f1f33585a8d`, `b20c869c576b`), `scripts/int8_overrides.py` is the same blob, and `kvarn/` differs only in its README. A rebuild would produce the environment that is installed, so the pin moves without one; the current environment passed the day's check (63.3 tok/s, 63.4 on December 5). `scripts/update_builders.py` now finds the track under `qwen3.8/` when it is there, for the next real update.
