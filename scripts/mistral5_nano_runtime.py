"""Verify the Mistral 5 Nano Maya-L files and build the two-card maya-nemochonk launch.

The configuration is generated from the registry and config/mistral-5-nano-maya-runtime.json (no private preset).
It matches the December 19 trial (docs/evidence/GLIMMER-NANO-TRIALS-20261219.md) except for the per-card VRAM
reserve, raised from the engine's 0.4 GiB default so the router's 256 MiB free-memory floor keeps a margin, and
for the page-cache release below.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'mistral-5-nano-maya'
MANIFEST = 'config/mistral-5-nano-maya-runtime.json'
ENGINE = 'runtimes/project-maya'
ENGINE_FILES = {'build/maya-nemochonk', 'serve/server.py'}
TOKENIZER_FILES = {'chat_template.jinja', 'merges.txt', 'tokenizer.json', 'token_type.json', 'vocab.json'}
SHARDS = ('NemoChonk-Nano-95B-A7B-Preview-Maya-L-MXFP4-00001-of-00002.gguf',
          'NemoChonk-Nano-95B-A7B-Preview-Maya-L-MXFP4-00002-of-00002.gguf')
SAMPLING = {'temperature': 1.0, 'top_p': 1.0, 'min_p': 0.005}
SETTINGS = {'context': 32768, 'gpu': [0, 1], 'layer_split': 'auto', 'parallel': 1, 'drafting': 'auto',
            'kv': 'f16', 'vram_reserve_gb': 1.0, 'thinking': 'low', 'sampling': SAMPLING, 'gpu_free_floor_mib': 256,
            'file_cache_release_gib': 2}


def verify_hashes(folder, hashes, required):
    if set(hashes) != required:
        raise ValueError('Incomplete or unexpected runtime hash list')
    for name, digest in hashes.items():
        with (folder / name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('runtime hash mismatch: ' + name)


def release_file_cache(group, threshold=SETTINGS['file_cache_release_gib'] * 1024 ** 3):
    """Drop the worker's page cache of the mapped shards without swapping; return the bytes requested.

    The engine maps the 60 GB pack, copies every tensor to VRAM or pinned RAM and does not read the file again.
    Left in place, that cache fills host RAM beside about 40 GiB of worker memory, the kernel swaps worker pages
    to make room, and the swap guard stops a long run.
    """
    stats = dict(line.split() for line in (group / 'memory.stat').read_text().splitlines())
    cached = int(stats['active_file']) + int(stats['inactive_file'])
    if cached < threshold:
        return 0
    try:
        (group / 'memory.reclaim').write_text(f'{cached} swappiness=0')
    except BlockingIOError:
        pass  # the kernel reclaimed less than requested; the next sample asks again
    return cached


def prepare_config(profile, root=ROOT):
    root = Path(root).resolve()
    if (profile['id'] != PROFILE or profile['engine'] != 'Maya' or profile['allocated_context'] != 32768
            or profile['runtime_manifest'] != MANIFEST):
        raise ValueError('Unexpected Mistral 5 Nano profile, context or runtime manifest')
    pins = json.loads((root / MANIFEST).read_text())
    if (pins['schema'] != 1 or pins['profile'] != PROFILE or pins['engine_directory'] != ENGINE
            or pins['checkpoint_directory'] != profile['storage']['checkpoint_directory']):
        raise ValueError('Mistral 5 Nano runtime manifest differs from the registry')
    weights = root / pins['checkpoint_directory']
    if tuple(row['file'] for row in pins['files']) != SHARDS:
        raise ValueError('Unexpected Mistral 5 Nano shard list')
    # Full SHA-256 readback was done at download; the two shards are 60 GB on SATA.
    for row in pins['files']:
        if (not re.fullmatch('[0-9a-f]{64}', row['sha256']) or row['publisher_sha256_matched'] is not True
                or (weights / row['file']).stat().st_size != row['bytes']):
            raise ValueError('Mistral 5 Nano weight receipt or size mismatch: ' + row['file'])
    engine = root / pins['engine_directory']
    tokenizer = root / pins['tokenizer_directory']
    if tokenizer.parent != weights:
        raise ValueError('Mistral 5 Nano tokenizer must sit beside the weights')
    verify_hashes(engine, pins['engine_files_sha256'], ENGINE_FILES)
    verify_hashes(tokenizer, pins['tokenizer_files_sha256'], TOKENIZER_FILES)
    if profile['selected_settings'] != SETTINGS:
        raise ValueError('Mistral 5 Nano registry settings differ from the qualified launch')
    return dict(
        exe=str(engine / 'build/maya-nemochonk'), backend='cuda', gpu=[0, 1], cwd=str(engine),
        args=['--serve', '--backend', 'cuda', '--model', str(weights / SHARDS[0]), '--max-context', '32768',
              '--kv', 'f16', '--gpus', '0,1', '--drafting', 'auto', '--reserve-gb', '1.0'],
        tokenizer=str(tokenizer), chat_template=str(tokenizer / 'chat_template.jinja'), model_name=PROFILE,
        sampling=dict(SAMPLING), lib_dirs=[], web_ui=False, env={},
        installer={'family': 'nemochonk', 'nemochonk_quant': 'maya-l', 'mtp': 'builtin', 'drafting': 'auto'})
