# Qwen4-35B-A3B on the Strata PR #7774 build as a router entry — December 4, 2026

At the owner's request ("add it to prod"), the setup from the same morning's trial became the router entry `qwen4-35b-strata` (API name `qwen4-35b-strata`, an NVIDIA-only extra route in `benchmarks/shared/models.json`).

## Entry

- Model: Qwen4-35B-A3B, Unsloth UD-IQ4_XS (`unsloth/Qwen4-35B-A3B-GGUF`, 2 shards), with the MTP drafter `MTP/mtp-Qwen4-35B-A3B-Q8_0.gguf`. All three sha256 match the publisher's LFS hashes.
- Converted with the PR's own tools: a 40-layer trunk view (`qwen4_split_gguf.py`), a pack (`iq_pack.py --compat-bf16`), an expert profile (`make_profile.py --n-layer 40 --n-expert 256`) and the MTP runtime (`mtp_qwen4_rt.py`).
- Engine: Strata pull request 7774 (`saatvik-viniak/Strata`, branch `qwen4-35b-a3b`, commit `ac85058`), engine 0.1.73, built for CUDA 13.0 / sm_86 with native experts and `STRATA_GEOMETRY=q4_lite` in `runtimes/strata-qwen4-pr7774-ac85058/`. The PR's own control serves it (the installed control 0.1.72 is 745 commits older than the PR's base). Its `serve/server.py` carries the managed idle adapter from `scripts/native_idle_policy.py`; the pre-image is kept under `data/qwen4-entry-2026-12-04/`.
- Settings: both cards (PCI bus order) with automatic layer split (the 3080 runs layers 0-16, the 3080 Ti 17-39 and the head), MTP `--spec 2` with `STRATA_MTP_STAGE0=1`, `--kv int8`, `--expert-cache auto` (7,478 experts resident in VRAM), `--prefill 4096`, `--vram-reserve-mib 512`, 131,072 context, thinking off by default.
- Pins: `config/qwen4-35b-strata-runtime.json` records the size and sha256 of every weight and converted file, the engine binary, the PR control's `strata.py` and patched `serve/server.py`, the CUDA libraries and the tokenizer. `scripts/qwen4_strata_runtime.py` builds the launch from the registry and checks sizes and hashes before each start; any drift refuses the launch.
- Updates: listed under `pinned_profiles` in `config/daily-update.json`, like Kolibri's PR build. Update it by hand when the PR merges or its head changes.
- Guards: standard MoE worker budget (87.77 GiB soft, 89.77 GiB hard, 2 GiB host reserve; the trial peaked at 34.1 GiB worker RSS), 256 MiB per-card free-memory floor, SSD-streaming swap policy.
- Storage: `models/strata/models/qwen4-35b-a3b`, NVMe, 56.79 GB in all (source GGUF 32.04, MTP source 2.01, trunk view 19.92, pack 0.82, MTP runtime 2.00). Engine build 0.63 GB with its venv.

## Trial (outside the router, same morning)

Side server on 127.0.0.1:10200, client on the Mac over the API. Medians of 3 runs, server warm, fresh prompts (0 tokens reused). No guard violation and no swap-out in any arm.

| Arm | Tool call + follow-up | Chat decode tok/s | Chat TTFT s | 4K prefill tok/s (TTFT s) | 16K prefill tok/s (TTFT s) | Agent decode tok/s (cache hit) | Draft accept (chat) | Experts in VRAM | Peak RSS GiB | Min MemAvailable GiB | Min free VRAM 3080 Ti / 3080 MiB | Max temp C |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) no MTP, spec 2 | pass / pass | 141.3 | 0.24 | 4,030 (1.03) | 6,762 (2.41) | 308.0 (70.7%) | 8/15 lookup | 8,757 (99.4% of routed mass) | 34.1 | 65.0 | 721 / 632 | 56 / 45 |
| **(b) MTP, spec 2 (selected)** | pass / pass | **175.2** | 0.26 | 3,101 (1.32) | 4,949 (3.29) | 286.6 (70.7%) | 80.5% | 7,478 (99.2%) | 34.1 | 64.8 | 717 / 632 | 62 / 49 |
| (b) MTP, spec 4 | pass / pass | 142.5 | 0.26 | 3,137 (1.31) | 5,057 (3.22) | 291.0 (70.7%) | 42.2% | 7,477 (99.2%) | 34.0 | 65.1 | 709 / 624 | 63 / 49 |

MTP spec 2 was chosen for the fastest chat generation (+24% over no MTP); it reads prompts about 25% slower, because the drafter takes 2,070 MiB on the 3080 Ti that would otherwise hold about 1,280 more experts.

## Router validation

After restarting `nvidia-model-router.service` and `nvidia-model-hub.service` (and `nvidia-dsh.service` after `python3 dsh/configure.py`), `/v1/models` lists `qwen4-35b-strata`. The short DSH check (`scripts/smoke_dsh_tools.py --require-followup`, run on the server; there is no desktop session for a visible terminal) passed: a real read-tool call, its result, the follow-up with the nonce in strict final format, then an owned unload.

| Check | Result |
|---|---|
| Load to ready (router select) | about 17 s, both cards; free VRAM at ready 803 MiB (3080 Ti) / 706 MiB (3080) |
| Prompt | 5,724 tokens, 0 cached |
| Prefill | 2,509 tok/s (native timings) |
| Time to first token | 2.40 s (client, first tool delta) |
| Decode | 139.5 tok/s (native timings), 39 tokens, 22 of 24 drafts accepted |
| Reasoning tokens | 0 (thinking off by default) |
| Context | 131,072 |
| Unload | owned unload; both cards back to 1 MiB, router idle |

Single run, cache state cold for the prompt, weights in the page cache. Raw numbers: [validation-results/20261204-qwen4-35b-strata.json](validation-results/20261204-qwen4-35b-strata.json). Two earlier attempts stopped before any request: the first because the web client's model list did not yet include the entry, the second because the check was given a relative output path; both unloaded cleanly.
