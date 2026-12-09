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
