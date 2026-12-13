# Reboot, Kernel Update & GPU Unlock Recovery Runbook

Procedure for safe server reboots, Ubuntu kernel/NVIDIA driver updates, and post-boot readiness verification.

## 1. Pre-Reboot Checklist

```bash
gpu-unlock-health status --brief  # require VERIFIED before GPU work
python3 -B -c "from scripts.router_client import call; print(call('/health'))"
# Only unload your own idle worker after confirming no reservation, pending requests or other GPU owner.
python3 -B -c "from scripts.router_client import call; print(call('/router/unload', {}))"
nvidia-smi --query-gpu=index,memory.used --format=csv,noheader   # expect 1 MiB each
ls -la data/GPU-LOCK 2>/dev/null || echo "No GPU-LOCK"
```

Confirm no engine build, benchmark, ComfyUI, or Tela job is active before rebooting.

## 2. Post-Boot Verification

Run these checks before any model load or GPU work:

```bash
uname -r                                                         # record kernel if changed
gpu-unlock-health status --brief                                 # MUST say: GPU unlock: VERIFIED
nvidia-smi --query-gpu=index,name,memory.used,temperature.gpu --format=csv,noheader
systemctl --user is-active nvidia-model-hub.service nvidia-model-router.service nvidia-dsh.service
systemctl --user is-enabled nvidia-daily-engine-update.timer     # expect: disabled
python3 scripts/storage_policy.py                                # verify NVMe + SATA mounts
python3 scripts/pair_p2p_health.py                               # verify permanent 3080 pair, no P2P
```

## 3. Handling `gpu-unlock-health` `pending` or `FAILED`

An unattended Ubuntu kernel update installs a new kernel/initramfs and leaves `gpu-unlock-health` in `pending` until reboot (or `FAILED` if DKMS/initramfs rebuild did not include the unlock firmware):

1. Inspect `/var/lib/gpu-unlock-health/latest.json` and `systemctl status gpu-unlock-health.service`.
2. **If `pending` (new kernel installed, not yet booted):** reboot into the new kernel, then re-run `gpu-unlock-health status --brief`.
3. **If `FAILED` after boot:** do **not** run inference or benchmarks. Check DKMS (`dkms status`) and the `gpu-unlock` firmware/initramfs hooks (see [GPU-UNLOCK-HEALTH.md](GPU-UNLOCK-HEALTH.md)), rebuild initramfs if needed, reboot, and require `VERIFIED`.
4. After a verified kernel bump, update the kernel row and conditions log in `docs/WEBSITE-SUMMARY.md`.

## 4. Remounting the SATA SSD (`sharedSATA2`)

`sharedSATA2` is exFAT and has no system-wide `/etc/fstab` boot mount (`STORAGE-POLICY.md`):

- `scripts/storage_policy.py` reads the expected UUID from `data/storage-mount.json` and attempts `udisksctl mount --no-user-interaction`.
- In a headless SSH session without a desktop polkit grant, log in to the desktop session (or mount via Files/Disks) so `sharedSATA2` mounts at the recorded mountpoint before starting dense Qwen, Inkling, Qwen4, `hy4-flash-maya`, ComfyUI, or Tela.
- Never copy dense/SATA weights onto NVMe as a workaround for an unmounted SATA drive.
