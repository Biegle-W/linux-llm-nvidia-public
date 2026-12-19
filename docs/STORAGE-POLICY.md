# Model storage policy

## Placement by inference access — December 12, 2026

Choose a drive **before** downloading. GPU- or RAM-resident weights load from SATA, including Inkling SQ-10 and Qwen4 Strata. Weights streamed during generation default to NVMe. All DeepSeek shards must use the same NVMe device. See [current placement](#current-placement) and [download checks](#enforcement-and-future-downloads) for exact paths and exceptions.

After SHA-256 readback, short DSH validation and owned unload on both routes, the verified NVMe duplicates below were removed with owner approval. The original checkpoint paths now point to SATA under `llm-models/linux-nvidia/strata-models/`.

- `models/strata/models/inkling-2-mini` — 10,497,711,946 bytes moved. The directory is a link.
- `models/strata/models/qwen4-35b-a3b` — 57,328,992,363 bytes moved. The original 130-byte DFlash2 verification marker was retained privately when the engine regenerated it. Top-level links on the Linux filesystem keep `MTP` (source, stored as `mtp-source`) and `mtp` (runtime) distinct on case-insensitive exFAT. Preserve this mapping when replacing files.

These migrations freed about 67.83 GB on NVMe. The measured generation requests read zero bytes from SATA after loading. Cold starts took longer, about 90 seconds for Qwen4 and 31 seconds for Inkling. No engine or context changes were made.

## Hy4 Maya-L retired — December 14, 2026

The NVIDIA tracker confirmed these five files were unused after removing the route. Deleted 162,042,325,600 bytes from `models/maya-hy4/hy4-flash-maya-l/` on SATA (`llm-models/linux-nvidia/maya-hy4/hy4-flash-maya-l/`). The Strata SQ-96 checkpoint and pack remain on NVMe.

| File | Bytes |
|---|---:|
| `Hy4-Flash-Maya-L-IQ4_XS-00001-of-00002.gguf` | 89,512,229,920 |
| `Hy4-Flash-Maya-L-IQ4_XS-00002-of-00002.gguf` | 63,360,616,160 |
| `Hy4-Flash-mtp-BF16.gguf` | 7,486,183,072 |
| `Hy4-Flash-Maya-L-drafter.dfly2` | 898,772,352 |
| `mmproj-Hy4-Flash-Maya-XS.gguf` | 784,524,096 |

## DeepSeek 1017 retired — December 14, 2026

After both routes were removed and all four names returned HTTP 404, the tracker confirmed no owners. The inventory scan included the small first shard. Deleted from NVMe under `models/unsloth/deepseek-v41-1017-dynamic31-8a6ec9cf/UD-IQ1_S/` (232,979,608,420 bytes total).

| File | Bytes |
|---|---:|
| `DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00001-of-00005.gguf` | 5,780,868 |
| `DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00002-of-00005.gguf` | 49,120,285,248 |
| `DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00003-of-00005.gguf` | 48,899,707,008 |
| `DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00004-of-00005.gguf` | 24,358,544,704 |
| `DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00005-of-00005.gguf` | 110,595,290,592 |

Also removed the unused NVMe vision tower at `models/maya/DeepSeek-V4.1-Flash-1017-GGUF/vision/vision.bin` (970,536,960 bytes).

## DeepSeek Engram consolidation — December 12, 2026

The October 31 split placement has ended. Both engines used the same five regular files in `models/unsloth/deepseek-v41-1017-dynamic31-8a6ec9cf/UD-IQ1_S` on NVMe. The fifth file replaced a symlink. The original SATA file at `llm-models/linux-nvidia/unsloth/deepseek-v41-1017-dynamic31-8a6ec9cf/UD-IQ1_S/DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00005-of-00005.gguf` was removed with owner approval after hash verification and both DSH validations, freeing 110,595,290,592 bytes on SATA.

## Tela MiniMax H3 weights — December 7, 2026

The 44.83 GB of Tela MiniMax H3 weights (7 files: INT4 Image and FL2VA DiTs, W4A8 Qwen3-VL text encoder, video, audio and Ostris image VAEs, 8-step turbo LoRA) were moved from the trial folder `engine-tests/tela-h3-trial` to `llm-models/linux-nvidia/tela-h3` on the same SATA drive (a rename; nothing was downloaded). They are linked as `models/tela-h3`. `scripts/tela_run.py` checks SATA placement and every publisher SHA-256 at each start.

## Kolibri 1.1 retired — December 5, 2026

`kolibri-llamacpp` was retired at the owner's request. Later that same day, at the owner's request (card "Delete all of it", then "go go go", December 5), its Q5_K_M GGUF (`models/engine-tests/kolibri-1.1-gguf`, 53.4 GB / 50 GiB on SATA) and the PR 32891 build (`runtimes/llamacpp-manual/kolibri-pr32891-5f4d222-20261124`, 873 MiB) were deleted. Free space on SATA 516 → 566 GiB.

## Retired Flash-Next IQ4_XS and Inkling GGUF weights deleted — November 25, 2026

Deleted at the owner's request; no enabled route, launch configuration or running process used them. Freed about 106 GB:

- NVMe: the UD-IQ4_XS-v31 checkpoint of the retired `flash-next-iq4xs-strata` (`models/strata/models/unsloth-UD-IQ4_XS-v31`, four GGUF shards, 93.67 GB) and its Strata pack (`models/strata/packs/unsloth-ud-iq4_xs-v31`, 1.50 GB). The MTP head, vision projector and IQ3_XXS pack stay with `flash-next-strata`. NVMe free space went from 110 GB to 205 GB; SATA from 536 GB to 554 GB.
- SATA: the UD-Q4_K_M GGUF and picture projector of the retired `inkling-llamacpp` (`models/engine-tests/inkling2-mini-trial`, 17.25 GB). `inkling-strata` kept its SQ-10 pack on NVMe until December 12.

The two retired launch presets that named the IQ4_XS checkpoint were left in place; they cannot start without it. Their evidence and results stay in `docs/evidence/`.

## Standing rule: auto-delete non-active retired model weights — December 9, 2026 (updated from November 23)

Non-active retired model weights (files under "Unused or duplicate weights" in `scripts/weights_tracker.py` that belong to retired/dropped entries and are referenced by no enabled router, ComfyUI, Tela, or updater entry) may be **auto-deleted without asking again** (owner standing rule, December 9, 2026; supersedes the narrower space-pressure-only exception of November 23). Record every deletion here with path and size freed. Weights of active models and non-weight operational data still require the owner's explicit yes.

## Unused Qwen GGUF target/drafter deleted — November 4, 2026

The unconfigured Qwen3.8-27B Q4_K_M target and its MTP-only GGUF drafter were deleted at the user's request: 19.450 GB of weights. All nine configured entries and every maintained checkpoint/runtime remain unchanged. No inference or regression suite was repeated; unchanged-catalog/checkpoint and API/DSH checks verify preservation. Historical results remain dated evidence. [Removal record](evidence/UNUSED-QWEN-GGUF-REMOVAL-20261104.md).

## Retained weights without a router entry

Weights downloaded for trials on December 19, 2026 at the owner's request, both on SATA under `models/engine-tests/` (GPU- or RAM-resident, 77.53 GB together). Since the same day they are the active weights of `glimmer-1.5-llamacpp` and `mistral-5-nano-maya`.

- `muse-glimmer-1.5-30b-gguf/`: Muse Glimmer 1.5 30B UD-Q4_K_XL (15,686,273,120 bytes) and its DFlash 2 drafter (1,883,987,232 bytes).
- `nemochonk-nano-maya-l/`: Mistral 5 Nano Maya-L, two shards (44,087,605,248 and 15,873,604,288 bytes).

At the owner's request `bolt-llamacpp` was retired on November 23, 2026. Its 22.0 GB IQ2 GGUF (`models/engine-tests/bolt-iq2`, SATA) was deleted the same day at the owner's request.

## Current placement

Installed engines, builds and environments stay on the Linux filesystem.

Per-drive usage and unused weights: run `python3 scripts/weights_tracker.py` (report in
`data/weights-tracker/latest.md`); last audit in [STORAGE-STATUS-20261108.md](evidence/STORAGE-STATUS-20261108.md).

| Model group | Access during inference | Required drive | Stable checkpoint path relative to repository |
| --- | --- | --- | --- |
| DeepSeek Flash 1214 IQ1_M (Maya and Strata) | Streams experts and Engram | One NVMe device for all seven shards and both packs | `models/atomicchat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF/IQ1_M/` |
| Qwen3.8-27B AutoRound, shared by HyperQwen/vLLM and SGLang | GPU-resident after loading | Samsung SSD 870 QVO SATA | `models/engine-tests/qwen38-27b-hyperqwen-fast` |
| Qwen3.8-Flash-Next IQ3_XXS, Strata | SSD-streaming with GPU/RAM caches | Sabrent Rocket 4.0 1 TB NVMe | `models/strata/models/IQ3_XXS` |
| Inkling 2 Mini 26B SQ-10, Strata | GPU-resident across both cards | Samsung SSD 870 QVO SATA | `models/strata/models/inkling-2-mini` |
| Qwen4-35B-A3B UD-IQ4_XS, Strata + DFlash2 | 8,261 experts in VRAM, remaining experts in host RAM | Samsung SSD 870 QVO SATA | `models/strata/models/qwen4-35b-a3b` |
| Tencent Hy4-Flash 220B-A12B SQ-96, Strata | Experts in RAM, Engram table streamed from NVMe | Sabrent Rocket 4.0 1 TB NVMe | `models/strata/models/hy4-flash` |
| GLM-5.3-Flash Maya-S24, Maya | SSD-streaming with GPU/RAM caches | Sabrent Rocket 4.0 1 TB NVMe | `models/maya/Maya-S24` |
| Muse Glimmer 1.5 30B UD-Q4_K_XL and its DFlash 2 drafter, llama.cpp | GPU-resident across both cards | Samsung SSD 870 QVO SATA | `models/engine-tests/muse-glimmer-1.5-30b-gguf` |
| Mistral 5 Nano 95B-A7B Maya-L, Maya (`maya-nemochonk`) | 2,278 routed experts in VRAM, the rest in pinned host RAM, none streamed from SSD | Samsung SSD 870 QVO SATA | `models/engine-tests/nemochonk-nano-maya-l` (tokenizer files in `tokenizer/` beside the shards) |
| ComfyUI images (Qwen Image 2.1 Turbo, FLUX3 Klein, MiniMax H3 Image) | GPU-resident after loading; the MiniMax H3 text encoder (27 GB) stays in system RAM | Samsung SSD 870 QVO SATA | `models/comfy-images` |
| ComfyUI video (Wan 2.2 5B, LTX 2.3 Mesh) | GPU-resident after loading | Samsung SSD 870 QVO SATA | `models/comfy-video` |
| Tela MiniMax H3 (Image and FL2VA INT4, text encoder, VAEs, turbo LoRA) | DiT partly resident on the 3080 Ti, partly streamed from pinned host RAM; text encoder memory-mapped in RAM (owner-approved exception) | Samsung SSD 870 QVO SATA | `models/tela-h3` |

The complete `models/engine-tests` directory is a link to
`llm-models/linux-nvidia/engine-tests` on the mounted SATA SSD. It includes the
kept dense checkpoint. Superseded trial weights and preparation inputs were
removed in the [unused-model cleanup](evidence/UNUSED-MODEL-CLEANUP-20261027.md); their
benchmark evidence and provenance remain preserved.
The alias keeps existing engine, router, desktop and tooling paths stable. The
actual mount mapping and the checksum migration manifest are private local state.

The SATA filesystem is exFAT. It cannot preserve the source's shared hardlinks,
so source files that shared an inode become separate regular files there. Model
contents are verified byte for byte. No engine build or virtual environment is
moved to exFAT. If the SATA mount is missing, restore the mount before launching
Qwen; do not create a replacement dense checkpoint on NVMe.

The owner-only `data/storage-mount.json` records the local SATA UUID and mount
point. Dense preflight checks the exact mounted UUID and, when absent, attempts
`udisksctl mount --no-user-interaction` for that device. An unexpected mounted
drive is preserved and refused. Desktop authorization controls mounting: before
login or in a session without permission, mount the drive in Files/Disks before
using dense Qwen. No new system-wide boot mount is installed.

## Enforcement and future downloads

Each kept profile records its access type, required drive transport and checkpoint
alias in `config/maintained-profiles.json`. The launchers resolve actual weight
files through links and check their block-device ancestry with `findmnt` and
`lsblk`. GPU- and RAM-resident launches require SATA. SSD-streaming profiles default to
NVMe. A wrong drive, missing checkpoint or unknown transport stops startup.
The checks run before launching the selected engine; numerical, placement,
memory, thermal and process-ownership safeguards remain unchanged.

Before a download, resolve the intended mount for each checkpoint, shard, auxiliary pack, partial download and cache. Check the nearest existing parent with `findmnt -T`, then verify physical drive ancestry with `lsblk -s`. Confirm the configured SATA UUID and available space. Stop on any mismatch. Classify each engine by weight access during generation, independent of architecture or file format.
GPU/RAM-resident weights and dense trial downloads go directly to SATA;
SSD-streamed expert/model packs go to NVMe. Use stable local aliases where needed.
Keep auxiliary packs with their parent streamed model. Avoid staging a second
resident-model weight copy on NVMe. Keep new profile metadata consistent with the
physical location and run:

```bash
python3 scripts/storage_policy.py                 # inspect every profile
python3 scripts/storage_policy.py qwen27b-hyperqwen
```

Before relocating existing weights, copy to a fresh destination, verify every file
with SHA-256, stop only the owned idle worker for cutover, validate every affected route with a short DSH tool call and owned unload, then remove the verified source copy with owner approval. Never remove a source
before the destination contents and launch paths have passed validation.

## Benchmarks and migration evidence

The [October 27 matched benchmark](evidence/BENCHMARK-20261027-101219.md) predates the storage
move. Its NVMe storage inventory remains correct for the time of measurement.
Prefill and decode figures are preserved as historical observations, rather than
new SATA-load measurements. The relocation checks validate loading and short
responses on both dense engines without repeating the full speed suite.

Private dated migration evidence retains the original and destination paths,
per-file SHA-256, source inode/size/mtime snapshots, physical-drive checks,
cutover/restore state and smoke-test responses. The public reference contains
this policy and sanitized launcher/profile updates, without live mount paths or
model weights.

## Completed migration checks

All 263 files (104.63 GB of logical file content) passed SHA-256 comparison.
Both HyperQwen/vLLM and SGLang loaded the SATA checkpoint through their existing
router IDs and returned the expected short reply. HyperQwen was restored as the
default, the temporary reservation was removed, and the verified NVMe source copy
was deleted, releasing approximately 82.72 GiB of unique checkpoint content.
The 27 local regression tests and launcher syntax/compile checks passed.
All four streamed-engine profiles retain NVMe placement; benchmark values and
long-context qualifications were preserved.

## Unused-model cleanup

The [October 27 cleanup](evidence/UNUSED-MODEL-CLEANUP-20261027.md) removed unused model
and preparation payloads after dependency and performance review. The active
checkpoint aliases and four unique base model packages remain. Do not recreate
superseded downloads merely because a historical test references their old paths.
