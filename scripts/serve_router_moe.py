#!/usr/bin/env python3
"""Run the canonical selected MoE setting in the router's bounded owned service."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import subprocess
import signal
import time
from profile_catalog import get_profile, worker_budget, host_ram_reserve_gib, require_enabled, budget_limit_string
from storage_policy import verify_storage
from maya_cachebound_runtime import verify as verify_cachebound_runtime
from inference_policy import apply_native_idle
from inference_swap_guard import (
    WorkerWatch, GPU_FREE_MIB, TelemetryError,
    parse_gpu_telemetry, terminate_process_group,
)
from lifecycle_telemetry import LifecycleLog, enabled as telemetry_enabled

ROOT = Path(__file__).resolve().parents[1]


def pair_gpu_free_values(raw):
    values = [float(x) for x in raw.splitlines()]
    if len(values) != 2 or any(not math.isfinite(x) or x < 0 for x in values):
        raise RuntimeError('Expected valid GPU telemetry for the permanent 3080 pair')
    return values


def require_flash_next_split(config, profile):
    """Refuse a Flash-Next launch whose card order, layer split, stage trim or table read mode drifted from the registry."""
    selected = profile.get('selected_settings', {})
    args = config.get('args', [])
    # Strata applies user_args over args and splits joined forms ('--ple-io=ram'), so neither may carry these flags.
    pinned = ('--layer-split', '--trim-stage-weights', '--ple-io')
    if any(str(a).startswith(pinned) for a in config.get('user_args') or []) or any(
            str(a).startswith(pinned) and a not in pinned for a in args):
        raise ValueError('Flash-Next launch settings are overridden outside the selected registry; refusing launch.')
    if (config.get('gpu') != selected.get('gpu') or str(config.get('layer_split')) != str(selected.get('layer_split'))
            or config.get('gpu_order') != selected.get('gpu_order') or '--layer-split' in args
            or ('--trim-stage-weights' in args) != bool(selected.get('trim_stage_weights'))):
        raise ValueError('Flash-Next layer split differs from the selected registry; refusing launch.')
    ple_io = [args[i + 1] if i + 1 < len(args) else None for i, a in enumerate(args) if a == '--ple-io']
    if ple_io != ([selected['ple_io']] if selected.get('ple_io') else []):
        raise ValueError('Flash-Next table read mode differs from the selected registry; refusing launch.')


def _sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def verify_flash_next_runtime(config, root=ROOT):
    """Verify flash-next-strata preset engine binary and expert profile against config/flash-next-strata-runtime.json."""
    manifest_path = root / 'config/flash-next-strata-runtime.json'
    if not manifest_path.is_file():
        raise ValueError('Missing Flash-Next runtime manifest')
    manifest = json.loads(manifest_path.read_text())
    expected_exe = (root / manifest['engine_directory'] / 'strata').resolve()
    exe = Path(config.get('exe') or '').resolve() if config.get('exe') else None
    if exe != expected_exe or not expected_exe.is_file():
        raise ValueError(f'Flash-Next engine binary path drifted: {config.get("exe")} != {expected_exe}')
    if _sha256_file(expected_exe) != manifest['engine_binary_sha256']:
        raise ValueError('Flash-Next engine binary SHA-256 mismatch; refusing launch.')
    if 'manifest_sha256' in manifest:
        directory = expected_exe.parent
        if _sha256_file(directory / 'engine-component.json') != manifest['manifest_sha256']:
            raise ValueError('Flash-Next component manifest drifted')
        if [Path(d).resolve() for d in config.get('lib_dirs', [])] != [directory, directory / 'lib']:
            raise ValueError('Flash-Next library paths drifted')
    ep_values = []
    for field in ('args', 'user_args'):
        args = config.get(field, [])
        if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
            raise ValueError('Invalid Flash-Next arguments')
        for i, arg in enumerate(args):
            if arg == '--expert-profile':
                ep_values.append(args[i + 1] if i + 1 < len(args) else None)
            elif arg.startswith('--expert-profile='):
                ep_values.append(arg.split('=', 1)[1])
    expected_ep = (root / manifest['expert_profile']).resolve()
    if len(ep_values) != 1 or not ep_values[0] or Path(ep_values[0]).resolve() != expected_ep or not expected_ep.is_file():
        raise ValueError(f'Flash-Next expert profile drifted: {ep_values} != {expected_ep}')
    if _sha256_file(expected_ep) != manifest['expert_profile_sha256']:
        raise ValueError('Flash-Next expert profile SHA-256 mismatch; refusing launch.')


def write_runtime(target, config):
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', dir=target.parent, delete=False) as stream:
        try:
            json.dump(config, stream, indent=2)
            stream.write('\n')
            stream.close()
            os.replace(stream.name, target)
        finally:
            Path(stream.name).unlink(missing_ok=True)


def main():
    os.umask(0o077)
    from pair_p2p_health import require_verified_pair
    require_verified_pair()
    identifier = {'inkling': 'inkling-strata', 'hy4': 'hy4-flash-strata', 'qwen4': 'qwen4-35b-strata',
                  'glimmer': 'glimmer-1.5-llamacpp', 'nano': 'mistral-5-nano-maya'}.get(sys.argv[1], sys.argv[1])
    profile = require_enabled(get_profile(identifier))
    if identifier == 'glimmer-1.5-llamacpp':
        from glimmer_llamacpp_runtime import main as serve_glimmer
        return serve_glimmer(profile)
    from profile_catalog import require_host_capacity
    require_host_capacity(profile)
    group = next(line.split('::', 1)[1] for line in Path('/proc/self/cgroup').read_text().splitlines()
                 if line.startswith('0::'))
    limit = (Path('/sys/fs/cgroup') / group.lstrip('/') / 'memory.max').read_text().strip()
    budget = worker_budget(profile)
    host_floor_kib = host_ram_reserve_gib(profile) * 1024 ** 2
    cgroup_base = Path('/sys/fs/cgroup') / group.lstrip('/')
    if (not group.endswith('/llm-router-worker.service') or limit == 'max'
            or int(limit) != budget['max'] * 1024 ** 3
            or (cgroup_base / 'memory.high').read_text().strip() != budget_limit_string(budget['high'])
            or (cgroup_base / 'memory.swap.max').read_text().strip() != 'max'):
        sys.exit('Start MoE workers through the model router with the selected bounded budget.')
    verify_storage(profile)
    from deepseek_1214 import ROUTES, prepare
    if profile['id'] in ROUTES:
        config = prepare(profile)
    elif profile['id'] == 'flash-next-strata':
        source = Path.home() / '.local/state/strata/launch/qwen-flash-next.json'
        try:
            config = json.loads(source.read_text())
            require_flash_next_split(config, profile)
            verify_flash_next_runtime(config, ROOT)
        except (ValueError, OSError, KeyError) as error:
            sys.exit(str(error))
    elif profile['id'] == 'inkling-strata':
        from inkling_strata_runtime import prepare_config
        try:
            config = prepare_config(profile)
        except (ValueError, OSError, KeyError, TypeError) as error:
            sys.exit('Inkling preflight failed: ' + str(error))
    elif profile['id'] == 'qwen4-35b-strata':
        from qwen4_strata_runtime import prepare_config
        try:
            config = prepare_config(profile)
        except (ValueError, OSError, KeyError, TypeError) as error:
            sys.exit('Qwen4 preflight failed: ' + str(error))
    elif profile['id'] == 'hy4-flash-strata':
        from hy4_flash_strata_runtime import prepare_config
        try:
            config = prepare_config(profile)
        except (ValueError, OSError, KeyError, TypeError) as error:
            sys.exit('Hy4 preflight failed: ' + str(error))
    elif profile['id'] == 'mistral-5-nano-maya':
        from mistral5_nano_runtime import prepare_config
        try:
            config = prepare_config(profile)
        except (ValueError, OSError, KeyError, TypeError) as error:
            sys.exit('Mistral 5 Nano preflight failed: ' + str(error))
    elif profile['engine'] == 'Maya':
        config = json.loads((ROOT / profile['runtime_selector']['path']).read_text())
    else:
        sys.exit('No qualified MoE profile selected.')
    verify_cachebound_runtime(config, profile)
    for name, value in profile.get('selected_settings', {}).get('environment', {}).items():
        if str(config.get('env', {}).get(name)) != str(value):
            sys.exit('Canonical RAM/cache setting differs from the selected registry.')
    # No GPU peer access (the cards sit on CPU x8/x8 bifurcation). ggml enables peer access
    # whenever GGML_CUDA_P2P is present, whatever its value, so it must be absent, not '0'.
    config.setdefault('env', {}).update(NCCL_P2P_DISABLE='1')
    for name in ('NCCL_P2P_LEVEL', 'GGML_CUDA_P2P'):
        config.get('env', {}).pop(name, None)
        os.environ.pop(name, None)
    os.environ.update(NCCL_P2P_DISABLE='1')
    args = config['args']
    if int(args[args.index('--max-context') + 1]) != profile['allocated_context']:
        sys.exit('Canonical context differs from the selected registry; refusing launch.')
    key = ROOT / 'data/local-api-key'
    if key.stat().st_mode & 0o077:
        sys.exit('API-key permissions must be owner-only.')
    config.update(host='127.0.0.1', port=10000, api_key=key.read_text().strip(),
                  reasoning_effort='none',
                  log=str(ROOT / 'data/router' / (profile['id'] + '-engine.log')))
    config.update(parallel=1, open_browser=False)
    config = apply_native_idle(config, profile)
    config.pop('args_written', None)
    target = ROOT / 'data/router' / (profile['id'] + '-runtime.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    write_runtime(target, dict(config, api_key='[redacted-before-start]'))
    os.environ.update(CUDA_DEVICE_ORDER='PCI_BUS_ID', PYTHONUNBUFFERED='1')
    popen_options = {}
    maya_server_engine = ROUTES.get(profile['id']) or ('maya' if profile['id'] == 'mistral-5-nano-maya' else None)
    if maya_server_engine:
        python = ROOT / 'runtimes/project-maya/.venv/bin/python'
        command = [str(python), '-B', str(Path(config['cwd']) / 'serve/server.py'),
                   '--engine', maya_server_engine, '--host', '127.0.0.1', '--port', '10000',
                   '--config', str(target)]
        os.environ.update(CUDA_VISIBLE_DEVICES='0,1', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    elif profile['id'] == 'qwen4-35b-strata':
        from qwen4_strata_runtime import launch_command
        command, popen_options['cwd'], isolated = launch_command(profile, target)
        os.environ.update(isolated)
    elif profile['engine'] == 'Strata':
        binary = ROOT / 'runtimes/bin/strata'
        command = [str(binary), 'serve', '--profile', str(target), '--offline']
    else:
        maya_base = ROOT / 'runtimes/project-maya'
        python = maya_base / '.venv/bin/python'
        command = [str(python), str(maya_base / 'serve/server.py'), '--engine', 'strata', '--port', '10000', '--config', str(target)]
    lifecycle = LifecycleLog(profile['id']) if telemetry_enabled() else None
    if lifecycle:
        lifecycle.start()
    write_runtime(target, config)
    try:
        child = subprocess.Popen(command, start_new_session=True, **popen_options)
    except BaseException:
        write_runtime(target, dict(config, api_key='[redacted-after-exit]'))
        raise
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
    bad = gpu_bad = loading_bad = telemetry_bad = 0
    reason = None
    release_file_cache = None
    if profile['id'] == 'mistral-5-nano-maya':
        from mistral5_nano_runtime import release_file_cache
    try:
        watch = WorkerWatch(cgroup_base, profile['id'], config['api_key'])
        while child.poll() is None and not stopping:
            reason = watch.step()
            if stopping:
                break
            if lifecycle:
                lifecycle.set_phase(watch.last_phase)
            if reason:
                print(reason, flush=True)
                stop()
                raise SystemExit(1)
            try:
                if release_file_cache:
                    release_file_cache(cgroup_base)
                available = next(int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
                raw = subprocess.check_output(
                    ['nvidia-smi', '--query-gpu=temperature.gpu,memory.free', '--format=csv,noheader,nounits'],
                    text=True, timeout=5,
                )
                cards = parse_gpu_telemetry(raw, expected_cards=2)
                from inference_swap_guard import read_cgroup
                pressure = read_cgroup(cgroup_base)['pressure_pct'] if profile['id'] in ROUTES else None
                telemetry_bad = 0
            except (OSError, ValueError, subprocess.SubprocessError, TelemetryError) as error:
                telemetry_bad += 1
                if telemetry_bad >= 3:
                    reason = 'GPU/host telemetry unavailable: ' + str(error)
                    watch.record_latch(reason)
                    print(reason, flush=True)
                    stop()
                    raise SystemExit(1)
                time.sleep(2)
                continue
            if profile['id'] in ROUTES or profile['id'] in ('hy4-flash-strata', 'inkling-strata', 'qwen4-35b-strata', 'mistral-5-nano-maya'):
                gpu_bad = gpu_bad + 1 if any(free < GPU_FREE_MIB for _, free in cards) else 0
                loading_bad = loading_bad + 1 if profile['id'] in ROUTES and watch.last_phase == 'loading' and pressure > 15 else 0
                if gpu_bad >= 3 or loading_bad >= 3:
                    reason = 'GPU free-memory floor guard' if gpu_bad >= 3 else 'Loading pressure guard'
                    watch.record_latch(reason, {'gpu_temp_free_MiB': cards, 'pressure_pct': pressure})
                    print(reason, flush=True)
                    stop()
                    raise SystemExit(1)
            bad = bad + 1 if available < host_floor_kib or any(temp >= 100 for temp, _ in cards) else 0
            if bad >= 3:
                reason = 'Worker stopped by host-memory/temperature guard.'
                watch.record_latch(reason, {'host_available_KiB': available, 'gpu_temp_free_MiB': cards})
                print(reason, flush=True)
                stop()
                raise SystemExit(1)
            time.sleep(2)
        raise SystemExit(0 if stopping else child.returncode)
    finally:
        stop()
        terminate_process_group(child, term_timeout=20, kill_timeout=10)
        try:
            if target.is_file():
                scrubbed = json.loads(target.read_text())
                if 'api_key' in scrubbed:
                    scrubbed['api_key'] = '[redacted-after-exit]'
                    write_runtime(target, scrubbed)
        except (OSError, ValueError):
            pass
        if lifecycle:
            lifecycle.stop(child.returncode, reason)


if __name__ == '__main__':
    main()
