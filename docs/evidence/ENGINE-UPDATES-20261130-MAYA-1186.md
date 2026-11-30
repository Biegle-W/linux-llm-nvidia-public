# Maya 1.1.86 installed by hand — November 30, 2026

At the owner's request ("run engine updates for both servers"), Project Maya was updated from 1.1.81 (`4a0ce6e86e18`) to v1.1.86 (`38f1b77fdf42`; the tag's `VERSION` file still reads 1.1.85) for `glm-maya`, `deepseek-maya` and `hy4-flash-maya`. The GPU unlock check read VERIFIED and the router was idle and unloaded before any GPU work.

## Review before the install

Release notes for v1.1.82 to v1.1.86 and the 203 non-merge commits since 1.1.81 were read first, with the open issues. What applies here:

- **GLM (`glm-maya`):** on CUDA sm_80 and newer the DSA indexer's score and select steps now run fused, for decode (#1231) and prompts (#1337); upstream reports the same selected cells. Opt-outs `MAYA_GLM_DSA_INDEXER=0` and `MAYA_GLM_PROMPT_DSA=0` were not needed. `--prefill auto` now retries against the measured expert pool instead of falling back to token-by-token (#1254).
- **DeepSeek (`deepseek-maya`):** new defaults in the shared `ds4_iq` matrix-vector kernels (two rows per warp for Q6_K/Q8_0, the IQ2_XXS gate/up pair, double-buffered tensor-core loads on NVIDIA), described upstream as bit-identical and measured only on a V100. The `ds4` file-cache code the local patch touches did not change.
- **Hy4 (`hy4-flash-maya`):** the same shared kernels (about 9% faster decode upstream on a V100); Engram reads use `MADV_RANDOM`/`WILLNEED` on Linux (#1291, #1305); many new opt-in settings, all off. The open gfx1100 drafter crash (#1384) is AMD only.
- **Server:** a request with no messages or one the chat template rejects now gets HTTP 400 instead of a closed connection (#1290); SIGTERM exits with code 0; per-request prompt progress with several conversations.
- **Build:** no setting or CMake option was removed or renamed; a new default target `maya-ling` adds build time. Nine reverts landed just before the tag (Hy4 kernels, two DeepSeek and three GLM changes), so those have no net effect.

## Install

Staged with `scripts/update_builders.py` under `runtimes/maya-manual/v1.1.86-20261130/`. Both local patches (`maya-ds4-file-cache-target-v1173.patch`, `maya-qualification-v1178.patch`) applied unchanged, with line offsets only (2 to 136 lines). The install kept the 355 private files; the source commit and binary hashes moved in `config/maya-glm-runtime.json`, `config/maya-unsloth-runtime.json` and `config/maya-hy4-runtime.json`. Pre-images and `rollback.sh`: `data/maya-update-20261130/`.

## Checks

Short DSH check and gBench chat-template check, one profile at a time, GPUs at 1 MiB before and after. Single runs.

| Profile | Version | Prompt reading (tok/s) | First token (s) | Generation (tok/s) | gBench |
|---|---|---:|---:|---:|---|
| `glm-maya` | 1.1.81 | 544.5 | 10.18 | 12.3 | 6/6 |
| `glm-maya` | 1.1.86 | 537.3 | 10.56 | 13.6 | 6/6 |
| `deepseek-maya` | 1.1.81 | 185.0 | 32.11 | 8.2 | 6/6 |
| `deepseek-maya` | 1.1.86 | 180.3 | 32.79 | 8.4 | 6/6 |
| `hy4-flash-maya` | 1.1.81 | 38.8 | 142.81 | 16.2 | 6/6 |
| `hy4-flash-maya` | 1.1.86 | 140.5 | 39.85 | 17.0 | 6/6 |

- `glm-maya` and `deepseek-maya` run at the same speed.
- `hy4-flash-maya`: the before-run still measured its prompt route (5-7 minutes on a start until the timing settles, since 1.1.78), so its first token of 142.8 s is that measurement; the after-run's 39.9 s is the settled path. Generation 17.0 against 16.2 tok/s. Both starts passed their owned unload.
- Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED.

## Decision

**Promoted** under the promotion rule: all three entries load, call tools, follow up, pass gBench and unload, at the same speed. Rollback: `data/maya-update-20261130/rollback.sh` (router idle) restores 1.1.81.
