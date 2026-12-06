# Daily engine update — December 6, 2026: Maya 1.2.1

Owner's standing daily task: engines to the latest version, verified only by the short tool-call validation test (the short DSH check: one real tool call, tool result, follow-up, owned unload) on each touched entry, one at a time. No gBench and no quality ranking. The GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB before each step.

Upstream check (`--check-only`): only Maya had a new revision. Strata (`e654c31512de`, v0.2.28), HyperQwen (`ecec7220618a`) and sglang unchanged; comfyui `v0.47.0` and raylight `1.12.0` pinned (review-required, not installed); mesh and gguf pinned-current; `qwen4-35b-strata` pinned and not touched.

| Component | From | To | Result |
|---|---|---|---|
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `cacbe736262f` (v1.1.94) | `6c46c34f4727` (v1.2.1) | **promoted**; both local patches applied with line offsets only |

## Review before the install

- **Maya 1.2.0** (December 5) adds Qwen4-35B-A3B on a new engine, `maya-qwen4moe` (its folders carry the Project Maya Attribution License 1.0; the rest of Maya stays MIT). **1.2.1** (December 6) speeds that engine up on NVIDIA, AMD and CPU, adds Intel Arc for it, and fixes a Qwen4 out-of-memory start (#1559). 162 commits; the release notes say nothing changes for the other models.
- Outside the Qwen4 folders: `serve/server.py`, `serve/models.py` and `serve/loop_guard.py` gain Qwen4 entries and guards (fragment-storm and marker-salad), and the dashboard, setup and picker list Qwen4. No GLM, DeepSeek or Hy4 kernel or setting change; no setting renamed. No entry here runs the Qwen4 engine (`qwen4-35b-strata` is on Strata).
- `maya-ds4-file-cache-target-v1173.patch` (hunks at offsets 1, 21, 62) and `maya-qualification-v1178.patch` (offset 563) apply without fuzz.
- The build has 1,090 targets (the new Qwen4 engine is built with the rest), so staging took about 50 minutes at two parallel jobs.

Staging: `runtimes/maya-manual/v1.2.1-20261206/`. Pre-images and `rollback.sh`: `data/maya-update-20261206/`. Raw numbers: [20261206-maya-121.json](validation-results/20261206-maya-121.json).

## Checks (short DSH check, single runs)

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `glm-maya` | 535.6 → 539.1 | 10.34 → 10.27 | 14.0 → 14.0 |
| `deepseek-maya` | 188.0 → 189.8 | 31.52 → 31.35 | 8.4 → 7.9 |
| `hy4-flash-maya` | 29.0 → 141.7 | 190.99 → 39.53 | 19.7 → 16.3 |

- `deepseek-maya` generation 7.9 against 8.4 tok/s (−6%) is a warning; it ran 8.4-8.5 on the last runs.
- `hy4-flash-maya`: the before-run measured its prompt route (first start of the day, 191 s first token), as on December 4 (191 s, 20.0 tok/s before; 40.6 s, 16.0 tok/s after). Settled runs give 16.0-17.0 tok/s; 16.3 is in that range.
- `config/maya-glm-runtime.json`, `config/maya-unsloth-runtime.json` and `config/maya-hy4-runtime.json` carry the new source commit and binary hashes; `maya-hy4` from the same build as the installed `serve/server.py` (binary kept at the `maya-hy4-v1174` path).
- The visible terminal could not start (no desktop session reachable); the checks ran headless and detached.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: every touched entry loads, calls its tool, follows up and unloads, at the same speed apart from the warnings above. Rollback: `data/maya-update-20261206/rollback.sh` (router idle).
