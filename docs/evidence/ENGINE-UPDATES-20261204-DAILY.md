# Daily engine update — December 4, 2026: Strata 0.2.25, Maya 1.1.94, HyperQwen cb84f44

Owner, December 4: "update the engines to the latest version for both servers. this should be a daily task, verify them only through the short tool call validation test, not the long quality test". Validation test only: the short DSH check (one real tool call, tool result, follow-up, owned unload) on each touched entry, one at a time; no gBench (a quality test since December 4) and no quality ranking. The GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before each step. The engines were checked against upstream first (`--check-only`): sglang unchanged; comfyui `v0.47.0` and raylight `1.12.0` pinned (review-required); mesh and gguf pinned-current. `qwen4-35b-strata` (added today by another task) is pinned and was not touched. Another task read Qwen4 weights from this disk over the LAN from about 10:50 UTC, during the Maya after-checks and the HyperQwen run.

| Component | From | To | Result |
|---|---|---|---|
| Strata control (every Strata entry) | 0.1.72 (v0.2.24) | 0.1.73 (v0.2.25, `781d7d55abe3`, feed sequence 141) | **promoted** |
| `strata-inkling` (`inkling-strata`) | 0.1.72 | 0.1.73 (`5fc48465d8f7`) | **promoted** |
| `strata-hy4` (`hy4-flash-strata`) | 0.1.67 | unchanged | the feed names the same CUDA 13 package |
| Qwen engine (`flash-next-strata`) | 0.1.65 | unchanged | engine 0.1.73 tried: 57.1 against 64.8 tok/s; kept 0.1.65 |
| DeepSeek on Strata | v0.2.13 | unchanged | frozen; passes under control 0.1.73 |
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `c9f5560142fc` (1.1.89) | `cacbe736262f` (v1.1.94) | **promoted**; both local patches applied |
| HyperQwen (`qwen27b-hyperqwen`) | environment from `80cf059` (pin `3d6c954`) | `cb84f44aafdf` | **promoted**; rebuilt at the owner's go ("do all of them") |

## Review before the install

- **Strata 0.2.25.** Control and the Qwen and Inkling engines 0.1.73; a new Ling-3.2-Air engine (no entry here). Inkling starts with a 128K context unless told otherwise and keeps a conversation that leaves memory on disk (up to 8 GB, on by default for NVIDIA cards); the elastic K/V cache works for one request slot. The `.strata` Hy4 engine is unchanged. Upstream's RTX 3090 rows: same speed, identical answers against 0.2.24. Strix Halo MTP and Intel changes do not apply.
- **Maya 1.1.94** (237 commits): GLM verify-window fixes at generation end and role tokens at boundaries, opt-in GLM batched routing and fused KDA (off), DeepSeek opt-in pipelined decode across a layer split, Hy4 thread-safety fixes and two-pass `hc_fin`/rmsnorm kernels on more of the GPU (same bits), Intel Arc preview. No setting renamed.
- **HyperQwen cb84f44** (22 commits): serving-side changes are the terminal request-progress logging (`terminal-request-progress.patch`, `envs.py`) and the benchmark client (`bench-probe-errors.patch`, `benchmarks/serve.py`); an LSA bucket fix (the `hyperqwen_lsa` package is not installed here); launcher and Turing changes production does not use. Same vLLM 0.33.0 wheel; pip upgraded the environment from `docker/requirements.txt`.

Staging: `runtimes/strata-manual/0.2.25-20261204/`, `runtimes/maya-manual/v1.1.94-20261204/`, `runtimes/hyperqwen-manual/cb84f44-20261204/`. Pre-images and `rollback.sh`: `data/strata-update-20261204/`, `data/maya-update-20261204/`, `data/hyperqwen-update-20261204/`. Baselines: `data/engine-update-20261204/`.

## Checks (short DSH check, single runs unless stated)

| Profile | Before | After | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---|---|---:|---:|---:|
| `flash-next-strata` | 0.2.24 | 0.2.25 (engine 0.1.65) | 1,252.9 → 1,270.6 | 4.60 → 4.54 | 63.2 → 64.8 |
| `flash-next-strata` | | control 0.1.73, Qwen engine 0.1.73 (trial) | 1,169.3 | 4.95 | 57.1 |
| `hy4-flash-strata` | 0.2.24 | 0.2.25 (engine 0.1.67) | 211.7 → 212.3 | 26.62 → 26.57 | 24.3 → 26.0 |
| `inkling-strata` | 0.1.72 | 0.1.73 | 2,133.6 → 2,130.5 | 3.33 → 3.34 | 65.8 → 65.6 |
| `deepseek-unsloth-strata` | control 0.1.72 | control 0.1.73 | 27.8 → 28.1 (prompt reuse) | 5.96 → 6.02 | 12.2 → 12.3 |
| `glm-maya` | 1.1.89 | 1.1.94 | 532.4 → 535.9 | 10.40 → 10.35 | 13.7 → 14.1 |
| `deepseek-maya` | 1.1.89 | 1.1.94 | 189.1 → 187.8 | 31.42 → 31.74 | 8.4 → 8.5 |
| `hy4-flash-maya` | 1.1.89 | 1.1.94 | 28.9 → 138.2 | 191.19 → 40.56 | 20.0 → 16.0 |
| `qwen27b-hyperqwen` | `80cf059` environment | `cb84f44`, two runs | 2,093.8 → 2,089.7 / 2,095.4 | 2.80 → 3.01 / 2.79 | 62.9 → 62.6 / 62.8 |

- `hy4-flash-maya`: the before-run measured its prompt route (first start of the day, 191 s first token); after the swap the timing was settled (40.6 s). Generation 16.0 against 20.0 tok/s is a warning; it ran 16.2-17.0 tok/s on December 1 and November 30.
- Qwen engine 0.1.73 is 12% slower on `flash-next-strata`, as every Qwen engine since 0.1.66; the preset was put back on 0.1.65 and is byte-identical to the post-install file.
- The Hy4 preset hash is unchanged (`a611d062361c`).
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: every touched entry loads, calls its tool, follows up and unloads, at the same speed. Rollback: each `data/<engine>-update-20261204/rollback.sh` (router idle).
