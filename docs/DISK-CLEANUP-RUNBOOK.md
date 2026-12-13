# Disk Retention & Cleanup Runbook

Standard retention policy and safe cleanup procedure for the NVMe system drive (`/` — 1 TB) and SATA SSD (`sharedSATA2` — 1 TB).

## Retention Rules

1. **Active model weights:** Never delete without explicit owner approval. Always verify claims first with `python3 scripts/weights_tracker.py --no-write`.
2. **Non-active retired model weights (owner standing rule, December 9, 2026):** Weights listed under `Unused or duplicate weights` by `scripts/weights_tracker.py` that belong to retired/dropped models and are claimed by no active router, ComfyUI, Tela, or updater entry may be **auto-deleted without asking again**. Record path and size freed in [STORAGE-POLICY.md](STORAGE-POLICY.md).
3. **Engine rollback retention (1 version back per active engine):**
   - Keep **only the latest** pre-image / rollback folder per active engine (`maya`, `strata`, `hyperqwen`, `qwen4-35b-strata` source rollback identified in its runtime manifest, `tela`).
   - Never delete any directory referenced by an active `config/*-runtime.json`, `~/.local/state/strata/launch/*.json`, or `runtimes/project-maya/*.json`.
   - Never store a live route's active binary inside `runtimes/*-manual/` or an older control folder (keep production binaries in dedicated directories such as `runtimes/strata-qwen/`).
4. **Other `data/` directories (trial logs, old pre-images, build trees):** Pruning non-weight operational data requires owner approval.

## Safe Cleanup Checklist

1. **Inspect current usage and active references first:**
   ```bash
   df -h /
   python3 scripts/weights_tracker.py --no-write
   du -sh data/* runtimes/* 2>/dev/null | sort -hr | head -n 30
   ```
2. **Check each candidate against active paths.** Search for the exact path and its aliases. Print matching filenames only. Launch presets can contain credentials. Also check symlinks, open files and current rollback references.
   ```bash
   grep -Fl -- "${candidate:?set the candidate path first}" config/*.json ~/.local/state/strata/launch/*.json runtimes/project-maya/*.json
   ```
3. **Verify router is idle (`1 MiB` on both GPUs) and no build/update process is running.**
4. **Get explicit owner approval before pruning any operational data, including old builds and rollback copies.** Preserve source changes and evidence. Remove only verified stale targets (older `data/*-update-*` pre-images beyond 1-version rollback, retired `llama.cpp` trees, obsolete `.before-*` venvs, old `maya-manual/`/`strata-manual/` staging snapshots not referenced by the latest rollback).
5. **Re-verify after cleanup:**
   ```bash
   df -h /
   python3 scripts/weights_tracker.py --no-write
   python3 scripts/visible_terminal.py run --title "Cleanup checks" -- /usr/bin/python3 -B -m unittest discover -s tests -q
   ```
6. **Record** freed space and removed paths in `docs/STORAGE-POLICY.md` (for weights) or the task's evidence doc (for data/runtimes).
