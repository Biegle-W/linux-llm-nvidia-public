# Muse Glimmer 1.5 and Mistral 5 Nano router entries — December 19, 2026

At the owner's request ("Add both and run quality test"), the two candidates from the same-day trials became router entries and ran the quality tests. NVIDIA now serves eleven API names. Both new names are NVIDIA-only and listed under `extra` in `benchmarks/shared/models.json`.

## Entries

| | `glimmer-1.5-llamacpp` | `mistral-5-nano-maya` |
|---|---|---|
| Model | Meta Muse Glimmer 1.5 30B, dense, Apache 2.0 | Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview), 95.2B MoE with 6.7B active |
| Weights | Unsloth UD-Q4_K_XL, 15.69 GB, plus DFlash 2 drafter 1.88 GB | Maya-L (MXFP4 experts, BF16 dense), two shards, 59.96 GB |
| Storage | `models/engine-tests/muse-glimmer-1.5-30b-gguf`, SATA, GPU-resident | `models/engine-tests/nemochonk-nano-maya-l`, SATA, RAM- and GPU-resident |
| Engine | llama.cpp b13518 (`67c5ad3`), CUDA 13, sm_86, hand build in `runtimes/llamacpp-manual/glimmer-b13518-20261219/` | `maya-nemochonk` from Maya 1.2.31, through Maya's `serve/server.py` |
| Runtime pins | `config/glimmer-1.5-llamacpp-runtime.json`: binary, libraries and weight receipts by SHA-256 | `config/mistral-5-nano-maya-runtime.json`: engine, server, tokenizer files and weight receipts |
| Launcher | Restored llama.cpp worker `scripts/llamacpp_worker.py` with `scripts/glimmer_llamacpp_runtime.py` | `scripts/mistral5_nano_runtime.py` in `scripts/serve_router_moe.py` |
| Placement | All layers on the cards, layer split 13/9, F16 KV, flash attention | Automatic layer split, 1 GiB VRAM reserve per card, routed experts split between VRAM and RAM |
| Context | 65,536 | 32,768 |
| Drafting | DFlash 2, draft length 8 | Built-in MTP plus prompt lookup |
| Reasoning | Effort `low`, the model's minimum | Effort `low` (the server maps the router's thinking-off request to `low`) |
| Updates | Pinned in `config/daily-update.json`; update the llama.cpp build by hand | Follows Maya in the daily update |

Both run in the router's worker unit (87.77 GiB soft, 89.77 GiB hard, 2 GiB host reserve) with the dense swap limits (1 MiB/s writes, 8 MiB/s combined, 10% pressure) and the 256 MiB per-card free-memory floor. The llama.cpp worker reads busy state from llama-server's `/metrics` gauges, checks that both cards and the configured context appear in the engine log, and stops on the same guards as the other workers.

## Nano memory

The first Nano ranking run was stopped by the swap guard after 0.6 minutes with "sustained owned-worker swap churn during inference" (7.3 MiB/s of swap writes over 30 s against the 1 MiB/s limit). The worker's cgroup was charged for the page cache of the two mapped shards, about 60 GB, on top of about 42 GiB of engine memory, which pushed anonymous memory into swap at the soft limit. That run is kept as invalid and not scored.

The engine copies every tensor to VRAM or pinned RAM and does not read the files again. Whenever the worker's file cache exceeds 2 GiB (`file_cache_release_gib`), the supervisor now asks the kernel to reclaim it with swapping disabled. In the probe the worker stayed at 43.6 GiB with no swap, against 40.3 GiB with 3.0 GiB pushed to swap in the probe without the release. Keeping the newest 8 GiB of cache instead did not load faster, so the full release stayed. The rerun answered all 144 items in 26.6 minutes without a guard event.

The VRAM reserve went from the engine default to 1 GiB per card after the first router check left 294 MiB free on the 3080, 38 MiB above the floor. With the reserve, 1,007 and 610 MiB stay free and the engine holds 2,278 routed experts in VRAM.

## Validation test

One short real DSH tool round trip through the router per entry, with owned unload. Zero cached prompt tokens, loading excluded, single runs.

| Model / quant | Engine | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Context (tokens) | Storage (GB) | Location |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Muse Glimmer 1.5 30B UD-Q4_K_XL + DFlash 2 | llama.cpp b13518 | 1,839.4 | 3.58 | 181.4 | 65,536 | 15.69 + 1.88 | SATA |
| Mistral 5 Nano Maya-L | `maya-nemochonk`, Maya 1.2.31 | 1,277.5 | 4.72 | 51.2 | 32,768 | 59.96 | SATA |

Prompts were 6,382 and 5,933 tokens; the tool-call generations were 69 and 44 tokens. Glimmer accepted 59 of 72 drafted tokens and Nano 26 of 38. Both runs passed resource monitoring, and both cards returned to 1 MiB after each unload.

## Quality tests

Run in sequence on the router, each followed by an owned unload. Thinking stayed at reasoning effort `low` for both, as served.

**Main ranking (rank tier, 144 items, scored on the first 45):**

| Route | Correct / 45 | Core / 30 | Answered / 144 | Correct / 144 | Time used |
|---|---:|---:|---:|---:|---:|
| `glimmer-1.5-llamacpp` | 37 | 26 | 144 | 111 | 8.9 of 15 min |
| `mistral-5-nano-maya` | 35 | 25 | 144 | 113 | 26.6 of 30 min |

Scored together with the nine December 17 runs, Glimmer ties both Qwen3.8-27B routes one answer behind Flash-Next (38/45), and Nano ties Qwen4 (35/45). No pair among the top six was separated by the exact McNemar test with Holm adjustment. Glimmer's 26/30 core equals the best core on this server.

**Short tool-use test (49 shared items; Nano also ran the six extra episodes for large models):**

| Route | Score (95% interval) | Single turn | Parallel | No tool fits | Plain calls | Multi-turn |
|---|---|---:|---:|---:|---:|---:|
| `mistral-5-nano-maya` | 66.0 (49.0–83.0) | 35/40 | 14/15 | 14/15 | 7/10 | 4/9 |
| `glimmer-1.5-llamacpp` | 59.2 (42.8–75.5) | 34/40 | 13/15 | 11/15 | 10/10 | 3/9 |

Nano ties Inkling 2 Mini, behind Qwen3.8-27B on SGLang (67.2). With the six extra episodes Nano scored 63.8. The intervals of all ranked routes overlap.

**gBench template and tool check:** both 6/6. Nano's first attempt failed four template cases because the pinned Mistral repository ships only `tekken.json`, so the leak check had no tokenizer to load. The setup now builds `tokenizer.json` from `tekken.json` with the template the route serves; on ordinary text it gives the same token IDs as the served tokenizer. The rerun passed.

[Raw quality counts](benchmark-results/20261219-nvidia-entries-quality.json)

## Not done

- No full-context, long-prompt or sustained run.
- Higher reasoning efforts, pictures and the vision projectors.
- Maya-M and Maya-S for Nano: not planned. The owner decided on December 19 that the smaller packs need no test, since Maya-L fits.
