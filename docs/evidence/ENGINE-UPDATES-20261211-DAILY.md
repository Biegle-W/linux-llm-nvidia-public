# Daily engine update — December 11, 2026: NVIDIA driver 620, Maya 1.2.11

Owner's standing daily task, validation test only (short DSH check: one real tool call, tool result, follow-up, owned unload), one entry at a time.

## Driver 620.73.04

At 03:01 a system package update installed the NVIDIA 620 userspace (620.73.04) beside the loaded 615.71.09 kernel module: `nvidia-smi` failed with a driver/library mismatch and the GPU unlock read PENDING REBOOT VERIFICATION, so no GPU work was started. The owner rebooted at 07:09 ("I'll reboot it myself"). After it: both cards on 620.73.04, kernel module 620.73.04, unlock VERIFIED, router idle.

Every route was checked on the new driver before or without an engine change:

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `flash-next-strata` | 1238.0 | 4.66 | 67.6 |
| `inkling-strata` | 2118.7 | 3.35 | 65.6 |
| `hy4-flash-strata` | 211.5 | 26.71 | 24.0 |
| `deepseek-unsloth-strata` | 27.6 | 6.02 | 12.1 |
| `qwen27b-sglang` | 2206.9 | 2.79 | 60.1 |
| `qwen27b-hyperqwen` | 2082.0 | 2.81 | 63.4 |

All in their usual ranges (December 9: flash-next 64-69, inkling 65.5, hy4-flash-strata 21.9-27.9, deepseek-unsloth 11.9, HyperQwen 63.3). `qwen4-35b-strata` is pinned and was not run.

## Maya 1.2.11

| Component | From | To | Result |
|---|---|---|---|
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `5353726f4643` (v1.2.9) | `fd5ebf62706e` (v1.2.11) | **promoted**; both local patches applied with line offsets only |

Review: 1.2.10 and 1.2.11 are mostly the Qwen4 engine (FITQ 4.0 bpw, hot experts in VRAM). For the entries here: GLM's fast path launches its multi-GPU kernels cooperatively against grid-barrier decode freezes (#1545); DeepSeek changes its expert store, pool, prompt memory and vision reader; Hy4 setup defaults to a Q3_K MTP draft block for new installs (the installed BF16 block stays). `serve/server.py` now reads the idle-unload time through `idle_unload_setting()`, so `scripts/native_idle_policy.py` accepts that line as well as the old one (commit `84c9dbe`); the first staging stopped on the old anchor after its build, the second passed.

Staging: `runtimes/maya-manual/v1.2.11-20261211b/`. Pre-images and `rollback.sh`: `data/maya-update-20261211b/`. Raw numbers: [20261211-maya-1211-driver-620.json](validation-results/20261211-maya-1211-driver-620.json).

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `glm-maya` | 536.1 / 522.5 → 537.3 | 10.33 / 10.60 → 10.32 | 14.0 / 13.8 → 14.0 |
| `deepseek-maya` | 185.1 / 190.5 → 187.5 | 32.05 / 31.20 → 31.75 | 8.1 / 8.3 → 8.4 |
| `hy4-flash-maya` | 143.4 / 142.4 → 140.3 | 39.05 / 39.31 → 39.98 | 21.6 / 21.6 → 16.1 |

Both columns left of the arrow are Maya 1.2.9 on the new driver (see below for why there are two runs).

- `hy4-flash-maya` generated 16.1 tok/s on the first run on 1.2.11 and 21.3 on a second one (first token 32.0 s), against 21.6 twice on 1.2.9: run-to-run spread between its two usual levels, not a slowdown.
- Installed hashes were recorded before the install and after the checks: the three binaries and `runtimes/project-maya` changed from the 1.2.9 to the 1.2.11 values of the build receipt (`data/maya-update-20261211b/hashes.txt`).
- The three Maya runtime configs carry the new source commit and binary hashes; `maya-hy4` from the same build as the installed `serve/server.py`.

**The first swap was undone by the unified update tool.** `scripts/engine_update.py swap` (added December 9) replaced the files at 07:23:40 and recorded a pending transaction owned by its own process, which then exits. The next step, `engine_update.py smoke --label after`, starts the updater, whose recovery sees a pending transaction with a dead owner and rolls it back; that happened at 07:23:41. The "after" checks therefore ran on 1.2.9 again (the second run in the table), and `engine_update.py commit` marked the already rolled-back journal as committed. Found because the repository showed no changed runtime config and the installed binary kept its old hash. The candidate tree, preserved as `runtimes/project-maya.rejected-tx`, was moved back into the stage (all receipt hashes verified) and installed with the December 7/9 method (`install.py` with pre-images and `rollback.sh`, no pending state). `engine_update.py` was not changed; until it is fixed, a swap done with it must be followed by its checks in a way that does not start recovery.

**Promoted**: every Maya entry loads, calls its tool, follows up and unloads on 1.2.11. Rollback: `data/maya-update-20261211b/rollback.sh` (router idle).

## HyperQwen f7230da

| Component | From | To | Result |
|---|---|---|---|
| HyperQwen (`qwen27b-hyperqwen`) | environment built from `ecec7220618a` (pin `bb2bfedbdfc0`) | `f7230da568fe` | **promoted**; environment rebuilt |

Review (`bb2bfed..f7230da`): mostly the Qwen4 track. For the Qwen3.8-27B track: `qwen3.8/docker/requirements.txt` adds `meteorjson==3.13.0` and `meteorjson-orjson==0.1.0`, a maintained fork that takes over vLLM's `orjson` imports (the JSON encoder of the responses); the patch stack is unchanged (64 patches + 4 KVarN); the upstream launchers now default the GDN state to bf16 (#487), which does not reach this server because the profile runs `bin/vllm` with its own flags. vLLM stays 0.34.0, PyTorch unchanged.

Staged with `scripts/engine_update.py stage` (the builder follows the `qwen3.8/` layout since December 9): 68 patch lines applied, none failed, no staging path left in `bin/`. Installed by renaming the environment folders (pre-image and `rollback.sh` in `data/hyperqwen-update-20261211/`), then two short DSH checks:

| Run | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| before (old environment, driver 620) | 2082 | 2.81 | 63.4 |
| after, first | 2194 | 2.67 | 63.5 |
| after, second | 2174 | 2.69 | 63.5 |

**Promoted**. Raw: [20261211-hyperqwen-f7230da.json](validation-results/20261211-hyperqwen-f7230da.json). Rollback: `data/hyperqwen-update-20261211/rollback.sh` (router idle).
