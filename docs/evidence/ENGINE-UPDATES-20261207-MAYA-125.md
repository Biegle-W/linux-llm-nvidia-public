# Daily engine update — December 7, 2026: Maya 1.2.5

Owner's standing daily task: engines to the latest version, verified only by the short tool-call validation test (the short DSH check: one real tool call, tool result, follow-up, owned unload) on each touched entry, one at a time. No gBench and no quality ranking. The GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before each step.

Upstream check (`--check-only`): only Maya had a new revision. Strata (`e654c31512de`, v0.2.28), HyperQwen (`ecec7220618a`) and sglang unchanged; comfyui `v0.47.0` and raylight `1.12.0` pinned (review-required, not installed); mesh and gguf pinned-current; `qwen4-35b-strata` pinned and not touched.

| Component | From | To | Result |
|---|---|---|---|
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `6c46c34f4727` (v1.2.1) | `0131599a9178` (v1.2.5) | **promoted**; both local patches applied with line offsets only |

## Review before the install

- **Maya 1.2.2 to 1.2.4** (December 6) are speed work on the separate Qwen4 engine `maya-qwen4moe` (tensor-core prompt and decode kernels for RTX 30-series cards in 1.2.4, #1579); the release notes say nothing changes for the other models. **1.2.5** (December 7) adds per-request refusal ablation for Qwen4-35B-A3B (off by default) and fixes for other models. No entry here runs the Qwen4 engine (`qwen4-35b-strata` is on Strata).
- Outside the Qwen4 folders, 1.2.5 touches: `src/ds4/ds4_model.cu` (a deadlock in diagnostic `DS4_PROF` builds on tensor-parallel pairs, a failed expert load now names its step and CUDA error, new `MAYA_DS4_BAR1_GB`; #1555, #1549), `src/hy4/hy4_model.cu` (a lock fix for `HY4_PP` with `HY4_STREAM_PIPE`, #1355), `src/ik2` and `src/mm3` (models not served here), and `serve/server.py` (an engine crash is no longer reported as a lack of RAM, #1533; the vision encoder's CPU fallback, #1570). No setting renamed and no default changed for GLM, DeepSeek or Hy4.
- `maya-ds4-file-cache-target-v1173.patch` (hunks at offsets 1, 21, 62) and `maya-qualification-v1178.patch` (offset 563) apply without fuzz, as on 1.2.1.

Staging: `runtimes/maya-manual/v1.2.5-20261207/`. Pre-images and `rollback.sh`: `data/maya-update-20261207/`. Raw numbers: [20261207-maya-125.json](validation-results/20261207-maya-125.json).

## Checks (short DSH check, single runs)

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `glm-maya` | 539.2 → 534.7 | 10.28 → 10.37 | 14.2 → 14.2 |
| `deepseek-maya` | 190.1 → 189.1 | 31.16 → 31.42 | 8.5 → 8.4 |
| `hy4-flash-maya` | 28.9 → 137.9 | 191.04 → 40.62 | 20.8 → 17.0 |

- `hy4-flash-maya`: the before-run measured its prompt route (first start of the day, 191 s first token), as on December 4 and 6. Settled runs give 16.0-17.0 tok/s; 17.0 is in that range.
- `config/maya-glm-runtime.json`, `config/maya-unsloth-runtime.json` and `config/maya-hy4-runtime.json` carry the new source commit and binary hashes; `maya-hy4` from the same build as the installed `serve/server.py` (binary kept at the `maya-hy4-v1174` path).
- The checks ran headless and detached over SSH.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: every touched entry loads, calls its tool, follows up and unloads, at the same speed. Rollback: `data/maya-update-20261207/rollback.sh` (router idle).
