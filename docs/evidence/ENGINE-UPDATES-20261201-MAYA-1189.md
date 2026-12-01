# Maya 1.1.89 installed by hand — December 1, 2026

At the owner's request ("run engine update on both server"), Project Maya was updated from v1.1.86 (`38f1b77fdf42`) to v1.1.89 (`c9f5560142fc`) for `glm-maya`, `deepseek-maya` and `hy4-flash-maya`. The GPU unlock check read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle and unloaded with both GPUs at 1 MiB before any GPU work.

The read-only upstream check found no other change: Strata v0.2.23, HyperQwen and sglang unchanged; ComfyUI, Mesh and GGUF pinned and current; Raylight 1.12.0 available but pinned (not installed); the Kolibri llama.cpp pull request head unchanged (`5f4d2228`, open).

## Review before the install

Release notes for v1.1.87 to v1.1.89 and the 45 commits since v1.1.86 were read first. What applies here:

- **GLM (`glm-maya`):** with part of the model in RAM, GLM keeps more experts in VRAM (#1347; upstream measures about 8% faster decode on one GPU; answers can differ from 1.1.86 on such layouts). The prompt prestage for several GPUs went in as a default in 1.1.88 and was made opt-in again before the tag (`MAYA_GLM_PRESTAGE`), so no net change. GLM keeps quoted `</think>` tags in reasoning (#1407). The DFlash2 CUDA-graph change (#1403) and the new drafting-window opt-ins (#1424, #1426) do not apply: `glm-maya` runs no DFlash2 drafter.
- **DeepSeek (`deepseek-maya`):** a stopped read no longer makes the next turn read the whole prompt again (#1272); a redundant routing-table zeroing at start is skipped (#1375). `MAYA_DS4_PEER_VMM` is a new opt-in for cards with a small BAR1, off by default and not set here.
- **Build:** a load crash with gcc 13 (a dangling initializer list in the lane-parity code, `std::length_error` at load) is fixed (#1416). No setting or CMake option was removed or renamed.
- **Not used here:** Inkling 2 (`maya-ik2`: new `IK2_RECENT`, `IK2_WLEND` defaults for small cards on Linux), EXL3 kernels, Windows-only fixes and the web page.

## Install

Staged with `scripts/update_builders.py` under `runtimes/maya-manual/v1.1.89-20261201/`. Both local patches (`maya-ds4-file-cache-target-v1173.patch`, `maya-qualification-v1178.patch`) applied with line offsets only (1 to 141 lines). The install kept the 355 private files; the source commit and binary hashes moved in `config/maya-glm-runtime.json`, `config/maya-unsloth-runtime.json` and `config/maya-hy4-runtime.json`. Pre-images and `rollback.sh`: `data/maya-update-20261201/`. Baselines, stage, swap and the after-checks ran as one detached chain with the idle gate before the swap.

## Checks

Short DSH check and gBench chat-template check, one profile at a time, GPUs at 1 MiB before and after. Single runs. The server had been rebooted about 40 minutes before the baselines.

| Profile | Version | Prompt reading (tok/s) | First token (s) | Generation (tok/s) | gBench |
|---|---|---:|---:|---:|---|
| `glm-maya` | 1.1.86 | 547.4 | 10.12 | 13.9 | 6/6 |
| `glm-maya` | 1.1.89 | 531.3 | 10.44 | 13.5 | 6/6 |
| `deepseek-maya` | 1.1.86 | 189.5 | 31.22 | 7.5 | 6/6 |
| `deepseek-maya` | 1.1.89 | 186.9 | 31.79 | 7.7 | 6/6 |
| `hy4-flash-maya` | 1.1.86 | 29.3 | 189.02 | 20.5 | 6/6 |
| `hy4-flash-maya` | 1.1.89 | 142.2 | 39.08 | 16.2 | 6/6 |

- `glm-maya` and `deepseek-maya` run at the same speed.
- `hy4-flash-maya`: the before-run was the first start after the reboot and measured its prompt route (5-7 minutes until the timing settles, since 1.1.78), so its first token of 189.0 s is that measurement; the after-run's 39.1 s is the settled path (39.9 s on November 30). Generation 16.2 against 20.5 tok/s on the measuring start, 17.0 on November 30's settled run: a warning, not a break (79%, single runs). All three entries passed their owned unload.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: all three entries load, call tools, follow up, pass gBench and unload, with no slowdown near the break line. Rollback: `data/maya-update-20261201/rollback.sh` (router idle) restores 1.1.86.
