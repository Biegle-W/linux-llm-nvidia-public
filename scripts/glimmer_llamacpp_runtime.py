"""Launch Muse Glimmer 1.5 with its pinned llama.cpp build and the trial-qualified registry settings.

The settings are the third run of the December 19 trial (docs/evidence/GLIMMER-NANO-TRIALS-20261219.md):
both cards under layer split 13/9, the DFlash 2 drafter fully on the cards, draft length 8.
"""
import json
from pathlib import Path

from llamacpp_worker import main as serve

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'glimmer-1.5-llamacpp'
MANIFEST = 'config/glimmer-1.5-llamacpp-runtime.json'
RUNTIME = Path('runtimes/llamacpp-manual/glimmer-b13518-20261219/source/build/bin')
CUDA_LIBRARIES = Path('runtimes/engine-tools/lib/python3.12/site-packages/nvidia/cu13/lib')
MODEL = 'Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf'
DRAFTER = 'dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf'
LIBRARIES = ('libllama-server-impl.so', 'libllama-common.so.1.2.0', 'libmtmd.so.1.2.0',
             'libllama.so.1.2.0', 'libggml.so.1.3.0', 'libggml-base.so.1.3.0',
             'libggml-cpu.so.1.3.0', 'libggml-cuda.so.1.3.0')
# Readiness proof read from the engine log: the drafter is the DFlash 2 one, not a fallback.
PLACEMENT_LINES = (r"adding speculative implementation 'draft-dflash2'",)


def build_command(profile, pins, *, port=10000, alias=PROFILE):
    settings = profile['selected_settings']
    if (profile['id'] != PROFILE or profile['runtime_manifest'] != MANIFEST or profile['engine'] != 'llama.cpp'
            or profile['weight_quant'] != 'UD-Q4_K_XL' or settings['gpu'] != [0, 1]
            or settings['context'] != profile['allocated_context'] or settings['split_mode'] != 'layer'
            or settings['drafting'] != 'draft-dflash2'):
        raise ValueError('Glimmer registry and runtime settings disagree')
    if (pins['binary'] != str(RUNTIME / 'llama-server')
            or set(pins['runtime_files_sha256']) != {str(RUNTIME / name) for name in LIBRARIES}):
        raise ValueError('Incomplete or unexpected Glimmer runtime')
    weights = ROOT / pins['checkpoint_directory']
    return [
        str(ROOT / pins['binary']), '-m', str(weights / MODEL),
        '-ngl', str(settings['gpu_layers']), '-sm', settings['split_mode'],
        '--tensor-split', ','.join(map(str, settings['tensor_split'])),
        '-c', str(settings['context']), '-np', str(settings['parallel']), '-fa', settings['flash_attention'],
        '-ctk', settings['cache_type_k'], '-ctv', settings['cache_type_v'],
        '--jinja' if settings['jinja'] else '--no-jinja',
        '--temp', str(settings['temperature']), '--top-p', str(settings['top_p']), '--top-k', str(settings['top_k']),
        '--chat-template-kwargs', json.dumps(settings['chat_template_kwargs'], separators=(',', ':')),
        '-md', str(weights / DRAFTER), '--spec-type', settings['drafting'],
        '-ngld', str(settings['draft_gpu_layers']), '--spec-draft-n-max', str(settings['draft_length']),
        '--no-webui', '--host', '127.0.0.1', '--port', str(port), '--alias', alias,
        '--api-key-file', str(ROOT / 'data/local-api-key'), '--metrics',
    ]


def main(profile):
    return serve(work=ROOT / 'data/router/glimmer', profile=profile, manifest=ROOT / MANIFEST,
                 command_builder=build_command, receipt_files=(MODEL, DRAFTER),
                 library_dirs=(ROOT / RUNTIME, ROOT / CUDA_LIBRARIES), placement_lines=PLACEMENT_LINES)
