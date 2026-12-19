# Model Lifecycle Runbook (Add or Retire an Entry)

End-to-end checklist for adding a new model route or retiring an existing one on the NVIDIA LLM server.

## Adding a Text Model Entry

1. **Preflight & storage placement:**
   - Run `gpu-unlock-health status --brief` (`VERIFIED`) and check free space via `python3 scripts/weights_tracker.py --no-write`.
   - Before downloading, classify actual inference access under the [storage policy](STORAGE-POLICY.md). Inkling and Qwen4 are GPU/RAM-resident and load from SATA. SSD-streamed checkpoints default to NVMe. Keep streamed DeepSeek shards together on one NVMe device.
   - Resolve each destination, including temporary files and download caches. For a new path, inspect its nearest existing parent. Verify the expected mount and physical device using `findmnt -T PATH` and `lsblk -s -o NAME,TYPE,TRAN,ROTA,UUID DEVICE`. Stop on a missing mount, unexpected device or insufficient free space. Reuse verified local weights before downloading.
   - Verify publisher SHA-256 digests and record a repo-tracked `config/<profile>-runtime.json` manifest (binary/engine hashes + weight receipts).
2. **Registry & launcher wiring:**
   - Add the profile to `config/maintained-profiles.json` (`worker_memory_gib`, `host_ram_reserve_gib: 2`, `storage`, `allocated_context`, `selected_settings`).
   - Wire launch preflight & hash verification in `scripts/serve_router_moe.py` (or `scripts/supervise_dense.py`). A llama.cpp entry sets `native_request_protocol: "llama.cpp"`, gets a small command builder like `scripts/glimmer_llamacpp_runtime.py` on top of `scripts/llamacpp_worker.py`, and is listed in `LLAMACPP_PROFILES` in `scripts/inference_swap_guard.py`.
   - Update `SSD_STREAMING_PROFILES` / `PRESSURE_15_PROFILES` in `scripts/inference_swap_guard.py` if SSD-streamed.
   - Add CLI shorthand in `scripts/start_model.sh`, `scripts/cli_short_models.py`, and `config/daily-update.json` (either inside a `components` entry or `pinned_profiles` with a reason).
   - Register the model's tokenizer revision in `config/gbench-template-check.json` and speed class in `config/rank-speeds.json`.
   - Add the model to `benchmarks/shared/models.json` (`models` if shared with AMD, otherwise `extra`) and confirm `python3 benchmarks/shared/check_shared.py --server nvidia` passes.
   - If the entry is non-router (ComfyUI/Tela), add a claim block in `scripts/weights_tracker.py` so its weights are not flagged as unused.
3. **DSH & service restart:**
   - Regenerate DSH catalog: `python3 dsh/configure.py` and restart `nvidia-dsh.service`.
   - Restart **both** `nvidia-model-hub.service` and `nvidia-model-router.service` (`systemctl --user restart nvidia-model-hub.service nvidia-model-router.service`). The hub caches worker code in memory.
4. **Validation test (owner rule, Dec 4):**
   - Run the paired short DSH validation check with owned unload (`python3 scripts/daily_engine_update.py --smoke-current PROFILE`). Confirm GPUs return to `1 MiB` and router is idle.
   - Run quality tests (rank tier, short tool-use, gBench) **only** when the owner asks.
5. **Docs, tests & export:**
   - Add unit tests for the runtime manifest & launch checks; run `python3 -m unittest discover -s tests -q`.
   - Update `docs/CURRENT-STATE.md`, `docs/WEBSITE-SUMMARY.md`, `README.md`, `docs/STORAGE-POLICY.md`, `docs/INFERENCE-SWAP-POLICY.md`, `docs/README.md`, `docs/HISTORY.md`, and add a dated `docs/evidence/<TOPIC>-YYYYMMDD.md`.
   - Add new public files to `FILES` in `scripts/sync_public.py`. Hold the push and ask the owner before pushing (adding a model is a major change).

## Retiring a Model Entry

1. **Remove from active serving & configs:**
   - Remove from `config/maintained-profiles.json`, `config/daily-update.json`, `scripts/serve_router_moe.py`, `scripts/update_builders.py` / `scripts/update_native_builders.py`, `scripts/inference_swap_guard.py`, `scripts/cli_short_models.py`, `scripts/start_model.sh`, and `benchmarks/shared/models.json` (coordinate with AMD if shared).
   - Map saved DSH selections in `dsh/configure.py` (`MODEL_REPLACEMENTS`), re-run `python3 dsh/configure.py`, and restart `nvidia-dsh.service`.
   - Move retired repo files from `FILES` to `RETIRED_FILES` in `scripts/sync_public.py` and add a retirement regression test (see `tests/test_kolibri_retired.py`).
2. **Restart & verify:**
   - Restart **both** `nvidia-model-hub.service` and `nvidia-model-router.service`.
   - Verify `/v1/models` drops the retired name and requesting it returns HTTP 404 `model_not_found`.
   - Run `python3 -m unittest discover -s tests -q` and `python3 benchmarks/shared/check_shared.py --server nvidia`.
3. **Weights cleanup (owner standing rule, Dec 9):**
   - Non-active retired model weights (confirmed unused by `python3 scripts/weights_tracker.py --no-write`) may be **auto-deleted without asking again**. Record every deleted path and size freed in `docs/STORAGE-POLICY.md`.
4. **Docs & export:**
   - Move the route to `## Retired or removed routes` in `docs/WEBSITE-SUMMARY.md`; update `docs/CURRENT-STATE.md`, `README.md`, `docs/HISTORY.md`, `docs/README.md`, and add a dated evidence doc. Hold push for owner sign-off.
