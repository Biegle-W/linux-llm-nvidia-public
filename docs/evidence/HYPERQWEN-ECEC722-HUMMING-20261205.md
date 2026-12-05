# HyperQwen ecec722 on vLLM 0.34 with Humming int8 — December 5, 2026

Owner: "switch hyperqwen" (after the morning's daily run rolled `ecec722` back: vLLM 0.34 removed `VLLM_MARLIN_INPUT_DTYPE`, see [the daily run](ENGINE-UPDATES-20261205-DAILY.md)). Validation test only: the short DSH check with owned unload; no gBench, no quality test. Before the swap the GPU unlock read VERIFIED, no `data/GPU-LOCK` existed, the router was idle and both GPUs were at 1 MiB.

## What changed

- **Environment:** `runtimes/env-hyperqwen` is now the `ecec722` environment staged that morning (vLLM 0.34.0, torch 2.14.0, FlashInfer 0.7.3, huggingface_hub 2.4.0; patch series 62 + 4 KVarN, all applied). The `cb84f44` environment is kept as a pre-image.
- **Profile** (`config/maintained-profiles.json`, `qwen27b-hyperqwen`):
  - removed `VLLM_MARLIN_INPUT_DTYPE=int8`, `VLLM_MARLIN_INT8_INCLUDE_RE=mlp` and `VLLM_MARLIN_INT8_EXCLUDE_RE=lm_head|mtp` (vLLM 0.34 refuses the first at startup);
  - added `--hf-overrides` with the JSON that upstream's `scripts/int8_overrides.py <model> mlp` prints: the checkpoint's own `quantization_config` plus one group after the existing ones, the `Linear` group's int4 weights with targets `re:.*(?:mlp).*` and int8 symmetric dynamic per-token input activations. compressed-tensors takes the first matching target, so the checkpoint's own groups for `lm_head` (int4), `embed_tokens` (int8) and the MTP module keep them, as the old exclude did; the ignore list (vision tower, GDN `in_proj_a/b`) still wins;
  - added `--disable-extensible-kv-cache`, so the KV pool is sized as on vLLM 0.33 (upstream's launchers do the same; with it on, the pool was 17-21% smaller where a memory cap is set);
  - the launcher (`scripts/serve_qwen27b_engines.py`) puts the venv's `site-packages/nvidia/cu13/lib` first on `LD_LIBRARY_PATH` (Humming compiles its kernels with NVRTC, which loads `libnvrtc-builtins.so.13.0` by soname).
- Weights, context (86,016), tensor parallel 2, KV dtype, drafting and every other flag are unchanged.

## Check

| | `cb84f44` (vLLM 0.33.0, Marlin int8), same morning | `ecec722` (vLLM 0.34.0, Humming int8) |
|---|---:|---:|
| Short DSH check | pass | pass |
| Prompt reading (tok/s) | 2,097.0 | 2,086.8 |
| First token (s) | 2.79 | 2.81 |
| Generation (tok/s) | 62.7 | 63.4 |

The server log shows `Humming layer config: a_dtype=int8 (input quant config set)` on both workers, so the int8 path is live (without upstream's two patches it would silently serve W4A16). Upstream measured int8 on the MLP on vLLM 0.34 at about half the perplexity cost of 0.33's Marlin int8 (+1.04% against +2.24% over W4A16, RTX 3090, batch launcher; `docs/vllm-0.34.md` in the HyperQwen tree); that was not re-measured here.

Rollback (router idle): `data/hyperqwen-switch-20261205/rollback.sh` puts back the `cb84f44` environment and the profile pre-image.
