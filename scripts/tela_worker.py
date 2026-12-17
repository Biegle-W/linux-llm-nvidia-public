"""Guarded `tela serve` worker for the Tela MiniMax H3 entry (runs inside llm-tela-h3.service).

Same resource checks as scripts/comfy_worker.py: owned-cgroup swap churn and PSI
(SwapGuard), host MemAvailable >= 2 GiB, >= 256 MiB free VRAM on each card and
temperature below the limit, three bad 2 s samples stop the worker, plus the
600 s idle stop. The one difference, approved by the owner on 2026-12-07 for this
entry only, is that Tela streams part of its DiT and its text encoder from host RAM.
"""
from pathlib import Path
import json
import math
import os
import signal
import subprocess
import sys
import time
import urllib.request
from inference_swap_guard import (
    read_cgroup, swap_guard_from_policy,
    parse_gpu_telemetry, terminate_process_group,
)
from profile_catalog import comfy_worker_budget, budget_limit_string, require_host_capacity

ROOT = Path(__file__).resolve().parents[1]
WORK = Path(sys.argv[1]).resolve()
comfy = json.loads((ROOT / 'config/comfy-runtime.json').read_text())
policy = comfy['guard_policy']
tela = json.loads((ROOT / 'config/tela-runtime.json').read_text())
mode = sys.argv[2]
profile = tela['modes'][mode]
cache = ROOT / tela['cache_directory'] / mode
cache.mkdir(parents=True, exist_ok=True)
budget = comfy_worker_budget(comfy)
require_host_capacity(dict(id='tela', minimum_usable_ram_gib=comfy['minimum_usable_ram_gib']))
group = Path('/sys/fs/cgroup') / next(x.split(':', 2)[2].lstrip('/') for x in Path('/proc/self/cgroup').read_text().splitlines() if x.startswith('0:'))
if not ((group / 'memory.high').read_text().strip() == budget_limit_string(budget['high'])):
    raise RuntimeError('MemoryHigh drift')
if not ((group / 'memory.max').read_text().strip() == budget_limit_string(budget['max'])):
    raise RuntimeError('MemoryMax drift')
if not ((group / 'memory.swap.max').read_text().strip() == 'max'):
    raise RuntimeError('MemorySwapMax drift')
host, port = tela['listen'].rsplit(':', 1)
if not (host == '127.0.0.1'):
    raise RuntimeError('Tela serve stays on loopback')
runtime = ROOT / tela['runtime']
env = {'CUDA_VISIBLE_DEVICES': tela['device']['cuda_visible_devices'], 'CUDA_DEVICE_ORDER': 'PCI_BUS_ID',
       'PATH': str(ROOT / tela['ffmpeg']['directory']) + ':' + str(runtime / 'bin') + ':/usr/bin:/bin',
       'HOME': os.environ.get('HOME', str(Path.home())), 'TELA_MODELS': str(ROOT / tela['checkpoint_directory']),
       'COMFYUI_MODELS': 'off', 'TELA_CACHE': str(cache),
       'TELA_OUTPUT_DIR': str(WORK / 'outputs'), 'NO_COLOR': '1', 'HF_HUB_OFFLINE': '1', 'DO_NOT_TRACK': '1'}
(WORK / 'outputs').mkdir(exist_ok=True)
command = [str(runtime / 'bin/tela'), 'serve', '--listen', tela['listen'], '--checkpoint', profile['request']['model'],
           *profile['serve_args'], '--vram-budget', tela['vram_budget'], '--preview', 'off']
child = subprocess.Popen(command, env=env, start_new_session=True, cwd=WORK)
stopping = False


def stop(*_):
    global stopping
    stopping = True
    if child.poll() is None:
        try:
            os.killpg(child.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass


signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)
guard = swap_guard_from_policy(policy)
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
bad = loading_bad = telemetry_bad = 0
missing_since = None
ready = False
renders = None
last_activity = started = time.monotonic()
try:
    while child.poll() is None and not stopping:
        loop_start = time.monotonic()
        reason = None
        phase = 'loading'
        try:
            with opener.open(f'http://{tela["listen"]}/health', timeout=2) as response:
                health = json.load(response)
            if not (health.get('ok') is True and type(health.get('jobs_in_progress')) is int):
                raise RuntimeError('Malformed Tela health response')
            busy = health['jobs_in_progress'] > 0 or health.get('jobs_queued', 0) > 0
            if health.get('renders') != renders:
                renders = health.get('renders')
                busy = True
            phase = 'inference' if busy else 'idle'
            ready = True
            missing_since = None
        except (OSError, ValueError, RuntimeError):
            # The HTTP handler is single-threaded during a synchronous image render.
            now = time.monotonic()
            if missing_since is None:
                missing_since = now
            phase = 'inference' if ready else 'loading'
            if ready and now - missing_since >= 300:
                reason = 'Tela request-state telemetry unavailable for 300 s'
        if phase != 'idle':
            last_activity = time.monotonic()
        try:
            counters = read_cgroup(group)
            if not (math.isfinite(counters['pressure_pct']) and counters['pressure_pct'] >= 0):
                raise RuntimeError('Invalid pressure sample')
            reason = reason or guard.sample(time.monotonic(), phase, counters['swap_in_pages'], counters['swap_out_pages'], counters['pressure_pct'])
            available = next(int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
            cards = parse_gpu_telemetry(subprocess.check_output(
                ['nvidia-smi', '--query-gpu=temperature.gpu,memory.free', '--format=csv,noheader,nounits'], text=True, timeout=10), expected_cards=2)
            bad = bad + 1 if available < policy['host_available_min_GiB'] * 1024 ** 2 or any(
                t >= policy['temperature_max_C'] or f < policy['gpu_free_min_MiB'] for t, f in cards) else 0
            loading_bad = loading_bad + 1 if phase == 'loading' and counters['pressure_pct'] > policy['loading_full_PSI_percent'] else 0
            if bad >= policy['bad_samples'] or loading_bad >= policy['bad_samples']:
                reason = reason or 'Host/VRAM/temperature/loading-pressure guard reached'
            row = dict(time=time.time(), phase=phase, host_available_KiB=available, gpu_temp_free_MiB=cards,
                       cgroup_bytes=int((group / 'memory.current').read_text()), bad_samples=bad,
                       loading_bad_samples=loading_bad, violation=reason, rates=guard.last_rates, **counters)
            with (WORK / 'resources.jsonl').open('a') as stream:
                stream.write(json.dumps(row) + '\n')
            telemetry_bad = 0
        except Exception as error:
            telemetry_bad += 1
            if telemetry_bad >= policy['bad_samples']:
                reason = reason or 'Resource telemetry unavailable: ' + str(error)
        if reason:
            (WORK / 'guard-stop.json').write_text(json.dumps(dict(reason=reason, time=time.time())) + '\n')
            raise RuntimeError(reason)
        if not ready and time.monotonic() - started > 180:
            raise TimeoutError('Tela startup exceeded 180 seconds')
        if ready and phase == 'idle' and time.monotonic() - last_activity > policy['idle_unload_s']:
            print('Owned Tela idle %ds unload' % policy['idle_unload_s'], flush=True)
            (WORK / 'idle-stop').touch()
            stop()
        sleep_for = policy['sample_interval_s'] - (time.monotonic() - loop_start)
        if sleep_for > 0:
            time.sleep(sleep_for)
    if not stopping:
        raise RuntimeError('Tela exited unexpectedly: ' + str(child.returncode))
finally:
    stop()
    terminate_process_group(child, term_timeout=30, kill_timeout=10)
