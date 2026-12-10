"""Build and check the Qwen4-35B-A3B launch on the Strata source build (main f60fcb3 with v0.2.28 merged + PR #7797, q4_lite CUDA 13 sm_86, DFlash2 drafter) before the router starts it.

The configuration is generated from the registry and config/qwen4-35b-strata-runtime.json (no private preset).
It matches arm C of the December 7 side test (docs/evidence/QWEN4-STRATA-DFLASH2-20261207.md) except for the
log path and the keys the router adds for every Strata entry.
"""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'qwen4-35b-strata'
MANIFEST = 'config/qwen4-35b-strata-runtime.json'
MODEL = 'qwen4-35b-a3b-ud-iq4_xs'
SELECTOR = {'kind': 'strata-generated-config', 'name': MODEL}
COMMIT = '3c18849d1ec6a9d737c05a691b0f339f502da6e5'
EXE = 'packages/q4lite/strata'
PYTHON = 'terminal/python/bin/python3'
DRAFT_VOCAB = 'terminal/data/draft_vocab.bin'
DRAFTER = 'dflash2/dflash2-qwen4-q8.pack'
ENGINE_FILES = {EXE, 'terminal/strata.py', 'terminal/serve/server.py', DRAFT_VOCAB}
LIBRARY_FILES = {'libcudart.so.13', 'libcublas.so.13', 'libcublasLt.so.13'}
TOKENIZER_FILES = {'chat_template.jinja', 'merges.txt', 'tokenizer.json', 'token_type.json', 'vocab.json'}
SOURCE_SHARD = 'UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf'
TRUNK = 'qwen4-35b-a3b-trunk40.gguf'
ENVIRONMENT = {'CUDA_DEVICE_ORDER': 'PCI_BUS_ID', 'STRATA_NO_ARENA_THP': '1', 'STRATA_MTP_STAGE0': '1'}
SETTINGS = {'context': 131072, 'gpu': [0, 1], 'layer_split': 'auto', 'parallel': 1, 'drafting': 'dflash2',
            'draft_tap': 'block-input', 'kv': 'int8', 'expert_cache': 'auto', 'prefill': 4096, 'vram_reserve_mib': 512,
            'thinking': 'hidden', 'environment': ENVIRONMENT}
NATIVE_SOURCE = 'runtimes/strata-manual/0.2.29-qwen4-20261210/terminal/serve/server.py'


def verify_hashes(folder, hashes, required):
    if set(hashes) != required:
        raise ValueError('Incomplete or unexpected runtime hash list')
    for name, digest in hashes.items():
        with (folder / name).open('rb') as stream:
            if hashlib.file_digest(stream, 'sha256').hexdigest() != digest:
                raise ValueError('runtime hash mismatch: ' + name)


def prepare_config(profile, root=ROOT):
    root = Path(root).resolve()
    if (profile['id'] != PROFILE or profile['engine'] != 'Strata' or profile['allocated_context'] != 131072
            or profile['runtime_manifest'] != MANIFEST or profile['runtime_selector'] != SELECTOR):
        raise ValueError('Unexpected Qwen4 profile, context or runtime selector')
    pins = json.loads((root / MANIFEST).read_text())
    if (pins['schema'] != 1 or pins['profile'] != PROFILE or pins['engine_commit'] != COMMIT
            or pins['checkpoint_directory'] != profile['storage']['checkpoint_directory']):
        raise ValueError('Qwen4 runtime manifest differs from the registry')
    weights = root / pins['checkpoint_directory']
    for row in pins['files']:
        if (not re.fullmatch('[0-9a-f]{64}', row['sha256']) or type(row['publisher_sha256_matched']) is not bool
                or (weights / row['file']).stat().st_size != row['bytes']):
            raise ValueError('Qwen4 weight receipt or size mismatch: ' + row['file'])
    if not all(row['publisher_sha256_matched'] for row in pins['files'] if row['file'].startswith(('UD-IQ4_XS/', 'MTP/'))):
        raise ValueError('Qwen4 source files need publisher-matched hashes')
    engine = root / pins['engine_directory']
    libraries = root / pins['library_directory']
    tokenizer = root / pins['tokenizer_directory']
    verify_hashes(engine, pins['engine_files_sha256'], ENGINE_FILES)
    verify_hashes(libraries, pins['library_files_sha256'], LIBRARY_FILES)
    verify_hashes(tokenizer, pins['tokenizer_files_sha256'], TOKENIZER_FILES)
    if profile['selected_settings'] != SETTINGS:
        raise ValueError('Qwen4 registry settings differ from the trial')
    if sum(row['file'] == DRAFTER for row in pins['files']) != 1:
        raise ValueError('Qwen4 DFlash2 drafter pack is not in the runtime manifest')
    return dict(
        engine='strata', exe=str(engine / EXE), cwd=str(weights),
        args=['--pack', str(weights / 'pack-trunk40'), '--native', str(weights / TRUNK),
              '--native-dense-gguf', str(weights / TRUNK), '--ple-gguf', str(weights / SOURCE_SHARD),
              '--expert-profile', str(weights / 'expert-profile.bin'), '--expert-cache', 'auto',
              '--prefill', '4096', '--max-context', '131072', '--kv', 'int8', '--vram-reserve-mib', '512'],
        # The control writes the DFlash2 flags itself (--draft dflash2 --draft-fallback none --spec 6 --draft-conf by expert slots, its bundled
        # draft vocabulary) once the run config names the pack; a Qwen4 config with --draft flags in args has them dropped.
        drafting='dflash2', draft_model=str(weights / DRAFTER), draft_tap='block-input',
        model_name=MODEL, lib_dirs=[str(libraries)], gpu=[0, 1], layer_split='auto', parallel=1,
        env=dict(ENVIRONMENT), tokenizer=str(tokenizer))


def launch_command(profile, target, root=ROOT):
    """The source build's own control, run with the folder's .venv: (command, working directory, extra environment)."""
    root = Path(root).resolve()
    pins = json.loads((root / MANIFEST).read_text())
    engine = root / pins['engine_directory']
    isolated = root / 'data/strata-qwen4'
    environment = dict(XDG_STATE_HOME=str(isolated / 'state'), XDG_CONFIG_HOME=str(isolated / 'config'),
                       XDG_CACHE_HOME=str(isolated / 'cache'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
    command = [str(engine / PYTHON), '-W', 'ignore', str(engine / 'terminal/strata.py'),
               'serve', '--profile', str(target), '--offline']
    return command, str(engine / 'terminal'), environment
