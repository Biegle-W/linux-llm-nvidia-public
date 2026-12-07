# Qwen4-35B-A3B moved to Strata 0.2.28 + PR #7797 with the DFlash2 drafter (December 7, 2026)

Owner: "switch both" (after a side test on both servers; validation test only). Source of the settings: lcz.me topics 3611, 3597, 3604 and 3630; no forum attachments were downloaded.

## What changed

| | Before | After |
|---|---|---|
| Engine | Signed Strata v0.2.27 release package (q4_lite shape engine 0.1.74) | Source build of Niko1221/Strata main `f60fcb314` (v0.2.28 `e654c315` merged) + cherry-pick of pull request #7797 `9ebb780e2` (Qwen4 DFlash2 shapes), CUDA 13 sm_86, q4_lite, native experts, engine 0.1.75.0 |
| Control | release control 0.1.74.4 with its bundled Python | the build's own `terminal/strata.py` (0.1.75.0) with a `.venv` copied from the PR #7774 build |
| Folder | `runtimes/strata-manual/0.2.27-qwen4-20261204` | `runtimes/strata-qwen4-df2-f60fcb3` |
| CUDA libraries | the package's own | `runtimes/engine-tools/.../nvidia/cu13/lib` |
| Drafting | MTP layer `mtp/rt`, `--spec 2` | DFlash2 drafter: Hugging Face `RadixArk/Qwen4-35B-A3B-Dflash2` (`model.safetensors` sha256 `50dd263ecee4…`, matches the publisher), packed to Q8 with the build's `terminal/tools/dflash2_pack.py` (`dflash2/dflash2-qwen4-q8.pack`, 539 MB, sha256 `1893319cd75f…`), block-input tap |
| Experts in VRAM | 7,476 of 10,240 | 8,308 of 10,240 (no 2 GiB MTP layer) |

The run config names the pack and the tap (`drafting`, `draft_model`, `draft_tap`); the control then writes `--draft dflash2 --draft-fallback none --spec 6 --draft-conf 0.35 --draft-tap block-input` and its bundled draft vocabulary (without the named pack it drops DFlash2 for Qwen4). Weights, converted pack, context (131,072), cards (both, automatic layer split), int8 K/V, API name and thinking default are unchanged. `serve/server.py` carries the managed idle adapter (`scripts/native_idle_policy.py`); unpatched SHA-256 `38cc968d15d7…`, the same file as the 0.2.27 release control.

## Side test before the switch

Same prompts on every arm, 3 runs, medians, temperature 0, thinking off: chat (256 tokens of prose), agent (code rewrite after a tool result, 256 tokens), cold prefill at 3,689 and 14,795 tokens. Tool call and follow-up correct in every arm. Strata numbers are the engine's own; Seppia returns no timings, so its decode is the stream rate and its prefill is prompt tokens over the logged prefill time.

| Arm | Engine | Drafting | Chat decode | Agent decode | 4K prefill | 16K prefill | Drafts accepted (chat / agent) | VRAM used (Ti / 3080) |
|---|---|---|---|---|---|---|---|---|
| prod | Strata 0.2.27 release, through the router | MTP spec 2 | 197.2 | 320.5 | 2,947 | 4,907 | not read | 11.25 / 9.31 GiB |
| M | new build | MTP spec 2 | 205.6 | 284.2 | 2,923 | 4,911 | 109/146, 158/160 | 11.24 / 9.30 GiB |
| M4 | new build | MTP spec 4, min-p 0.5 | 190.0 | 314.1 | 2,953 | 4,997 | 115/180, 194/220 | 11.26 / 9.32 GiB |
| **C** | new build | DFlash2 spec 6, conf 0.35, block-input | **212.0** | **380.5** | **4,305** | **7,261** | 133/229, 205/233 | 11.45 / 9.34 GiB |
| D | new build | DFlash2 spec 5, conf 0.2 | 212.3 | 388.5 | 4,287 | 7,242 | 143/291, 206/239 | 11.43 / 9.32 GiB |
| E | new build | DFlash2 spec 6, conf 0.7 | 196.9 | 396.0 | 4,295 | 7,250 | 104/118, 208/227 | 11.45 / 9.34 GiB |
| S | Seppia 0.5.0 (official Linux release, checksum verified), RTX 3080 Ti only | DFlash2 + Seal2 K/V | 120.8 | 174.1 | about 4,000 | about 5,060 | 1.36 / 4.8 tokens per round | 11.3 GiB / unused |

Arm C is what the entry now runs: chat +8%, agent +19%, 4K prefill +46%, 16K prefill +48% against prod. Seppia uses one GPU only; on the 12 GB card alone it generates 39-46% slower than prod on two cards, so it was not taken further (trial files in `runtimes/seppia-trial-0.5.0`, no route). The engine prints that on a 12 GB card MTP was faster in most of its own measurements; these runs show the opposite on this pair.

## Validation test (strict DSH tool-call check only)

`scripts/daily_engine_update.py --smoke-current qwen4-35b-strata` after restarting the hub and the router: **pass** (read-tool round trip, follow-up, owned unload).

| | v0.2.27 + MTP (Dec 4) | new build + DFlash2 |
|---|---|---|
| Prompt read (tok/s) | 2,734 | 3,792 |
| First token (s) | 2.17 | 1.62 |
| Decode (tok/s) | 153.0 | 132.1 |
| Drafts accepted | 22 of 23 | 20 of 46 |

Single run each. The check's answer is a 40-token tool call from a cold start, where the MTP layer drafted better; the follow-up decoded at 168 tok/s and the longer answers of the side test are faster with DFlash2. No gBench, no quality or ranking test (owner's rule), no long-context run. Result: `docs/evidence/validation-results/20261207-qwen4-35b-strata-dflash2.json`. No desktop session was logged in, so the side test ran over SSH without the visible terminal.

## Pin and rollback

The route stays pinned (`config/daily-update.json` `pinned_profiles`): the automatic Strata updates leave it alone; it moves only on the owner's word. Rollback: the v0.2.27 release stays in `runtimes/strata-manual/0.2.27-qwen4-20261204` and the MTP files stay on disk; copy the pre-images from `data/qwen4-dflash2-2026-12-07/pre-images/` back over the repository files and restart the hub and the router.
