# Daily engine update — December 5, 2026: Strata 0.2.28 promoted, HyperQwen ecec722 rolled back

Owner, December 4: "update the engines to the latest version for both servers. this should be a daily task, verify them only through the short tool call validation test, not the long quality test". Validation test only: the short DSH check (one real tool call, tool result, follow-up, owned unload) on each touched entry, one at a time; no gBench and no quality ranking. Before each step the GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, and the router was idle with both GPUs at 1 MiB. `--check-only` found sglang and maya unchanged, comfyui `v0.47.0` and raylight `1.12.0` review-required (pinned, not installed), and mesh and gguf pinned-current. `qwen4-35b-strata` is pinned and was not touched: it runs its own control 0.1.74.4 and q4_lite engine from `runtimes/strata-manual/0.2.27-qwen4-20261204`.

| Component | From | To | Result |
|---|---|---|---|
| Strata control (every Strata entry except `qwen4-35b-strata`) | 0.1.73 (v0.2.25) | 0.1.75.0 (v0.2.28, `e654c31512de`, feed sequence 147) | **promoted** |
| Qwen engine (`flash-next-strata`) | 0.1.65 | unchanged | v0.2.28 still names Qwen engine 0.1.73, the same package tried on December 4 (12% slower); not tried again |
| `strata-inkling` (`inkling-strata`) | 0.1.73 | unchanged | the feed names the installed package |
| `strata-hy4` (`hy4-flash-strata`) | 0.1.67 | unchanged | the feed names the installed package |
| DeepSeek on Strata | v0.2.13 | unchanged | frozen; passes under control 0.1.75.0 |
| HyperQwen (`qwen27b-hyperqwen`) | `cb84f44aafdf` (vLLM 0.33.0) | `ecec7220618a` (vLLM 0.34.0) | **rolled back**: the worker does not start on vLLM 0.34 with the production settings |

## Review before the install

- **Strata 0.2.26-0.2.28** (658 commits since v0.2.25). For Linux CUDA the only new package is Control 0.1.75.0. The Qwen (0.1.73), Inkling (0.1.73) and Hy4 (0.1.67) entries in the signed feed are the packages already staged or installed (manifest hashes checked). The Control changes are about Qwen4 (its own `strata-q4-lite` engine, dialect and Loop), the download service, `strata scan`, drafting and Loop settings, and asking to re-check settings tuned on an older engine. `serve/server.py` gains the Qwen4 and Loop paths and passes split/q4s flags into the sampling keys; nothing changes for the Flash-Next, Inkling, Hy4 or DeepSeek starts. The three private presets were byte-identical after the first starts on the new Control (only the Flash-Next `cwd` moved).
- **HyperQwen cb84f44..ecec722** (41 commits): the patch series is re-cut onto **vLLM 0.34.0** (`docker/requirements.txt`: vllm 0.33.0 → 0.34.0, huggingface_hub 1.32.0 → 2.4.0; FlashInfer 0.7.2.post1 → 0.7.3 by resolution; torch 2.14.0 unchanged). On 0.34, int8 activations run through Humming (`wna8-int-humming-kernel` patch; launchers use `INT8_ACT=int8` / `--quantization humming`), vLLM 0.34's extensible KV cache is off by default in the launchers and KVarN commits with it on (`kvarn-extensible-kv-commit`), an xgrammar bound for tool calls with no arguments, and `VLLM_METRICS_UNGUARDED`. Production runs `bin/vllm` straight from `config/maintained-profiles.json`, so the launcher defaults do not reach it.

Staging: `runtimes/strata-manual/0.2.28-20261205/`, `runtimes/hyperqwen-manual/ecec722-20261205/` (patch series 64 + 4 KVarN, all applied, no `FAILED`). Pre-images and `rollback.sh`: `data/strata-update-20261205/`, `data/hyperqwen-update-20261205/`. Baselines: `data/engine-update-20261205/`.

## Checks (short DSH check, single runs unless stated)

| Profile | Before | After | Prompt reading (tok/s) | First token (s) | Generation (tok/s) |
|---|---|---|---:|---:|---:|
| `flash-next-strata` | 0.2.25 | 0.2.28 (engine 0.1.65) | 1,271.5 → 1,273.6 | 4.54 → 4.53 | 66.4 → 68.0 |
| `hy4-flash-strata` | 0.2.25 | 0.2.28 (engine 0.1.67) | 209.8 → 212.7 | 26.85 → 26.45 | 26.3 → 26.4 |
| `inkling-strata` | control 0.1.73 | control 0.1.75.0 (engine 0.1.73) | 2,141.4 → 2,137.9 | 3.33 → 3.32 | 65.7 → 65.7 |
| `deepseek-unsloth-strata` | control 0.1.73 | control 0.1.75.0 | 24.8 → 28.6 (prompt reuse) | 6.92 → 6.02 | 12.2 → 12.3 |
| `qwen27b-hyperqwen` | `cb84f44` (vLLM 0.33.0) | `ecec722` (vLLM 0.34.0), two tries | 2,103.9 → no load | 2.79 → no load | 62.7 → no load |
| `qwen27b-hyperqwen` | | rolled back to `cb84f44` | 2,097.0 | 2.79 | 62.7 |

## HyperQwen on vLLM 0.34: real break, rolled back

Both starts stopped during loading (`Worker stopped during loading`). `data/qwen27b-server.log`:

```
ValueError: VLLM_MARLIN_INPUT_DTYPE has been removed. Marlin no longer supports 8-bit activations. Use `--quantization humming` and set the activation dtype with VLLM_HUMMING_INPUT_QUANT_CONFIG, e.g. '{"dtype":"int8"}'.
```

The production profile sets `VLLM_MARLIN_INPUT_DTYPE=int8` (`config/maintained-profiles.json`). On vLLM 0.34 int8 activations need `--quantization humming` with `VLLM_HUMMING_INPUT_QUANT_CONFIG`, which upstream's launchers now set. That is a change to the serving settings, which needs the owner's word, so the environment was put back with `data/hyperqwen-update-20261205/rollback.sh` (the rejected environment is kept in `data/hyperqwen-update-20261205/preimages/rejected-env`). The restored environment passes the short check at the same speed. Moving to `ecec722` needs the profile to switch to Humming (and possibly a decision on vLLM 0.34's extensible KV cache with KVarN), then the short check again.

## Decision

Strata 0.2.28 is **promoted** under the promotion rule: every touched entry loads, calls its tool, follows up and unloads, at the same speed. HyperQwen stays on `cb84f44` (vLLM 0.33.0): the new revision is a real break with the current profile. Serving left idle and unloaded, both GPUs at 1 MiB, unlock VERIFIED. Strata rollback: `data/strata-update-20261205/rollback.sh` (router idle).
