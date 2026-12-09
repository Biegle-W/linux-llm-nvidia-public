#!/usr/bin/env python3
"""Run a dense engine with the qualified host, temperature and swap guards."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from inference_swap_guard import (
    WorkerWatch, ROOT, dense_gpu_free_mib, TelemetryError,
    parse_gpu_telemetry, terminate_process_group,
)
from profile_catalog import get_profile, worker_budget, host_ram_reserve_gib, budget_limit_string
from lifecycle_telemetry import LifecycleLog, enabled as telemetry_enabled


def main():
    os.umask(0o077)
    engine = sys.argv[1]
    if engine not in ('hyperqwen', 'sglang'):
        raise SystemExit('Choose a maintained dense engine.')
    profile = get_profile('qwen27b-' + engine)
    from profile_catalog import require_host_capacity
    require_host_capacity(profile)
    from context_capacity import configured_transport_mode
    transport_mode = configured_transport_mode()
    gpu_floor_mib = dense_gpu_free_mib(profile['id'])
    host_floor_kib = host_ram_reserve_gib(profile) * 1024 ** 2
    group = next(line.split('::', 1)[1] for line in Path('/proc/self/cgroup').read_text().splitlines()
                 if line.startswith('0::'))
    base = Path('/sys/fs/cgroup') / group.lstrip('/')
    budget = worker_budget(profile)
    expected_max = 'max' if budget['max'] is None else budget_limit_string(budget['max'])
    expected_high = 'max' if budget['high'] is None else budget_limit_string(budget['high'])
    if (not group.endswith('/llm-test-qwen27b.service')
            or (base / 'memory.max').read_text().strip() != expected_max
            or (base / 'memory.high').read_text().strip() != expected_high
            or (base / 'memory.swap.max').read_text().strip() != 'max'):
        raise SystemExit('Start the dense worker through the bounded launcher.')
    key = (ROOT / 'data/local-api-key').read_text().strip()
    watch = WorkerWatch(base, profile['id'], key)
    lifecycle = LifecycleLog(profile['id']) if telemetry_enabled() else None
    if lifecycle:
        lifecycle.start()
    env = dict(os.environ, LOCAL_LLM_GUARDED_WORKER='1', PYTHONUNBUFFERED='1')
    child = subprocess.Popen(['/usr/bin/python3', str(ROOT / 'scripts/serve_qwen27b_engines.py'), engine],
                             start_new_session=True, env=env)
    stopping = False
    def stop(*_):
        nonlocal stopping
        stopping = True
        if lifecycle:
            lifecycle.set_phase("stopping")
        if child.poll() is None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    bad = telemetry_bad = 0
    capacity_checked = False
    transport_checked = False
    transport_wait_started = None
    reason = None
    try:
        while child.poll() is None and not stopping:
            reason = watch.step()
            swap_latched = bool(reason)
            if stopping:
                break
            if lifecycle:
                lifecycle.set_phase(watch.last_phase)
            available = None
            cards = None
            if not reason:
                try:
                    available = next(int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines()
                                     if line.startswith('MemAvailable:'))
                    raw = subprocess.check_output(['nvidia-smi', '--query-gpu=temperature.gpu,memory.free',
                                                   '--format=csv,noheader,nounits'], text=True, timeout=5)
                    cards = parse_gpu_telemetry(raw, expected_cards=2)
                    telemetry_bad = 0
                except (OSError, ValueError, subprocess.SubprocessError, TelemetryError) as error:
                    telemetry_bad += 1
                    if telemetry_bad >= 3:
                        reason = 'Dense GPU/host telemetry unavailable: ' + str(error)
                if not reason and cards is not None:
                    bad = bad + 1 if (available < host_floor_kib or any(card[0] >= 100 for card in cards)
                                      or (watch.ready and any(card[1] < gpu_floor_mib for card in cards))) else 0
            if watch.ready and not transport_checked and not reason:
                from context_capacity import check_p2p_progress, read_engine_log
                try:
                    transport_checked, transport_wait_started, fault = check_p2p_progress(
                        read_engine_log(ROOT / 'data/qwen27b-server.log'), watch.last_phase,
                        time.monotonic(), transport_wait_started, allow_lazy=engine=='sglang', mode=transport_mode)
                    if fault:
                        reason = 'Dense GPU transport guard: ' + fault
                except OSError as error:
                    reason = 'Dense GPU transport telemetry: ' + str(error)
            if engine == 'sglang' and watch.ready and not capacity_checked and not reason:
                from context_capacity import require_sglang_context
                try:
                    require_sglang_context(profile['allocated_context'], read_engine_log(ROOT / 'data/qwen27b-server.log'))
                    capacity_checked = True
                except (OSError, ValueError) as error:
                    reason = 'Dense context-capacity guard: ' + str(error)
            if reason or bad >= 3:
                reason = reason or ('Dense host/temperature/GPU-headroom guard reached: '
                                    f'MemAvailable_kib={available}, host_floor_kib={host_floor_kib}, '
                                    f'GPU_temp_C_and_free_MiB={cards}, free_floor_MiB={gpu_floor_mib}')
                if not swap_latched:
                    watch.record_latch(reason, {'host_available_KiB': available, 'gpu_temp_free_MiB': cards})
                print(reason, flush=True)
                stop()
                raise SystemExit(1)
            time.sleep(2)
        raise SystemExit(0 if stopping else child.returncode)
    finally:
        stop()
        terminate_process_group(child, term_timeout=20, kill_timeout=10)
        if lifecycle:
            lifecycle.stop(child.returncode, reason)


if __name__ == '__main__':
    main()
