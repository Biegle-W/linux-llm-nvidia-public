# Agent entry point

Private operational repo for the NVIDIA LLM server. Read this file, then [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md). Older dated notes are in [docs/HISTORY.md](docs/HISTORY.md); use them as evidence only, since much of it is superseded.

## Owner rules (still in force)

- Write everything in English: replies, docs, code comments, commits.
- Before any startup or GPU work, run `gpu-unlock-health status --brief` and require `VERIFIED`.
- Do not create `data/GPU-LOCK` unless the owner asks. If one exists, respect it; it blocks router load/unload for anyone but its owner.
- Engine updates: always promote unless the update breaks something (failed DSH/lifecycle check, invalid comparison, missing resource evidence, or a severe slowdown: under half the speed or over 3x TTFT). Small slowdowns, token-count and cache differences are warnings. Implemented in `scripts/update_policy.py` `compare_short`.
- Validation is a short real DSH tool-call round trip plus owned unload. No long stress or full-context runs unless asked. Report: model/quant, engine, prefill tok/s, TTFT s, decode tok/s, context, storage GB and location; label cache state and single-run results honestly.
- Run test/benchmark coordinators in a visible terminal: `python3 scripts/visible_terminal.py run --title "Name" -- /abs/command args`.
- After a test, unload and leave the router idle. Do not preload or reload a fallback model.
- Before any weight download, classify actual inference access and check the physical destination of every shard, auxiliary pack, cache and temporary download directory with `findmnt -T` and `lsblk`. Follow [STORAGE-POLICY.md](docs/STORAGE-POLICY.md). GPU/RAM-resident weights, including Inkling SQ-10 and Qwen4 Strata, go directly to SATA. SSD-streamed weights go to NVMe unless the profile has an explicit exception. All five DeepSeek UD-IQ1_S shards, including Engram, must share one NVMe device across Maya and Strata. Stop if the required mount is unavailable or the drive is wrong. Reuse verified weights and preserve the existing paths.
- Permanent deletion of active model weights or operational data needs the owner's explicit yes. **Non-active retired model weights may be auto-deleted without asking again** (owner rule, December 9, 2026; see [STORAGE-POLICY.md](docs/STORAGE-POLICY.md)), recording path and size freed in `docs/STORAGE-POLICY.md`. Keep edited-file pre-images under `data/<task>-<date>/`.
- Context increases are a proportional tradeoff (report % context gained vs % speed lost) and need quality/resource qualification before promotion.
- Never print, commit or export `data/local-api-key` or launch presets (they contain the key). Nonpersonal commits. Push routine work without asking (engine updates that pass, doc and record updates, fixes): private repo first, then the public export. Ask the owner first only when something big changed: an engine rolled back or a real break, a model/profile added, retired or swapped, weights or data deleted, router/serving/guard behaviour changed, or anything touching keys, privacy or what the public export includes. Never force-push.
- Do not touch other agents' uncommitted work.

## How the server is put together

- **Hardware:** RTX 3080 Ti 12 GB (PCI 01:00.0, index 0) + RTX 3080 10 GB (02:00.0, index 1), no P2P between them; i9-13900KS; ~91.8 GiB RAM. Models on SATA (GPU/RAM-resident) or NVMe (SSD-streaming, with documented exceptions), see [storage policy](docs/STORAGE-POLICY.md).
- **Router** `nvidia-model-router.service`: authenticated OpenAI-compatible API on port 10100 (loopback + Tailscale), key in `data/local-api-key`. One model worker at a time; requesting a model id loads it, idle workers unload after 600 s. `POST /router/select`, `POST /router/unload`, `/health`, `/v1/models` all need the key. Code: `network/` and shared cross-server router core in `router/shared/`.
- **Private model hub** `nvidia-model-hub.service` on 127.0.0.1:10101; workers listen privately on port 10000.
- **Registry:** `config/maintained-profiles.json` is the single source of truth for each entry's model, quant, engine, context, RAM budget and storage. `scripts/profile_catalog.py` loads it; the router re-reads it on each call.
- **Launchers:** dense Qwen via `scripts/supervise_dense.py`; MoE/native via `scripts/serve_router_moe.py` (Strata, Maya; no llama.cpp routes remain since Dec 5). `scripts/start_model.sh` and the desktop shortcuts go through the router. ComfyUI image/video (`scripts/comfy_run.py`) and Tela MiniMax H3 (`scripts/tela_run.py`, RTX 3080 Ti with approved host-RAM streaming exception) run from desktop launchers under `data/GPU-LOCK`.
- **Guards:** RAM/swap/pressure/GPU-free/temperature watch in `scripts/inference_swap_guard.py`; shared idle and lifecycle policy in `config/inference-policy.json`.
- **DSH** (DeepSeek Harness web client) `nvidia-dsh.service`, local port 3080. Regenerate its model list with `python3 dsh/configure.py`; it picks the change up on restart.
- **Follow the latest release, not only the stable one** (owner's rule, 2026-11-22; `channel: "latest"` in `config/daily-update.json`), and pick the build that best fits the two cards (CUDA 13, sm_86).
- **Engine updates are hands-on** (since Nov 9, 2026): the 03:00 timer `nvidia-daily-engine-update.timer` is **disabled**; do not re-enable it. Check upstream and run transacted hands-on updates with `scripts/engine_update.py` (`check`, `smoke`, `stage`, `swap`, `commit`, `rollback`) or `python3 "$PWD/scripts/daily_engine_update.py" --check-only` / `--smoke-current PROFILE` per [ENGINE-UPDATE-RUNBOOK.md](docs/ENGINE-UPDATE-RUNBOOK.md). Promotion policy: [DAILY-ENGINE-UPDATE-POLICY.md](docs/DAILY-ENGINE-UPDATE-POLICY.md).
- **Image and video samples go in the repo** (owner's rule, 2026-11-15): when an image or video model is added or a new size is qualified, add every generated image and clip to `assets/samples/comfy/` as a metadata-free copy (PNG text chunks removed, videos remuxed without re-encoding; skip a clip whose decoded content is identical to one already kept), with a row in `manifest.json`, the file name in `SAMPLE_MEDIA` in `scripts/sync_public.py` and a section in that folder's README. Use existing test outputs; `tests/test_public_sample_media.py` checks the set.
- **Strata Flash-Next preset** lives outside the repo at `~/.local/state/strata/launch/qwen-flash-next.json`; its managed Qwen engine and expert profile live in `runtimes/strata-qwen/` and are hash-verified against `config/flash-next-strata-runtime.json`. The router also refuses launch if its GPU order, layer split, stage trim or table read mode (`--ple-io`) drift from the registry.
- **Strata updates (owner, December 14, 2026).** Include `qwen4-35b-strata` in daily signed Strata updates. Follow the signed Linux x86_64 CUDA 13 `q4_lite` package and matching control. Reuse the SATA UD-IQ4_XS weights and DFlash2 pack. Check active DFlash2 drafting and validate all affected routes. Keep `deepseek-unsloth-strata` frozen on Strata 0.2.13 (`config/deepseek-unsloth-runtime.json`) unless the owner requests a change. Include Flash-Next in daily signed updates using the feed’s Linux x86_64 CUDA 13 sm_86 `strata-engine` package. Preserve MTP, the expert profile, the two-card split and NVMe weights.
- **Hy4-Flash** uses the private preset `~/.local/state/strata/launch/hy4-flash-sq-96.json` and a separate engine in `runtimes/strata-hy4/`. On each Strata update, fetch, verify and install the same release’s signed `strata-hy4` package when its feed manifest changes, and update `config/hy4-flash-strata-runtime.json`.
- **Hy4 Maya-L** uses `runtimes/project-maya/maya-hy4-flash-maya-l.json` and `runtimes/maya-hy4-v1174/maya-hy4`. On each manual Maya update, pin the binary from the same build as the installed `serve/server.py` in `config/maya-hy4-runtime.json`.
- **Two test types** (owner, December 4, 2026; [shared tests](benchmarks/shared/README.md#tests)). The **validation test** runs after every engine update, new model, new weights or route setting change, on each touched entry: the paired short DSH check with owned unload, nothing else; minutes per entry. **Quality tests** run only when the owner asks (also for new models and new weights): the **main quality ranking** is the shared **rank tier** (`benchmarks/shared/rank/`, 144 items, `scripts/rank_tier_run.sh`), and the **tool-calling ranking** is the **short tool-use test** (49 items in 15 minutes for smaller models, 55 items in 1 hour at most for larger ones, `fast/fast.sh` in `~/quality-eval-build/quality`; never rerun an entry with stored records unless requested — score with `python3 -m fast.report_fast`). The six gBench template and tool cases (`python3 scripts/gbench_template_check.py --model PROFILE`), the mix test, and the archived 390-item test are quality tests too and run only on request. See [docs/QUALITY-FAST-TEST-PLAN.md](docs/QUALITY-FAST-TEST-PLAN.md).
- **Same models and benchmarks as the AMD server** (owner, November 26, 2026): `benchmarks/shared/` is byte-identical in both private repos. When a model is added here, list it in `benchmarks/shared/models.json` (under `models` if AMD runs it too, otherwise under `extra`); `python3 benchmarks/shared/check_shared.py --server nvidia` must pass.
- **After adding or changing an entry's router code, restart both `nvidia-model-router.service` and `nvidia-model-hub.service`.** The hub holds the worker manager in memory; on Nov 22 a hub left on old code loaded the new entry but refused to unload it.
- **Public mirror** `~/Desktop/linux-llm-nvidia-public`: export with `scripts/sync_public.py` (allowlist `FILES`, `RETIRED_FILES`, privacy scan; text between `<!-- private-codex-context:start/end -->` markers is stripped). Add new public docs to `FILES`.
- **Website trigger (owner, December 14, 2026).** `.github/workflows/notify-website.yml` is exported to the public mirror and runs only there: every push to the mirror's `main` starts the biegle.ca benchmark sync, so published results reach the website within minutes. It needs the Actions secret `WEBSITE_DISPATCH_TOKEN` on the public repo (fine-grained token, `Biegle-W/biegle.ca` only, Actions read and write); without it the job only warns and the website syncs on its own schedule. Keep the file in `FILES` in `scripts/sync_public.py`; do not retire it.

## Working in the repo

- Tests: `python3 -m unittest discover -s tests -q` (pytest is not installed; over 700 tests).
- Ignored, never committed: `data/` (keys, logs, trial evidence, pre-images), `models/`, `runtimes/`, `logs/`.
- When you change something that matters, update [docs/CURRENT-STATE.md](docs/CURRENT-STATE.md) (replace stale facts, do not append a dated log), [docs/WEBSITE-SUMMARY.md](docs/WEBSITE-SUMMARY.md), and [README.md](README.md) when live routes/versions/results change, add a dated evidence doc `docs/evidence/TOPIC-YYYYMMDD.md` (raw numbers in `docs/evidence/validation-results/` or `benchmark-results/`), list it in [docs/README.md](docs/README.md), and add a one-paragraph entry at the top of [docs/HISTORY.md](docs/HISTORY.md). If it should be public, add it to `FILES` in `scripts/sync_public.py`.
- Adding or retiring a model: follow [docs/MODEL-LIFECYCLE-RUNBOOK.md](docs/MODEL-LIFECYCLE-RUNBOOK.md). Operational runbooks: [ENGINE-UPDATE-RUNBOOK.md](docs/ENGINE-UPDATE-RUNBOOK.md), [REBOOT-AND-GPU-UNLOCK-RUNBOOK.md](docs/REBOOT-AND-GPU-UNLOCK-RUNBOOK.md), [INCIDENT-RECOVERY-RUNBOOK.md](docs/INCIDENT-RECOVERY-RUNBOOK.md), [DISK-CLEANUP-RUNBOOK.md](docs/DISK-CLEANUP-RUNBOOK.md).

## Quick commands

```bash
gpu-unlock-health status --brief                     # must say VERIFIED
python3 -B -c "from scripts.router_client import call; print([m['id'] for m in call('/v1/models')['data']])"
python3 -B -c "from scripts.router_client import call; print(call('/health'))"
# Only unload your own idle worker after confirming no reservation, pending requests or other GPU owner.
python3 -B -c "from scripts.router_client import call; print(call('/router/unload', {}))"
nvidia-smi --query-gpu=index,memory.used --format=csv,noheader   # idle = 1 MiB each
systemctl --user is-enabled nvidia-daily-engine-update.timer   # expect: disabled (updates are hands-on)
python3 scripts/weights_tracker.py                   # per-drive storage + unused weights; deletes nothing, writes its report under data/weights-tracker/ (--no-write to only print)
python3 "$PWD/scripts/daily_engine_update.py" --check-only       # read upstream revisions only
```

The retired updater's `--manual` mode and its hold behaviour are described in [DAILY-ENGINE-UPDATE-POLICY.md](docs/DAILY-ENGINE-UPDATE-POLICY.md); do not use it for routine updates. Its rejected revisions and `last_deferral` live in `data/daily-update/state.json` and do not block a hands-on install.

## Docs layout

`docs/` holds the reference docs that are kept current; `docs/evidence/` holds dated, frozen evidence and raw results. Index: [docs/README.md](docs/README.md).
