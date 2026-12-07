# Tela engine trial for MiniMax H3 — December 7, 2026

**Trial only. Not a route, launcher or ComfyUI change.** The owner approved this test plan on December 7 ("Approve plan as written"). The plan included one exception: during the Tela trial process only, DiT blocks and the text encoder may stay in host RAM. Production stayed untouched: no `maintained-profiles.json`, `comfy-runtime.json`, router, launcher or ComfyUI edits. Everything ran on the RTX 3080 Ti (`CUDA_VISIBLE_DEVICES=0`); the RTX 3080 was not used.

## Versions and files

| Item | Value |
|---|---|
| Engine | [sfumato-ai/tela](https://github.com/sfumato-ai/tela) v0.5.1 (tag commit `63118a0963d7`), prebuilt `tela-linux-x86_64.tar.gz`, SHA-256 `7bc1b9b867c69da75e1ee7537f43bc279816f87f3cc8e76def5c0985e9bd0b7b` (matches the release `SHA256SUMS.txt`) |
| Install | `runtimes/tela/v0.5.1/` (ignored). The release bundles its own `libcudart.so.12` and `libcublasLt.so.12`, so no separate cuBLAS and no source build were needed. System CUDA was not touched. |
| Driver | 615.71.09 (CUDA 13.4 user-mode driver) |
| `tela doctor` | RTX 3080 Ti sm_86 "supported", 2 checkpoints, cache writable, ffmpeg/ffprobe ok |
| ffmpeg | Tela runs `ffmpeg` and `ffprobe` for PNG/MP4 output, and neither is installed system-wide. For the trial commands only, `PATH` pointed at the ffmpeg 9.0.1 static build already in `~/.hermes/tools/ffmpeg-9.0.1-linux-x64/bin` (libx264 and AAC; `ffmpeg` SHA-256 `771831e4…e180`). Nothing was installed. |
| Weights | `models/engine-tests/tela-h3-trial/` on SATA, 44.83 GB, `TELA_MODELS` set to it, `COMFYUI_MODELS=off`, `TELA_CACHE=runtimes/tela/cache` |

Every weight file matched its Hugging Face LFS SHA-256:

| File (under `tela-h3-trial/`) | Source repo @ rev | Bytes | SHA-256 |
|---|---|---:|---|
| `text_encoders/qwen3vl_32b_minimax_h3_int4.safetensors` | sfumato-ai/MiniMax-H3-INT4 @ `7b3aca37f1a8` | 14,725,124,160 | `55aa13b2a012ca32f09f1c898e93f66344f3b897559068d11733dabff6ac0a6b` |
| `diffusion_models/minimax-h3-fl2va-int4.safetensors` | sfumato-ai/MiniMax-H3-INT4 @ `7b3aca37f1a8` | 11,776,375,210 | `2ac9f51e2aa70aa4e2808fd0c8d3f8d45965a5b5bf2e2242728fb0bccee47153` |
| `diffusion_models/minimax-h3-image-int4.safetensors` | sfumato-ai/MiniMax-H3-INT4 @ `7b3aca37f1a8` | 11,785,306,586 | `4dadf4aaef6200671e774066249eaa2faf06aa3184bef11f913f4230930ffa05` |
| `vae/minimax_h3_video_vae_int8_convrot.safetensors` | Comfy-Org/MiniMax-H3 @ `4b53a3519143` | 2,811,065,184 | `52a2c8c73583c86e4f41cdcce3a6ad0ea562987bc0bf3d60a0cef5f5c8e60c0e` |
| `vae/minimax_h3_audio_vae_fp32.safetensors` | Comfy-Org/MiniMax-H3 @ `4b53a3519143` | 605,254,808 | `8e505d95dd1561d47abd43d4238fd40d9bb1ae9e147ed0a4cba778d76ae4db48` |
| `vae/ostris_h3_image_vae_fp16.safetensors` | ostris/ostris_h3_image_vae @ `98d01c458011` | 1,168,505,512 | `4df6e2d4f36682c1c3c61bb11fcf862467a1ac261033cd520ec9a873d73a029c` |
| `loras/minimax_h3_fl2v_turbo_8step_v1.0_768p_comfyui_bf16.safetensors` | lightx2v/Minimax-h3-Turbo @ `ff0edf44b7a9` | 1,956,193,000 | `08cfe946033af7d27719b964b6e0a0e50c32138daabbd6ce4137e23df6bf9980` |

- **Turbo LoRA source.** Tela's `docs/cli.md` gets this file name from `Comfy-Org/MiniMax-H3`, but that repo only has `..._8step_v1.0_comfyui_bf16` (without `768p`). The file with exactly the name the docs use comes from its original publisher, lightx2v.
- **Extras not downloaded.** Tela's documented 8-step text-to-video recipe uses the optional 21 GB INT8 FL2VA checkpoint. Its docs also say LoRAs run on INT4 checkpoints through `:branch`, so the trial used the INT4 FL2VA file with the LoRA as a branch instead. Also skipped: the optional FP16 video VAE (5.2 GB), the official H3 image VAE (the Ostris one is the default), Ref2VA, pi-H3 adapters, NVFP4 and Viggle files.

## Guard

Each Tela command ran through a trial-only wrapper (`data/tela-trial-20261207/tela_guard.py`, ignored). It does the same admission and checks as `scripts/comfy_run.py` / `comfy_worker.py`:

- **Admission:** `gpu-unlock-health` VERIFIED, router idle, no other GPU owner or CUDA process, both cards idle.
- **Lock:** `data/GPU-LOCK` held as owner `tela-trial` and released afterwards.
- **Cgroup limits:** a transient `systemd --user` service with MemoryHigh 87.77 GiB and MemoryMax 89.77 GiB, swap unlimited, OOMPolicy kill.
- **Sampling every 2 s:** SwapGuard (30 s window, swap writes ≤ 1 MiB/s, reads plus writes ≤ 8 MiB/s, full PSI ≤ 10 %, treated as inference for the whole run), host MemAvailable ≥ 2 GiB, free VRAM ≥ 256 MiB per card, temperature < 100 °C. Three bad samples stop the run.
- **VRAM budget:** Tela ran with `--vram-budget 10gb` (10,240 MiB) to stay above the floor.
- **Relaxation:** the only one versus the ComfyUI entries is that Tela keeps part of the DiT (`refiner=pinned`, 6.5 GB mapped / 9.9 GB host heap) and the 13.95 GB W4A8 text encoder (memory-mapped) in host RAM and streams them. Tela does not print a pinned-only figure, so the table below gives the whole cgroup peak.

**No run tripped the guard, had an OOM or swapped. After every run both cards were back at 1 MiB with no process left.**

## Validation renders (seed 27001)

The image prompt is the fox caption from `scripts/comfy_run.py`, used by the November 15 `minimax-h3-image` test. The video prompt is the fox prompt from `scripts/comfy_video_entries.py`. Each figure is a single observation. Tela starts cold for every CLI run (new process), but the weight files were already in the page cache.

| Run | Settings | Ready (load) s | Text encode s | DiT s (s/step) | Decode s | Tela total s | Guard wall s | Lowest free VRAM 3080 Ti MiB | Peak cgroup RAM GiB | Swap | Max temp °C | Result |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2a image | 1024², 6-step PDD (Tela's default for this checkpoint), euler, cfg 1, `dit=w4a8`, Ostris VAE | 1.4 | 1.26 | 2.19 (0.37) | 0.15 | 5.11 | 11.5 | 2,513 | 8.2 | 0 | 36 | pass |
| 2a image | 2048², same | 1.3 | 1.27 | 6.64 (1.11) | 0.41 | 8.57 | 17.6 | 2,171 | 11.3 | 0 | 45 | pass |
| 2b video | FL2VA INT4 `dit=w4a8`, `vae-video-dec=int8`, turbo LoRA 1.0 `:branch`, 8-step knots, shift 6/3, euler, cfg 1, 512x288, 39 frames, `--audio generate` | 1.6 | 1.58 | 5.98 (0.75) | 1.03 (video + audio) | 9.24 | 17.6 | 2,275 | 13.4 | 0 | 51 | pass |

- **Image streaming:** at 1024², 6 of the 50 DiT blocks were streamed from host RAM, and 7 at 2048².
- **Video streaming:** 16 of the 50 blocks were streamed, and the LoRA branch took 1,865.5 MiB of VRAM.
- **Text encoder:** it is moved off the card after each encode.
- **Video output:** H.264 512x288, 39 frames at 24 fps (1.625 s), plus an **AAC stereo 32 kHz audio track** (1.625 s, mean −28.9 dB, peak −17.8 dB).
- **Prompt rerun:** the first video attempt read its prompt file with a stray trailing `'` (a mistake in how I extracted the prompt). The timings were the same; it was rerun with the clean prompt, and only that rerun is reported and kept.
- **Checked by eye:**
  - 1024² and 2048²: correct subject (red fox, pine tree, snow, warm side light), sharp fur, no line artifacts or blur.
  - Video, frames 0, 19 and 38: the fox turns its head toward the camera on a snowfield, with smooth motion and no artifacts. There is no pine tree; the video prompt does not ask for one.

## `tela serve` (2c)

`tela serve --listen 127.0.0.1:8765 --checkpoint minimax-h3-image-int4.safetensors --quant dit=w4a8 --lora none --image-vae auto --vram-budget 10gb`, under the same guard.

| Step | Result |
|---|---|
| Ready (`/health` ok) | 2.0 s; `preload_codecs: true` |
| `POST /v1/images/generations` (fox, 1024², seed 27001, b64) | 200 in 5.35 s; **byte-identical** to the CLI 1024² image |
| `POST /v1/videos` (per-request `model` = FL2VA INT4, LoRA/knots/shift in `options`, 512x288, 39 frames, audio generate) | 202, then `completed` after polling; 12.0 s from request to completion (Tela: 11.1 s, DiT 5.72 s); `/content` download is **byte-identical** to the CLI video (audio track present) |
| VRAM in use before `/free` | 9,694 MiB (3080 Ti) |
| `POST /free` | 200 in 1.17 s; 274 MiB still in use (CUDA context of the live process) |
| Server stopped (`systemctl --user stop`) | both cards 1 MiB, no Tela process left, unit inactive, lock released |
| Guard over the session | lowest free VRAM 2,271 MiB, peak cgroup RAM 13.6 GiB, swap 0, max 53 °C, no trip |

## Side-by-side with ComfyUI `minimax-h3-image` (step 3)

Same fox caption and seed 27001. The ComfyUI runs used `scripts/comfy_run.py --model minimax-h3-image --size N` through `visible_terminal.py foreground`; it also renders seed 27002, which is listed for completeness. Each is a single observation. The two stacks differ:

- **ComfyUI:** Q3_K GGUF denoiser on the 3080 Ti, INT8 text encoder streamed from RAM through the 3080, official VAE on the 3080.
- **Tela:** INT4 W4A8 denoiser, W4A8 text encoder and Ostris VAE, all on the 3080 Ti alone.

| | Tela 1024² | ComfyUI 1024² | Tela 2048² | ComfyUI 2048² |
|---|---:|---:|---:|---:|
| Sampling, 6 steps (s) | 2.19 (0.37/step) | 6.1 (1.02/step) | 6.64 (1.11/step) | 13.5 (2.25/step) |
| First image, request to file (s) | 5.1 (Tela total, cold process) | 48.1 (cold load: ComfyUI's 27 GB encoder was not in page cache) | 8.6 | 27.5 (encoder file still cached) |
| Second image, new seed same prompt (s) | — | 7.1 (seed 27002) | — | 15.2 (seed 27002) |
| Process start to finish (s) | 11.5 | — | 17.6 | — |
| Lowest free VRAM 3080 Ti / 3080 (MiB) | 2,513 / unused | 2,121 / 6,962 | 2,171 / unused | 1,961 / 6,962 |
| Lowest host RAM available (GiB) | 79.0 | 60.0 | 75.8 | 60.1 |
| Guard trips | none | none | none | none |
| Output | correct, sharp | correct, sharp | correct, sharp | correct, sharp |

- **Sampling:** Tela's DiT sampling was about 2.8x faster at 1024² and 2.0x at 2048², on one card instead of two.
- **First image:** the gap is larger, but it mixes in ComfyUI's cold load of a 27 GB encoder from SATA, so it is not like for like.
- **Quality:** both images are correct. No quality metric was computed; the two quantizations give different images from the same seed.
- **ComfyUI runs:** both passed, with the reservation released and both cards back at 1 MiB.

## Not done / limits

- **Not production:** no router entry, launcher, profile or public export change. Samples were in `assets/samples/comfy/tela-trial/` and not exported (later the same day they moved into the reviewed sample set as `tela-h3-*`, see [TELA-H3-ENTRY-20261207.md](TELA-H3-ENTRY-20261207.md)).
- **Single runs:** one prompt and one seed for each mode. No 4096²+ or native 16 MP stills, no 720p/1080p or longer video, no Ref2VA, image-to-video, LoRA swap or multi-request soak.
- **Guard sampling:** lowest free VRAM comes from 2-second samples, so short peaks can be missed.
- **Pinned RAM:** Tela did not report its pinned host memory separately; the cgroup peak (≤ 13.6 GiB) is the upper bound.
- **Engine age:** Tela is 8 days old and made several releases on December 6 alone (v0.4.36 to v0.5.0); pinning a version would matter if it were ever adopted.

Raw numbers: [validation-results/20261207-tela-h3-trial.json](validation-results/20261207-tela-h3-trial.json).
