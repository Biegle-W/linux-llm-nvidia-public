# Set up an RTX 3080 Ti and RTX 3080 for local inference

[Results](../README.md) · [Compare a run](BENCHMARK-REPORTING.md) · [Troubleshooting](#troubleshooting)

Start with **Inkling 2 Mini SQ-10**. Its 10.47 GB checkpoint fits across the two GPUs, so you can check the card split and a real response before tackling SSD streaming. Steps 1–3 cover the model and engine. Steps 4–5 add this project's optional, hardware-specific router.

The public checkout supplies settings, verification code and benchmark methods. You supply Linux, the GPU driver, the runtime, weights and tokenizer. The reference machine has 96 GB RAM, an i9-13900KS and an MSI MPG Z690 Carbon WiFi with the GPUs on direct CPU x8/x8 links. Peer access is off. A different board can run an engine independently. The router's [host transport check](../scripts/gpu_transport_health.py) verifies that particular board and boot.

## 1. Inspect the host

Use a Linux x86-64 installation with a working NVIDIA driver compatible with the CUDA 13 runtime, Git, Python 3, Bash and util-linux. Use a regular user account. The guarded Inkling profile checks for at least 90 GiB of usable system RAM. Clone once and run examples from the checkout root in the same shell.

```bash
git clone https://github.com/Biegle-W/linux-llm-nvidia-public.git
cd linux-llm-nvidia-public
git rev-parse HEAD
free -h
lsblk -o NAME,TYPE,TRAN,SIZE,FSTYPE,MOUNTPOINTS
python3 -B - <<'PY'
import json
from pathlib import Path
for row in json.loads(Path('config/maintained-profiles.json').read_text())['profiles']:
    disk = row['storage']
    print(row['id'], row['allocated_context'], disk['required_transport'], disk['checkpoint_directory'])
PY
```

On a managed host, run `gpu-unlock-health status --brief` before GPU work. Require **VERIFIED** and stop if `data/GPU-LOCK` exists. The [health service](GPU-UNLOCK-HEALTH.md) checks an existing installation. A stock Linux installation will usually lack this project-specific command. Use the standalone engine path below on such a machine.

```bash
nvidia-smi --query-gpu=index,pci.bus_id,name,memory.total,memory.free --format=csv
nvidia-smi topo -m
```

Expect GPU 0 to be the 12 GB Ti and GPU 1 the 10 GB card. Check PCI addresses before copying layer assignments. Each card must fit its own layers, working buffers and KV cache. Keep the desktop on integrated graphics if possible. Check free VRAM on **each** GPU.

## 2. Stage Inkling on SATA

Use the [Inkling manifest](../config/inkling-strata-runtime.json) as a parts list. Pick an existing writable SATA mount. Replace the example mount path below. Check the mount itself before creating any directory. If the mount is absent, a directory at the same path may consume space on your system drive.

```bash
SATA=/mnt/llm-sata
findmnt --mountpoint "$SATA" -o TARGET,SOURCE,FSTYPE
lsblk -o NAME,PKNAME,TYPE,TRAN,SIZE,MOUNTPOINTS
df -h "$SATA"
```

Continue only after matching the mount's parent disk to `sata`. On a fresh checkout, the following creates a dedicated model tree and puts temporary downloads and the Hugging Face cache on that drive. It refuses an existing destination. For an existing library, verify its paths and reuse matching files.

```bash
(
  set -eu
  mountpoint -q "$SATA"
  test ! -e models/strata && test ! -L models/strata || exit 1
  test ! -e "$SATA/strata" && test ! -L "$SATA/strata" || exit 1
  mkdir -p models "$SATA/strata/models/inkling-2-mini" "$SATA/strata/packs/inkling-2-mini-sq-10/tokenizer"
  ln -sT "$SATA/strata" models/strata
)
export HF_HOME="$SATA/hf-cache" TMPDIR="$SATA/download-tmp"
mountpoint -q "$SATA" && mkdir -p "$HF_HOME" "$TMPDIR"
for dir in models/strata/models/inkling-2-mini models/strata/packs/inkling-2-mini-sq-10/tokenizer "$HF_HOME" "$TMPDIR"; do
  findmnt -T "$(realpath -e "$dir")" -o TARGET,SOURCE
done
```

Stop on any failed check or unexpected device. This example dedicates the Strata tree to one resident model. Use separate per-model mounts or links before adding streamed models.

1. Obtain `Inkling-2-Mini-SQ-10.strata` from [the publisher](https://huggingface.co/strata-engine/Inkling-2-Mini-Strata). The recorded revision starts with `04996a1e`. Save it directly under `models/strata/models/inkling-2-mini/`. If using a browser, set its download and temporary locations explicitly.
2. Obtain the matching tokenizer from the Strata model pack. Put the five files listed in `tokenizer_files_sha256` in the manifest's `tokenizer_directory`. Check the chat template as well as the vocabulary.
3. Verify the full file before loading. The next check reads about 10.47 GB and confirms the physical drive.

```bash
python3 -B - <<'PY'
import hashlib, json
from pathlib import Path
from scripts.profile_catalog import get_profile
from scripts.storage_policy import verify_storage
pins = json.loads(Path('config/inkling-strata-runtime.json').read_text())
verify_storage(get_profile(pins['profile']))
for item in pins['files']:
    path = Path(pins['checkpoint_directory']) / item['file']
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            digest.update(block)
    if path.stat().st_size != item['bytes'] or digest.hexdigest() != item['sha256']:
        raise SystemExit(f'Check the revision and download for {path}')
    print('Verified', path.name)
PY
```

## 3. Run one engine

Use [Strata's Linux distribution](https://github.com/Niko1221/Strata) with its CUDA 13 Inkling component. Check the publisher's signature and the [component manifest](../config/inkling-strata-runtime.json). The measured combination was Strata 0.2.33 with Inkling 0.1.83. The component and control have independent versions.

For a standalone setup, select the local SQ-10 file and matching tokenizer in Strata. Use GPUs 0 and 1 in that order, automatic layer splitting, one sequence, drafting off and hidden thinking. Start with a modest context such as 8,192 for a first reply. The measured profile allocates 131,072. Look for two CUDA stages in the engine log and confirm that the experts fit in VRAM. Keep the server on loopback. Ask it to return the word `ready`, inspect both cards with `nvidia-smi`, and stop the engine before starting another service. A first reply verifies basic operation. [Benchmarking](BENCHMARK-REPORTING.md) requires the measured settings and protocol.

## 4. Optional guarded router

This section assumes a dedicated host with the reference hardware, systemd user services, cgroup v2, a running Tailscale client, and the project's verified GPU boot and host transport services. The public checkout omits per-host provisioning and boot proofs. If those prerequisites are missing, stay with step 3. Never copy a proof from another machine.

- Check [the current host policy](../scripts/gpu_transport_health.py) and [boot checks](REBOOT-AND-GPU-UNLOCK-RUNBOOK.md). Older three-card and peer-access experiments are historical.
- Provide the Strata control executable at `runtimes/bin/strata`. Extract the matching Inkling engine and libraries under `engine_directory` in the manifest. The [preset builder](../scripts/inkling_strata_runtime.py) checks engine and tokenizer hashes. Use an unused account or back up existing settings before writing a preset.
- The installer creates the gateway on loopback **and the host's Tailscale IPv4 address** at port 10100. Restrict tailnet access to intended clients. The hub uses loopback port 10101. Keep worker port 10000 private. Review [the installer](../network/install.py) before enabling services.

Check the runtime without writing a preset or loading a model. A missing file or hash mismatch identifies which component to recheck against the manifest.

```bash
test -x runtimes/bin/strata && PYTHONPATH=scripts python3 -B - <<'PY'
from inkling_strata_runtime import expected_config
from profile_catalog import get_profile
from pathlib import Path
expected_config(get_profile('inkling-strata'), Path.cwd())
print('Inkling runtime and tokenizer verified')
PY
```

On a fresh reference host, run this once. It stops on missing prerequisites or an existing credential or preset. The generated secret stays in an owner-only file.

```bash
(
  set -euo pipefail
  umask 077
  gpu-unlock-health status --brief | grep -w VERIFIED
  test ! -e data/GPU-LOCK && test ! -L data/GPU-LOCK || exit 1
  test ! -e data/local-api-key && test ! -L data/local-api-key || exit 1
  test -x runtimes/bin/strata
  python3 -B - <<'PY'
from scripts.gpu_transport_health import require_host_staged
from scripts.profile_catalog import get_profile, require_host_capacity
require_host_staged()
require_host_capacity(get_profile('inkling-strata'))
PY
  test ! -e "$HOME/.local/state/strata/launch/inkling-2-mini-sq-10.json"
  python3 -B scripts/inkling_strata_runtime.py --write-preset
  mkdir -p data
  python3 -B - <<'PY'
from pathlib import Path
import secrets
with Path('data/local-api-key').open('x') as stream:
    stream.write(secrets.token_hex(32) + '\n')
PY
  python3 -B network/install.py
  systemctl --user is-active nvidia-model-hub.service nvidia-model-router.service
)
```

The installer starts the API and hub. DSH and desktop clients are optional. See [network configuration](../network/README.md). The catalog lists configured routes even when their weights are missing. Request only a route you provisioned.

## 5. Check the API

Run on your own idle router. Check for reservations and other users before starting. The Python helper reads the local key without putting it in a command argument. The first request can take longer while the worker loads.

```bash
python3 -B - <<'PY'
from scripts.router_client import call
from pathlib import Path
model = 'inkling-2-mini-strata'
health = call('/health')
if Path('data/GPU-LOCK').is_symlink() or Path('data/GPU-LOCK').exists() or any(health.get(k) for k in
        ('busy', 'active_model', 'queued', 'inflight', 'switching', 'gpu_reserved', 'reservation')):
    raise SystemExit('Router occupied or reserved')
if model not in {row['id'] for row in call('/v1/models')['data']}:
    raise SystemExit('Inkling is missing from the catalog')
reply = call('/v1/chat/completions', {
    'model': model, 'messages': [{'role': 'user', 'content': 'Reply with the word ready.'}],
    'temperature': 0, 'max_tokens': 32, 'stream': False})
print(reply['choices'][0]['message']['content'])
PY
```

For an OpenAI-compatible client use `http://127.0.0.1:10100/v1` and `inkling-2-mini-strata`. The router unloads after 600 idle seconds. On a dedicated test host, release your own idle worker immediately after the check.

```bash
python3 -B - <<'PY'
from pathlib import Path
from scripts.router_client import call
h = call('/health')
if (Path('data/GPU-LOCK').is_symlink() or Path('data/GPU-LOCK').exists() or h.get('active_model') not in
        ('inkling-strata', 'inkling-2-mini-strata') or any(h.get(k) for k in
        ('busy', 'queued', 'inflight', 'switching', 'gpu_reserved', 'reservation'))):
    raise SystemExit('Leave this worker alone')
call('/router/unload', {})
if call('/health').get('active_model') is not None:
    raise SystemExit('Worker still active, check the router status')
print('Worker released')
PY
```

## Larger models

| Goal | What changes |
|---|---|
| Qwen4 35B on SATA | Budget 57.33 GB including derived files. Match the [two source shards, 40-layer trunk, tokenizer and DFlash2 pack](../config/qwen4-35b-strata-runtime.json). Use automatic splitting, int8 KV and the block-input tap. [DFlash2 comparison](evidence/QWEN4-STRATA-DFLASH2-20261207.md) |
| Flash-Next on NVMe | Place layers 0–28 on the 3080 and 29–47 plus the head on the Ti. Check MTP and [runtime pins](../config/flash-next-strata-runtime.json) before comparing speed. |
| DeepSeek 1214 on NVMe | Keep all seven IQ1_M shards, including Engram, and both packs on one device. Use 32,768 context, 8,192-token prefill chunks and the [verified expert profile](MAINTAINED-PROFILES.md). Maya uses 32 GB of expert RAM and Strata 64 GB. Both share 231.47 GB of weights. |

## Troubleshooting

| Symptom | First check |
|---|---|
| Model listed but load fails | Read `journalctl --user -u llm-router-worker.service -n 50` locally. Check mount, engine, tokenizer and current-boot proof. Keep logs private. |
| One card runs out of memory | Confirm card order, desktop usage, per-card free space and context. Reduce context in a separate standalone test before changing a measured profile. |
| Slow first reply | Measure process startup separately. Compare prefill at the same prompt length and cache state. |
| Worker stops under memory pressure | Inspect [RAM and pressure limits](INFERENCE-SWAP-POLICY.md). Reduce the expert cache or context and recheck headroom before retrying. |

[Compare a run](BENCHMARK-REPORTING.md) · [Back to results](../README.md)
