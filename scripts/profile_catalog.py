#!/usr/bin/env python3
"""Read and validate the single selected setting for each model/quant/engine."""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'config/maintained-profiles.json'
MOE_WORKER_HIGH_GIB = 88
MOE_WORKER_MAX_GIB = 90
# Owner-approved (Nov 23, 2026): no soft cap below the hard limit for these entries only.
# Maya-L memory-maps an 89.5 GB pack; a soft cap throttled it into the pressure guard.
SOFT_CAP_OFF_PROFILES = frozenset({'hy4-flash-maya'})


def worker_budget(profile):
    dense = profile['id'].startswith('qwen27b-')
    default = ({'high': None, 'max': None, 'swap': None} if dense else
               {'high': MOE_WORKER_HIGH_GIB, 'max': MOE_WORKER_MAX_GIB, 'swap': None})
    budget = profile.get('worker_memory_gib', default)
    if set(budget) != {'high', 'max', 'swap'} or budget['swap'] is not None:
        raise ValueError(f"Invalid guarded worker budget: {profile['id']}")
    if budget['high'] is None and budget['max'] is None:
        if not dense:
            raise ValueError(f"Unbounded MoE RAM is not approved: {profile['id']}")
        return dict(budget)
    if (any(type(budget[k]) not in (int, float) or not math.isfinite(budget[k])
                or budget[k] * 2**30 != int(budget[k] * 2**30) for k in ('high', 'max'))
            or not (0 < budget['high'] <= budget['max'] - (0 if profile['id'] in SOFT_CAP_OFF_PROFILES and budget['high'] == budget['max'] else 2)
                    and budget['max'] <= MOE_WORKER_MAX_GIB)):
        raise ValueError(f"Invalid bounded worker budget: {profile['id']}")
    return dict(budget)


def budget_limit_string(value):
    """Byte-exact cgroup value, including fractional GiB limits."""
    return 'max' if value is None else str(int(value * 2**30))


def comfy_worker_budget(config):
    """Use the shared image/video settings for launch and cgroup admission."""
    guard=config['guard_policy']
    return worker_budget({'id':'comfy','worker_memory_gib':{
        'high':guard['worker_ram_high_GiB'],'max':guard['worker_ram_max_GiB'],'swap':None}})

def budget_systemd_size(value):
    return str(value)+'G' if type(value) is int else budget_limit_string(value)


def require_host_capacity(profile, meminfo=None):
    minimum = profile.get('minimum_usable_ram_gib', 0)
    if type(minimum) is not int or not 0 <= minimum <= 1024:
        raise ValueError('Invalid required installed RAM capacity')
    if not minimum:
        return
    text = Path('/proc/meminfo').read_text() if meminfo is None else meminfo
    total = next(int(line.split()[1]) for line in text.splitlines() if line.startswith('MemTotal:'))
    if total < minimum * 1024**2:
        raise RuntimeError(f"{profile['id']}: selected96GB setting requires >= {minimum} GiB Linux usable RAM")


def host_ram_reserve_gib(profile):
    """Read the selected host reserve; 2 GiB is approved across all maintained profiles."""
    reserve = profile.get('host_ram_reserve_gib', 2)
    if type(reserve) is not int or reserve not in (2, 8):
        raise ValueError(f"Invalid host RAM reserve: {profile['id']}")
    return reserve


def validate_catalog(catalog):
    if catalog.get('schema') != 1:
        raise ValueError('Unsupported maintained-profile catalog schema.')
    groups, identifiers, launches = set(), set(), set()
    deepseek_checkpoint = None
    for profile in catalog['profiles']:
        identifier = profile['id']
        group = tuple(profile[k] for k in ('model', 'weight_quant', 'engine'))
        launch = tuple(profile['launch'])
        if identifier in identifiers or group in groups or launch in launches:
            raise ValueError(f'Duplicate maintained profile: {identifier}')
        if profile['status'] != 'selected' or profile['allocated_context'] <= 0:
            raise ValueError(f'Unselected or invalid profile: {identifier}')
        identifiers.add(identifier)
        groups.add(group)
        launches.add(launch)
        storage = profile['storage']
        location = Path(storage['checkpoint_directory'])
        expected = {'gpu-resident': 'sata', 'ram-resident': 'sata', 'ssd-streaming': 'nvme'}
        # A measured placement differs from the transport default for its class.
        if identifier == 'hy4-flash-maya':
            expected['ssd-streaming'] = 'sata'
        if (storage.get('access') not in expected
                or storage.get('required_transport') != expected[storage['access']]
                or location.is_absolute() or '..' in location.parts):
            raise ValueError(f'Invalid model storage policy: {identifier}')
        per_file = storage.get('file_transports')
        if per_file is not None and (not isinstance(per_file, dict) or not per_file or any(
                Path(name).name != name or value not in ('nvme', 'sata')
                for name, value in per_file.items())):
            raise ValueError(f'Invalid per-file storage policy: {identifier}')
        if identifier in ('deepseek-maya', 'deepseek-unsloth-strata'):
            if (storage['required_transport'] != 'nvme' or len(per_file or {}) != 5
                    or set(per_file.values()) != {'nvme'}):
                raise ValueError('DeepSeek requires five NVMe shards')
            checkpoint = (location, per_file)
            if deepseek_checkpoint is not None and checkpoint != deepseek_checkpoint:
                raise ValueError('DeepSeek engines must share one checkpoint')
            deepseek_checkpoint = checkpoint
        worker_budget(profile)
        host_ram_reserve_gib(profile)
        args = profile.get('cli_args', [])
        for flag in ('--max-model-len', '--ctx-size'):
            if flag in args and int(args[args.index(flag) + 1]) != profile['allocated_context']:
                raise ValueError(f'Context metadata disagrees with arguments: {identifier}')
        if '--cpu-offload-gb' in args and float(args[args.index('--cpu-offload-gb') + 1]) != 0:
            raise ValueError(f'Dense weight offload is not qualified: {identifier}')
        server = profile.get('server_args', {})
        if server and (server['context_length'] != profile['allocated_context']
                       or server.get('cpu_offload_gb', 0) != 0):
            raise ValueError(f'Invalid dense server setting: {identifier}')
    return catalog


def load_catalog():
    return validate_catalog(json.loads(CATALOG.read_text()))


def profile_enabled(profile):
    availability = profile.get('availability', {'enabled': True})
    if not isinstance(availability, dict) or type(availability.get('enabled')) is not bool:
        raise ValueError('Invalid profile availability policy')
    return availability['enabled']


def require_enabled(profile):
    if not profile_enabled(profile):
        raise ValueError('Model temporarily disabled: ' + profile['id'] + '. ' + profile['availability'].get('reason', 'Unavailable'))
    return profile


def get_profile(identifier):
    for profile in load_catalog()['profiles']:
        if profile['id'] == identifier:
            return profile
    raise ValueError(f'No maintained profile named {identifier}')


if __name__ == '__main__':
    for profile in load_catalog()['profiles']:
        command = './scripts/start_model.sh ' + ' '.join(profile['launch'])
        print(f"{profile['id']}: {profile['allocated_context']} allocated tokens; {command}")
