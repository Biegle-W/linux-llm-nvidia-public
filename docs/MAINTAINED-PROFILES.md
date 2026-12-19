# Maintained profiles (model registry)

`config/maintained-profiles.json` is the single source of truth for the eleven enabled text entries. The router re-reads it on each call; `scripts/profile_catalog.py` loads and validates it (`python3 scripts/profile_catalog.py` prints the catalog). The current entries and their numbers are summarized in [CURRENT-STATE.md](CURRENT-STATE.md). The dated log this file used to carry is archived in [MAINTAINED-PROFILES-LOG-THROUGH-20261108.md](evidence/MAINTAINED-PROFILES-LOG-THROUGH-20261108.md).

## What an entry records

API id, model and quantization, engine and its runtime manifest, allocated context, `worker_memory_gib` budget, weight storage path and drive, selected launch settings (for example the Flash-Next GPU order, layer split and stage trim), and the latest qualified speed measurements with their source. Until November 9, 2026 the nightly updater rewrote the measurement block when it promoted an engine build and kept the previous one as history. Hands-on updates record their numbers in the evidence doc and the update ledger instead.

The catalog rejects duplicate model/quant/engine combinations, dense context that does not match the engine arguments, and unqualified CPU weight offload. Flash-Next has one entry, `flash-next-strata` (IQ3_XXS); the second entry `flash-next-iq4xs-strata` (UD-IQ4_XS-v31) was retired on November 24, 2026 and its weights were deleted on November 25, 2026. The two Qwen27B routes share a checkpoint. The DeepSeek API names now select Flash 1214 on one shared IQ1_M checkpoint. The old 1017 internal names remain retired. DeepSeek Flash 1214 uses a read-only DS4 expert profile and a 32 GB expert store on Maya or 64 GB on Strata. The quality ranking predates this tuning. Install a verified copy of Maya 1.2.16 data/expert-profile-ds4.bin at `runtimes/deepseek-1214/expert-profile-ds4.bin` outside the replaceable engine tree. Both routes check its digest against `config/deepseek-1214-runtime.json` at launch.

Inkling 2 Mini is Thinking Machines Lab's Apache 2.0 26B looped MoE. `inkling-strata` (since November 24, 2026) serves the Strata SQ-10 pack (10.5 GB, SATA) on Strata's own `strata-inkling` engine across both cards with an automatic layer split and 131,072 tokens, text only, thinking hidden. `scripts/inkling_strata_runtime.py` writes and checks its launch preset. It replaced `inkling-llamacpp` (UD-Q4_K_M on llama.cpp, 32K, thinking always on), which was retired the same day; its GGUF was deleted on November 25, 2026.

Kolibri 1.1 (`kolibri-llamacpp`, Q5_K_M on a pinned llama.cpp pull-request build, added November 24, 2026) was retired on December 5, 2026 at the owner's request. Its GGUF and PR build were deleted the same day at the owner's request. No entry ran on llama.cpp from then until Glimmer was added on December 19.

Muse Glimmer 1.5 30B (`glimmer-1.5-llamacpp`, Unsloth UD-Q4_K_XL, added December 19, 2026 at the owner's request) is Meta's Apache 2.0 dense model. It runs on a llama.cpp b13518 build made by hand for CUDA 13, with all layers on the two cards under layer split 13/9, the DFlash 2 drafter (draft length 8) and 65,536 tokens, text only. The model has no thinking-off mode, so reasoning effort `low` is fixed at launch. `scripts/glimmer_llamacpp_runtime.py` builds the command from the registry and `config/glimmer-1.5-llamacpp-runtime.json` pins the binary, its eight libraries and both weight files; `scripts/llamacpp_worker.py` supervises it under the router's guards. The engine is a pinned profile: the daily update only reports newer llama.cpp releases.

Mistral 5 Nano 95B-A7B Preview (`mistral-5-nano-maya`, Maya-L MXFP4, added December 19, 2026 at the owner's request) runs on `maya-nemochonk`, a separate engine in the installed Maya build, across both cards with 32,768 tokens, built-in MTP and prompt lookup drafting, and a 1 GiB VRAM reserve per card. Routed experts sit in VRAM and host RAM; nothing streams from SSD, so the 60 GB pack is on SATA. The supervisor releases the page cache of the mapped pack during and after the load so the worker stays near 44 GiB and out of swap (`file_cache_release_gib` in the registry, [swap policy](INFERENCE-SWAP-POLICY.md)). `scripts/mistral5_nano_runtime.py` generates the launch from the registry and `config/mistral-5-nano-maya-runtime.json`; the Maya update refreshes the engine hashes in that file and validates this route with the other Maya routes.

Qwen4-35B-A3B (`qwen4-35b-strata`, Unsloth UD-IQ4_XS, added December 4, 2026) follows signed Strata daily updates and uses the SATA-backed checkpoint with the DFlash2 drafter (`config/qwen4-35b-strata-runtime.json`), 131,072 context, 8,261 experts in VRAM in the December 14 check across both cards and the remainder in host RAM, thinking off by default.

Tencent Hy4-Flash 220B-A12B uses SQ-96 on the 12 GB card with the experts in RAM and Engram on NVMe. `hy4-flash-strata` serves text and small pictures with 131,072 tokens (context memory reserved at start; pictures of 1024 pixels and larger are refused). The trial passed a tool call and follow-up. Router load, the short check and an owned unload passed on November 22.

The Maya-L route retired on December 14, 2026. Saved DSH selections use `hy4-flash-strata`.

## Selection rule

Keep a qualified configuration that no other configuration beats on prefill/TTFT, decode and safe validated context at once. When speed and context trade off, prefer the largest locally validated safe allocation with competitive speed, then break ties on prefill/TTFT and decode. Context increases are reported as % context gained against % speed lost and need quality and resource qualification before promotion ([context policy](evidence/CONTEXT-VALIDATION-POLICY-20261101.md)). Allocated context is a capacity setting, not a full-window quality claim.

## Changing or retiring an entry

- Measurements must follow [BENCHMARK-REPORTING.md](BENCHMARK-REPORTING.md); weights must follow [STORAGE-POLICY.md](STORAGE-POLICY.md).
- After editing the registry run the unit tests and `python3 dsh/configure.py`, then a short real DSH tool-call check through the router and an unload.
- Adding or retiring an entry: follow [MODEL-LIFECYCLE-RUNBOOK.md](MODEL-LIFECYCLE-RUNBOOK.md) (commit `b517776` is a worked retirement example).
