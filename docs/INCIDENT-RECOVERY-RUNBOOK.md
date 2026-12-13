# Incident & Disaster Recovery Runbook

Quick-reference recovery procedures for production failures on the NVIDIA LLM server.

## 1. Stale Active-Model State or Unresponsive Router

If the router reports an active model that is no longer running (e.g. after a service restart or external kill):

```bash
gpu-unlock-health status --brief  # require VERIFIED before GPU work
python3 -B -c "from scripts.router_client import call; print(call('/health'))"
# Only unload your own idle worker after confirming no reservation, pending requests or other GPU owner.
python3 -B -c "from scripts.router_client import call; print(call('/router/unload', {}))"
```

HTTP 409 means the router may still be handling a request. Check the queue and reservation, wait for active work to finish and retry only for an owned worker. If the hub is still stale after idle verification, check both workers before restarting the services.

```bash
systemctl --user status llm-router-worker.service llm-test-qwen27b.service
systemctl --user restart nvidia-model-hub.service nvidia-model-router.service
```

After confirming both worker units are inactive, restart **both** `nvidia-model-hub.service` and `nvidia-model-router.service` together so the hub reloads `network/worker_manager.py`.

## 2. Stuck Worker or Occupied Port 10000

1. Check which owned systemd unit is running:
   ```bash
   systemctl --user list-units 'llm-*' 'nvidia-*'
   nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
   ```
2. Stop only the owned unit (`llm-router-worker.service`, `llm-test-qwen27b.service`, `llm-comfy-images.service`, or `llm-tela-h3.service`) — never run `pkill python`.
3. Inspect its logs: `journalctl --user -u llm-router-worker.service -n 100 --no-pager` and `data/router/<profile>-engine.log`.
4. Confirm `nvidia-smi` shows `1 MiB` on both cards and port `10000` is free (`ss -tlnp | grep 10000`).

## 3. Guard-Stop Latches (`safety_guard_latched`)

When a RAM, swap, PSI, temperature, VRAM-floor, or telemetry guard stops a worker, it writes `data/router/guard-stops/<profile>.json` and blocks automatic reloads:

1. Inspect `data/router/guard-stops/<profile>.json` and `data/router/<profile>-swap-guard.jsonl`.
2. Confirm the underlying issue (thermal, RAM pressure, hung telemetry) is resolved.
3. Clear the latch explicitly via `POST /router/select {"model": "<profile>"}` (preferred) or remove the latch file only after review.

## 4. Stale `data/GPU-LOCK`

1. Inspect `cat data/GPU-LOCK` to identify `owner`, `pid`, and `unit`.
2. Verify whether that PID or unit is still alive (`ps -p <pid>` and `systemctl --user is-active <unit>`).
3. **Never** delete `data/GPU-LOCK` while its owner is alive. Only remove it after verifying the owner process and its systemd unit have completely exited and both GPUs are at `1 MiB`.

## 5. Rolling Back a Broken Engine Update

- For transacted updates run through `scripts/engine_update.py`:
  ```bash
  python3 scripts/engine_update.py rollback --tx-dir data/<engine>-update-<date>/tx
  ```
- For interrupted provisional swaps left in `data/daily-update/state.json` (`pending`):
  ```bash
  python3 "$PWD/scripts/daily_engine_update.py" --recover-only
  ```
- For legacy dated update folders with `rollback.sh`: verify router idle (`1 MiB` on both GPUs), then execute `bash data/<engine>-update-<date>/rollback.sh`.

## 6. Non-Git Host State Inventory (Disaster Rebuild)

The following files live outside git and must be restored/recreated if rebuilding the host:
- `data/local-api-key` (mode `0600`), `data/storage-mount.json` (SATA UUID & mountpoint)
- `~/.local/state/strata/launch/*.json` (private Strata launch presets)
- `runtimes/` (pinned Python venvs, `project-maya`, `strata-terminal`, `strata-qwen`, `strata-inkling`, `strata-hy4`, `strata-unsloth-029`, `strata-qwen4-df2-f60fcb3`, `ComfyUI*`, `tela`, `deepseek-harness`)
- `models/` (NVMe weights + SATA symlinks)
- `~/.config/systemd/user/nvidia-*.service` (re-installed via `network/install.py` and `scripts/weights_tracker.py --install-timer`)
- `~/quality-eval-build/` (external quality benchmark harness)
