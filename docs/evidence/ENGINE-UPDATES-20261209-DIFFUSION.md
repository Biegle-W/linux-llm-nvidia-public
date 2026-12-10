# Diffusion engine updates and pinned Strata route checks — December 9, 2026

At the owner's request ("update all three diffusion engines, and check their updates too"), hands-on updates were run for **Tela**, **ComfyUI**, and **Raylight**, and upstream updates were checked (read-only, no swap) for the two pinned Strata LLM routes (**`qwen4-35b-strata`** and **`flash-next-strata`** Qwen engine).

| Component | From | To | Result |
|---|---|---|---|
| **Tela** (`tela-minimax-h3`) | `v0.5.1` (`63118a09`) | `v0.5.18` `cu134` (`009e6da6`) | **rolled back to `v0.5.1`** (HTTP 400 on `/v1/videos`: upstream changed `lora` and `quant` to `HttpPolicy::deny`) |
| **ComfyUI** (image + video) | `v0.46.0` (`a277b5bf`) | `v0.48.0` (`96489a73`) | **promoted** (all 7 checks + both `--check-ui` checks pass) |
| **Raylight** (video stack) | `1.11.0` (`b2ecc023`) | `1.12.0` (`ec9376fe`) | **promoted** (patch refreshed, Wan 2.2 5B trial stage moved from USP=2 to CFG=2 per upstream; 12.4% faster) |
| **`qwen4-35b-strata`** (pinned) | Strata `f60fcb3` + PR #7797 (`0.1.75.0`) | Strata `v0.2.29` signed `q4_lite` `0.1.77` + control `0.1.78` | **update available (not swapped — pinned)** |
| **`flash-next-strata` Qwen engine** (pinned) | Qwen engine `0.1.65` (`v0.2.19`) | Qwen engine `0.1.73` (`v0.2.25`/`v0.2.29`) | **keep pinned at `0.1.65`** (no newer Qwen engine shipped yet) |

---

## 1. Tela `v0.5.1` → `v0.5.18` (`cu134`) — **Rolled back**

- **Upstream review:** `v0.5.2`–`v0.5.18` adds CUDA 13.4 builds (`tela-linux-x86_64-cu134.tar.gz`, matching this host's CUDA 13.4 driver `615.71.09` with `L2::cache_hint` enabled), W4A8/H3 speedups (PR #110), `res_multistep`, AnyFlow 2.0, BSL-1.1 licence (`LICENSE`), and 9 live regression fixes (PR #192, PR #195). However, `v0.5.18` also hardened HTTP request parsing in `native/src/engine/options.cpp`, setting `HttpPolicy::deny` on both `lora` and `quant`.
- **Staged & verified:** Downloaded `tela-linux-x86_64-cu134.tar.gz` (SHA-256 `3573c306f00aebbd8a2b77943d00e5ab520d512714943212fcd140773831466f` matched `SHA256SUMS.txt`). `tela doctor` passed (`RTX 3080 Ti (sm_86) | CUDA 13.4 | l2_hints=on | supported`).
- **Validation (`scripts/tela_run.py --validate --foreground-backend`):**
  - `tela serve` ready in `1.84 s`.
  - **1024² image (`/v1/images/generations`):** **PASS** in `4.82 s` (DiT `2.25 s`, encode `1.96 s`, decode `0.17 s`, SHA-256 `6a1ada83…caa4`).
  - **512x288 39-frame video (`/v1/videos`):** **FAIL — HTTP 400 Bad Request**. Upstream `HttpPolicy::deny` rejects per-request `quant` (`dit=w4a8`, `vae-video-dec=int8`) and `lora` (`minimax_h3_fl2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors:1.0:branch`), so a single `tela serve` process can no longer serve both `minimax-h3-image-int4` (`--lora none`) and `minimax-h3-fl2va-int4` (8-step turbo LoRA) over HTTP.
  - Owned teardown returned both GPUs to `1 MiB` and released `data/GPU-LOCK`.
- **Action:** Rolled back cleanly to `v0.5.1` via `data/tela-update-20261209/rollback.sh` (`tests/test_tela_entry.py` 8/8 OK). Pre-images and rollback script preserved under `data/tela-update-20261209/`.

---

## 2. ComfyUI `v0.46.0` → `v0.48.0` — **Promoted**

- **Upstream review:** 148 commits, 195 files (`v0.46.0` → `v0.48.0`, `96489a738aa2b10cf8505d63348543d5d9e0595a`). Highlights: Spark sparse attention, Ideogram 4.6, Fast PAN2, Direct3D-V3, model updates in `comfy/ldm/flux/layers.py`, `comfy/ldm/qwen_image21/model.py`, `comfy/ldm/minimax/`, `comfy/ldm/wan/vae2_2.py`, and frontend UX improvements.
- **Packages:** `requirements.txt` bumped 6 non-PyTorch entries; `av` already met `>=17.1.0`, so 9 packages updated in both `env-comfy` and `env-comfy-video`: `comfy-aimdo` `0.6.0` → `0.6.2`, `comfy-kitchen` `0.2.41` → `0.2.43`, `comfyui-embedded-docs` `0.5.17` → `0.5.19`, `comfyui-frontend-package` `1.59.6` → `1.61.13`, `comfyui-workflow-templates` `0.11.111` → `0.11.130` (plus 4 template sub-packages). **PyTorch unchanged** (`2.13.0+cu130` image, `2.11.0+cu130` video).
- **Install:** Fetched `96489a738aa2` into `runtimes/ComfyUI` (`git fetch --no-filter --refetch`), detached-checked out both `runtimes/ComfyUI` and `runtimes/ComfyUI-video` in place, installed only changed pins via `uv pip install`, regenerated both lock files, and updated `config/comfy-runtime.json`, `config/comfy-video-trial.json`, and `config/daily-update.json`.
- **Checks, before (`v0.46.0`) and after (`v0.48.0`):** run sequentially via `scripts/comfy_run.py --foreground-backend` under a pty (`script -qefc`); GPU unlock `VERIFIED`, both GPUs returned to `1 MiB` after every run, zero guard trips. Two seeds (`27001`, `27002`) per generation check; wall time in seconds (`first / second`).

| Check | `v0.46.0` wall (s) | `v0.48.0` wall (s) | Output |
|---|---|---|---|
| Qwen-Image 2.1 Turbo, 1024² | `8.10 / 4.06` | `8.11 / 4.06` | pixel-differs (comfy-kitchen 0.2.43 / qwen_image21); visually verified clean |
| FLUX.3 Klein, 1024² | `8.10 / 5.06` | `7.30 / 5.07` | pixel-differs (comfy-kitchen 0.2.43 / flux layers); visually verified clean |
| MiniMax H3 Image, 1024² | `19.23 / 7.09` | `110.33* / 7.09` | byte-identical |
| Wan 2.2 5B entry, 512x288, 33f | `21.26 / 20.23` | `22.26 / 20.36` | byte-identical |
| LTX 2.3 Mesh entry, 512x288, 33f | `37.45 / 36.44` | `37.43 / 36.40` | expected run-to-run variation |
| Wan prompt encoding (`prepare`) | `2.03` | `2.04` | pass |
| Wan through Raylight (`raylight`, on Raylight 1.11.0) | `46.87 / 32.52` | `46.70 / 32.53` | byte-identical |
| Page and workflow nodes (`--check-ui`, image & Wan entry) | — | pass | frontend `1.61.13` served, all custom nodes registered |

*\*Cold SATA read of the 27.1 GB MiniMax H3 text encoder on the first `v0.48.0` run; repeat request matched `v0.46.0` at `7.09 s`.*

- **Rollback:** `data/comfyui-update-20261209/rollback.sh` with pre-images in `data/comfyui-update-20261209/preimages/`.

---

## 3. Raylight `1.11.0` → `1.12.0` — **Promoted**

- **Upstream review:** 34 commits, 50 files (`b2ecc0237f55` → `ec9376fe4733`). Unified Comfy Kitchen quantized FSDP loader, uneven sequence padding fix in USP, MiniMax H3 Image support, distributed VAE decode fixes, `--disable-comfy-compiler` forwarding, and commit `7e4aa9323`: **disabled USP for Wan 2.2 5B TI2V** due to a visual regression (`ValueError: Wan 2.2 5B TI2V USP is disabled. Set Ulysses and Ring degrees to 1; CFG parallelism is supported.`).
- **Install:** Checked out tag `1.12.0` (`ec9376fe4733`) in `runtimes/raylight`; local patch `scripts/patches/raylight-native-ignored-gpu.patch` applied cleanly and was refreshed from `git diff` (new SHA-256 `84e683b7…875a`). Updated `scripts/comfy_video_trial.py` Wan 2.2 5B Raylight trial stage from `ulysses_degree=2, cfg_degree=1` to `ulysses_degree=1, cfg_degree=2` (with `FSDP=True`), and updated pins in `config/comfy-video-trial.json` and `config/daily-update.json`.
- **Checks on ComfyUI `v0.48.0`:**

| Check | Raylight `1.11.0` (USP=2) | Raylight `1.12.0` (CFG=2) | Audit & visual |
|---|---|---|---|
| Wan 2.2 5B entry (`wan22-5b`) | `22.26 / 20.36 s` | `20.38 / 20.37 s` | 2 GPUs, 1,602 audited modules |
| Wan prompt encoding (`prepare`) | `2.04 s` | `2.04 s` | 1 GPU, 243 audited modules |
| Wan Raylight stage (`raylight`) | `46.70 / 32.53 s` | **`42.76 / 28.50 s`** (-12.4% repeat) | 2 GPUs, 1,954 audited modules; mid-frame visually verified clean |

- Both GPUs returned to `1 MiB`, zero guard trips.
- **Rollback:** `data/raylight-update-20261209/rollback.sh` with pre-images in `data/raylight-update-20261209/preimages/`.

---

## 4. Upstream check of the two pinned Strata LLM routes (read-only)

1. **`qwen4-35b-strata` (pinned on Strata `f60fcb3` + PR #7797 source build, control `0.1.75.0`):**
   - **Update available:** PR #7797 was merged via combined PR #8211, and **Strata `v0.2.29`** (signed feed sequence `154`, already installed as control `0.1.78` on the other Strata routes) now ships an **official signed Linux CUDA 13 `strata-q4-lite-0.1.77-linux-x86_64-cuda-cuda13.tar.gz`** (`manifest_sha256: 56c8574b2813acf62be5f1296e6f772fd99f81742f99328176256b6a81b3ee57`) with built-in opt-in **DFlash2** drafting, the empty-answer code-fence fix, and updated MTP support. Open PR #9073 (`prefill/moe_fused_iq` register-lean loop for `sm_80+`, reducing `sm_86` spills) is not yet merged.
   - **Not swapped:** `qwen4-35b-strata` is explicitly pinned ("move only on owner request"); awaiting owner confirmation to move from the hand-built binary to the official `v0.2.29` signed `0.1.77` package + `0.1.78` control.
2. **`flash-next-strata` Qwen engine (pinned at `0.1.65` in `runtimes/strata-qwen/`):**
   - **No newer engine shipped:** Strata `v0.2.29` (feed sequence `154`) still points `strata-engine` for Linux CUDA 13 at **`0.1.73`** (`build_id: 5fc48465d8f7+cuda13.0`, unchanged since `v0.2.25`), which is already known to be 11–21% slower on `flash-next-strata` here.
   - **Recommendation:** Keep pinned at `0.1.65`; watch open PR #9073 (`sm_86` spill reduction in `moe_fused_iq`) for a future `strata-engine` release.
