# Tela MiniMax H3 added as a desktop entry — December 7, 2026

The owner asked for this ("add the Tela entry", December 7) after the [trial](TELA-H3-TRIAL-20261207.md). It is a **new desktop entry** like the ComfyUI image and video entries; it is not a router or DSH route. The ComfyUI `minimax-h3-image` entry and every other entry are unchanged.

## What the entry is

| Item | Value |
|---|---|
| Launcher | Desktop "Tela MiniMax H3" → `visible_terminal.py foreground -- scripts/tela_run.py --serve --foreground-backend` (installed by `scripts/install_comfy_shortcut.py`) |
| Engine | Tela v0.5.1, pinned in `config/tela-runtime.json`: release asset SHA-256 `7bc1b9b8…0b7b`, `bin/tela` `2068b5d2…8f8d`, `lib/libtela.so` `f4a9559c…470c` (checked at every start) |
| API | `tela serve` on `127.0.0.1:8765` (loopback only): `/v1/images/generations` (H3 Image, default model) and `/v1/videos` (FL2VA text-to-video with audio). The request templates are under `modes` in `config/tela-runtime.json`. |
| Card | RTX 3080 Ti only (`CUDA_VISIBLE_DEVICES=0`), `--vram-budget 10gb`; the RTX 3080 stays idle but is still guarded |
| Weights | `models/tela-h3` → SATA `llm-models/linux-nvidia/tela-h3`, 7 files, 44.83 GB. They were moved by rename from `engine-tests/tela-h3-trial` on the same drive; nothing was downloaded. Publisher SHA-256 and SATA placement are checked at every start, as for the ComfyUI entries. |
| ffmpeg | Pinned copy of the same static 9.0.1 build in `runtimes/tela/ffmpeg-9.0.1/` (`ffmpeg` `771831e4…e180`, `ffprobe` `59e81a32…56c0`). Only the Tela worker puts it on its `PATH`; nothing depends on `~/.hermes/tools` any more. |
| Engine updates | Listed in `config/daily-update.json` `monitored_engines` (`tela`, stable channel, `installed_release` v0.5.1). `daily_engine_update.py --check-only` reports new releases; they are installed by hand and verified only by the short validation (`tela_run.py --validate`). On December 7 it already reports **v0.5.4**, which is not installed. |
| Licence | Tela: Sfumato Source-Available Community License 1.0 (commercial use needs a separate licence). Weights: MiniMax H3 community licence (territory and commercial limits). |

## Guards and the RAM exception

- **Coordinator `scripts/tela_run.py`:** the same admission as `comfy_run.py`:
  - GPU unlock VERIFIED, router idle, no `data/GPU-LOCK`, no other CUDA process, no ComfyUI unit, both cards idle.
  - It then takes the shared `data/GPU-LOCK` (owner `tela-minimax-h3`), so the router and ComfyUI stay off the GPUs while it runs, and releases it on exit.
- **Worker `scripts/tela_worker.py`:** runs in `llm-tela-h3.service` with the shared ComfyUI limits from `config/comfy-runtime.json` `guard_policy`.
  - Cgroup: MemoryHigh 87.77 GiB / MemoryMax 89.77 GiB, swap unlimited, OOM kill.
  - Swap and pressure: SwapGuard churn and PSI limits, with 15 % full PSI while loading.
  - Every 2 s: host MemAvailable ≥ 2 GiB, ≥ 256 MiB free VRAM on each card, temperature < 100 °C. Three bad samples stop the worker.
  - It stops itself after 600 s idle, read from the server's `/health` job counters.
- **RAM exception (owner-approved December 7, this entry only):** Tela keeps part of the DiT (`refiner=pinned`, about 10 GB of host heap) and the 13.95 GB W4A8 text encoder (memory-mapped) in host RAM and streams them to the card. `config/comfy-runtime.json` keeps `cpu_weight_offload: false`, and all other models keep the all-on-GPU checks; `tests/test_tela_entry.py` asserts both.

## Validation (short test, owner rule)

The test ran through the entry's own coordinator and worker: `visible_terminal.py foreground -- scripts/tela_run.py --validate --foreground-backend`. That is the launcher's path, except that it sends two requests and stops instead of waiting for requests. Seed 27001, fox prompts as in the trial.

| Step | Result |
|---|---|
| Hash and placement checks (engine, ffmpeg, 7 weight files, SATA) | pass |
| `tela serve` ready | 3.1 s after the worker started (Tela: 1.88 s) |
| 1024² image, `/v1/images/generations` | pass, 37.3 s: text encode 32.0 s (the first encode read the 13.95 GB encoder from SATA), DiT 2.24 s, decode 0.17 s; PNG **byte-identical to the trial image** |
| 512x288, 39-frame video with audio, `/v1/videos` | pass, 42.2 s from request to download: switching to the FL2VA checkpoint read it from SATA (30.6 s); render 9.8 s (DiT 5.74 s, encode 1.85 s, decode 1.06 s). H.264 plus AAC audio; clip **byte-identical to the trial clip** |
| Guard over the session | no trip; lowest free VRAM 2,271 MiB (3080 Ti) / 9,928 MiB (3080); peak cgroup memory 30.3 GiB (includes page cache of the streamed files); host RAM available ≥ 80.3 GiB; swap 0; full PSI 0; max 54 °C |
| Stop | owned stop, unit inactive, lock released, **both cards 1 MiB**, no Tela process left |

- **Checked by eye:** the outputs are byte-identical to the trial outputs, which were looked at then (correct subject, no line artifacts, no blur).
- **Speed:** the times above are first requests after start, with the weights read cold from SATA. Repeat requests in the trial took 5.1 s per image and 9.2 s per clip.
- **Not exercised:** the 600 s idle stop did not run in this test. It uses the same timer and logic as the ComfyUI worker.

## Changed files

- **New:** `config/tela-runtime.json`, `scripts/tela_run.py`, `scripts/tela_worker.py`, `tests/test_tela_entry.py` (8 tests).
- **Changed:** `scripts/install_comfy_shortcut.py` (adds the Tela shortcut) and `config/daily-update.json` (monitored engine).
- **Docs:** CURRENT-STATE, HISTORY, STORAGE-POLICY, ENGINE-UPDATE-RUNBOOK and the docs index.
- **Samples:** the three trial outputs moved into the reviewed sample set (`tela-h3-1k.png`, `tela-h3-2k.png`, `tela-h3-fl2va-512x288.mp4`) with manifest rows. `sync_public.py` lists them and the new public files.
- **Raw numbers:** [validation-results/20261207-tela-h3-entry.json](validation-results/20261207-tela-h3-entry.json).
