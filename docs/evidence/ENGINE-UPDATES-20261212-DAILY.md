# Daily engine update — December 12, 2026: Maya 1.2.13, HyperQwen 055c7de

Owner's standing daily task, validation test only (short DSH check: one real tool call, tool result, follow-up, owned unload), one entry at a time. Before the run: up 21 hours, driver 620.73.04 on both cards and in the kernel module, no reboot pending, unlock VERIFIED, no lock, router idle. Strata 0.2.29 and sglang: unchanged upstream. Tela v0.5.19: listed, not installed. `qwen4-35b-strata`: pinned, not run.

Both installs went through `scripts/engine_update.py` (stage, swap, after-check, commit), the first live use since its December 11 fix.

## Maya 1.2.13

| Component | From | To | Result |
|---|---|---|---|
| Maya (`glm-maya`, `deepseek-maya`, `hy4-flash-maya`) | `fd5ebf62706e` (v1.2.11) | `b77079680433` (v1.2.13) | **promoted**; first install from the reduced build |

Review (`fd5ebf6..b770796`; v1.2.12 and v1.2.13): for GLM, Tesla V100 (`sm_70`) kernels and automatic 3-GPU tensor parallelism (neither applies to two RTX 3080 cards), multi-shard v4 packs and small fast-path changes; a DeepSeek watchdog logging fix (#1318); opt-in Hy4 controls (RAM page locking, CPU-affinity awareness), off by default; AVX1 row kernels for older CPUs; Inkling, Qwen4 and MiniMax work for models not served by Maya here. No setting renamed.

Staging: `runtimes/maya-manual/b770796-20261212/` with the reduced builder (no Qwen4 engine, 8 jobs): 523 s. Both local patches applied.

| Profile | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| `glm-maya` | 533.1 → 534.4 | 10.41 → 10.37 | 13.7 → 13.4 |
| `deepseek-maya` | 189.8 → 192.7 | 31.30 → 30.84 | 8.2 → 9.1 |
| `hy4-flash-maya` | 142.2 → 141.0, then 173.7 | 39.40 → 39.74, then 31.95 | 21.6 → 16.8, then 22.0 |

- `hy4-flash-maya` generated 16.8 tok/s on the first run and 22.0 on a second one: the same two levels as on December 11 (16.1, 21.3), run-to-run spread, not a slowdown.
- **The swap held.** The three binaries and the tag of `runtimes/project-maya` were recorded before the swap, after it, after the three checks (each of which starts the updater's recovery) and after the commit (`data/maya-update-20261212/hashes.txt`): the 1.2.13 values from the swap onwards. All six receipt files (three binaries, three runtime configs) hash to the staged values; the journal is `committed`, no pending record.

Build tests (`ctest` in the build folder, per card, after the install; the stage does not run them):

| Card | Passed | Not passed |
|---|---:|---|
| 0 | 281 of 283 | `glmd_mmq_sm70_test`, `glmd_mmq_ids_test` |
| 1 | 281 of 283 | the same two |

- The first pass on card 0 showed 264 of 283: 17 further tests could not make their synthetic fixtures because the default `python3` has no numpy or gguf-py. With `MAYA_PYTHON` set to the sglang environment's Python and `MAYA_GGUF_PY` to a local gguf-py they pass; card 1 ran the full suite that way.
- `glmd_mmq_sm70_test` needs V100 code, which a build for these cards (`CMAKE_CUDA_ARCHITECTURES=86`) does not contain. Not a defect.
- `glmd_mmq_ids_test` is a real failure on both cards: in the glm-dsa prefill kernel, rows of GGUF types 12 and 13 differ from the host reference by 6.3e-4 (the grouped and per-expert GPU paths agree with each other to 1e-7; types 8, 10, 11, 14 and 16 pass). Whether 1.2.11 failed it too is not known: no earlier test log exists on this server. The `glm-maya` entry passed its tool round trip; the test is listed here as an open item, not as a blocker.

**Promoted.** Rollback: `scripts/engine_update.py` keeps the pre-images in `data/maya-update-20261212/tx/` and the 1.2.11 tree in `runtimes/project-maya.before-tx`; the December 11 method (`data/maya-update-20261211b/`) is the pattern for restoring them by hand with the router idle. Raw numbers: [20261212-maya-1213-hyperqwen-055c7de.json](validation-results/20261212-maya-1213-hyperqwen-055c7de.json).

## HyperQwen 055c7de

| Component | From | To | Result |
|---|---|---|---|
| HyperQwen (`qwen27b-hyperqwen`) | `f7230da568fe` | `055c7de4de54` | **promoted**; environment rebuilt |

Review (`f7230da..055c7de`): Qwen4 track only (the QSA indexer cache in fp8 on `sm_86`, documentation); nothing under `qwen3.8/` changed. vLLM 0.34.0, 68 patch lines applied, none failed.

| Run | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---:|---:|---:|
| before (`f7230da`) | 2179 | 2.69 | 63.3 |
| after | 2197 | 2.66 | 63.5 |

Directory swap through the fixed tool: `runtimes/env-hyperqwen` is the staged environment (same folder identity after the swap, the check and the commit, `data/hyperqwen-update-20261212/identity.txt`); the previous environment is `runtimes/env-hyperqwen.before-tx`. **Promoted.**

691 unit tests pass (2 skipped). No lock left, router idle, both cards free.
