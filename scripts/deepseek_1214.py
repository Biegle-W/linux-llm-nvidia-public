"""Build the two local DeepSeek Flash 1214 configurations from verified NVMe packs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'config/deepseek-1214-runtime.json'
ROUTES = {'deepseek-v4.1-flash-maya': 'maya', 'deepseek-v4.1-flash-strata': 'strata'}
BASE = 'models/atomicchat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF'


def expert_settings(profile, root, pins):
    settings = profile['selected_settings']
    store = settings['environment']['DS4_STORE_GB']
    if store != {'maya': '32', 'strata': '64'}[ROUTES[profile['id']]]:
        raise ValueError('Unqualified DeepSeek expert store size')
    path = root / settings['expert_profile']
    if (path != root / 'runtimes/deepseek-1214/expert-profile-ds4.bin'
            or path.resolve() != path or path.stat().st_size != 40 * 384 * 4
            or hashlib.sha256(path.read_bytes()).hexdigest() != pins['expert_profile_sha256']):
        raise ValueError('DeepSeek expert profile identity changed')
    return store, path


def prepare(profile, root=ROOT):
    route = profile['id']
    engine = ROUTES[route]
    pins = json.loads((root / MANIFEST).read_text())
    folder = root / BASE / 'IQ1_M'
    pack = folder.parent / ('trial-' + engine)
    storage = profile['storage']
    if (profile['engine'].lower() != engine or profile['runtime_manifest'] != MANIFEST
            or storage['checkpoint_directory'] != BASE + '/IQ1_M'
            or len(pins['weights']) != 7 or storage.get('file_transports') != dict.fromkeys(pins['weights'], 'nvme')):
        raise ValueError('Unexpected DeepSeek release, engine or shard assignment')
    # Full SHA-256 readback is done at installation, before either route is exposed.
    for name, receipt in pins['weights'].items():
        shard = folder / name
        if shard.resolve() != shard or shard.stat().st_size != receipt['bytes']:
            raise ValueError('DeepSeek shard identity or size changed')
    if engine == 'maya':
        src = root / 'runtimes/project-maya'
        exe = src / 'build/maya-ds4'
    else:
        src = root / 'runtimes/strata-unsloth-029/source'
        exe = src.parent / 'engine/strata-dsv41'
    hashes = pins['engines'][engine]
    for path in (exe, src / 'serve/server.py', pack / 'tensors.txt', pack / 'ds4.txt',
                 pack / 'engram.bin', pack / 'tokenizer/vocab.json'):
        if str(path.relative_to(root)) not in hashes:
            raise ValueError('Missing DeepSeek runtime receipt')
    for name, digest in hashes.items():
        path = root / name
        if (not path.resolve().is_relative_to(root) or path.resolve() != path
                or hashlib.sha256(path.read_bytes()).hexdigest() != digest):
            raise ValueError('DeepSeek runtime identity changed: ' + name)
        if pack in path.parents and path.stat().st_dev != folder.stat().st_dev:
            raise ValueError('DeepSeek pack must share the checkpoint device')
    store, expert_profile = expert_settings(profile, root, pins)
    slots = root / 'data/router' / (route + '-1214-slots')
    slots.mkdir(mode=0o700, parents=True, exist_ok=True)
    env = dict(DS4_STORE_GB=store, DS4_STORE_POLICY='1', DS4_ENGRAM_RAM='0', DS4_NO_VIEW='1',
               MAYA_DS4_SLOT_DIR=str(slots), STRATA_DS4_SLOT_DIR=str(slots))
    args = ['--pack', str(pack), '--max-context', '32768', '--eos', '1', '--dspark', 'none',
            '--tp', '2', '--reserve-mib', '1024', '--vision', 'off', '--cpu-threads', '14',
            '--prefill-chunk', '8192', '--mmap-experts', 'on', '--expert-profile', str(expert_profile), '--profile-readonly']
    return dict(exe=str(exe), cwd=str(src), args=args, tokenizer=str(pack / 'tokenizer'),
                model_name=route, arch='deepseek41', lib_dirs=[str(exe.parent)], engine_ready_s=900,
                gpu=[0, 1], gpus_asked=True, layer_split='auto', env=env)
