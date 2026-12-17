"""Run the Tela MiniMax H3 entry (`tela serve`) on the RTX 3080 Ti under an exclusive GPU reservation.

Admission, reservation and release follow scripts/comfy_run.py: GPU unlock verified,
router idle, no other GPU owner (data/GPU-LOCK) or CUDA process, both cards idle,
publisher SHA-256 of every weight file and of the pinned engine and ffmpeg binaries,
SATA placement. The worker (scripts/tela_worker.py) runs in llm-tela-h3.service with
the shared ComfyUI cgroup limits and guards and stops after 600 s idle.

--serve --mode image or --mode video keeps the API on http://127.0.0.1:8765 until idle stop or Ctrl+C.
--validate sends one 1024x1024 image and one 512x288x39 video request, checks them and stops.
"""
from pathlib import Path
import argparse
import base64
import errno
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import uuid
from cli_short_models import inactive, property_of
from gpu_transport_health import require_host_staged
from pair_p2p_health import require_verified_pair
from profile_catalog import comfy_worker_budget, budget_systemd_size, require_host_capacity

ROOT = Path(__file__).resolve().parents[1]
UNIT = 'llm-tela-h3.service'
IMAGE_PROMPT = ('A detailed editorial photograph of a small red fox standing in fresh white snow beside a dark green pine tree. '
                'The fox faces the camera, with two alert triangular ears, amber eyes, a black nose and a fluffy orange tail curled to its right. '
                'Warm sunrise light enters from the left, illuminating individual hairs and tiny snow crystals. '
                'A softly blurred forest fills the background. Natural colors, realistic anatomy, no text, square composition.')
VIDEO_PROMPT = ('A red fox standing in snow slowly turns its head toward the camera and blinks. Gentle snowflakes drift through the air. '
                'Static camera, natural sunrise light, realistic smooth motion.')


def check_port(host, port):
    """Allow a previous Tela worker's TIME_WAIT sockets to expire before reserving GPUs."""
    deadline = time.monotonic() + 70
    waiting = False
    while True:
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                probe.bind((host, port))
                return
            except OSError as exc:
                if exc.errno != errno.EADDRINUSE or time.monotonic() >= deadline:
                    raise
                rows = subprocess.check_output(
                    ['ss', '-Htan', f'( sport = :{port} )'], text=True, timeout=3).splitlines()
                if not rows or any(row.split()[:1] != ['TIME-WAIT'] for row in rows):
                    raise
        if not waiting:
            print('Waiting for previous Tela connections to close.', flush=True)
            waiting = True
        time.sleep(1)


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_install(config):
    """Pinned engine, ffmpeg and publisher weight hashes; weights on SATA."""
    runtime = ROOT / config['runtime']
    for name, expected in config['binary_sha256'].items():
        if not (digest(runtime / name) == expected):
            raise RuntimeError('Pinned Tela binary changed: ' + name)
    for name, expected in config['ffmpeg']['sha256'].items():
        if not (digest(ROOT / config['ffmpeg']['directory'] / name) == expected):
            raise RuntimeError('Pinned ffmpeg changed: ' + name)
    from storage_policy import verify_storage
    folders = sorted({str(Path(row['file']).parent) for row in config['files']})
    for folder in folders:
        verify_storage(dict(id=config['id'], storage=dict(checkpoint_directory=config['checkpoint_directory'] + '/' + folder,
                                                         required_transport=config['required_transport'])))
    for row in config['files']:
        path = ROOT / config['checkpoint_directory'] / row['file']
        if not (path.stat().st_size == row['bytes']):
            raise RuntimeError('Size differs: ' + row['file'])
        if not (digest(path) == row['sha256']):
            raise RuntimeError('Publisher SHA-256 differs: ' + row['file'])


def ended_unit():
    state = property_of(UNIT, 'ActiveState')
    return (state in ('inactive', 'failed')
            and (state == 'failed' or not property_of(UNIT, 'InvocationID'))
            and property_of(UNIT, 'MainPID') == '0' and not property_of(UNIT, 'ControlGroup'))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--serve', action='store_true')
    mode.add_argument('--validate', action='store_true')
    parser.add_argument('--foreground-backend', action='store_true', help='Show tela serve logs in this terminal')
    parser.add_argument('--mode', choices=('image', 'video'), help='Choose a single checkpoint at startup')
    args = parser.parse_args()
    if args.mode is None:
        if args.validate:
            for name in ('image', 'video'):
                subprocess.run([sys.executable, '-B', __file__, *sys.argv[1:], '--mode', name], check=True)
            return
        if not sys.stdin.isatty():
            parser.error('Specify --mode image or --mode video')
        choice = input('Select Tela mode [1 image / 2 video] ').strip().lower()
        args.mode = {'1': 'image', '2': 'video'}.get(choice, choice)
        if args.mode not in ('image', 'video'):
            parser.error('Select image or video')

    def interrupted(*_):
        raise KeyboardInterrupt('Owned Tela coordinator interrupted')
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, interrupted)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise RuntimeError('Use visible_terminal.py foreground')
    os.umask(0o077)
    comfy = json.loads((ROOT / 'config/comfy-runtime.json').read_text())
    config = json.loads((ROOT / 'config/tela-runtime.json').read_text())
    budget = comfy_worker_budget(comfy)
    require_host_capacity(dict(id='tela', minimum_usable_ram_gib=comfy['minimum_usable_ram_gib']))
    work = ROOT / 'data/tela-h3' / time.strftime('%Y%m%d-%H%M%S-' + ('validate' if args.validate else 'serve'))
    work.mkdir(parents=True, exist_ok=False)
    state = dict(phase='preflight', mode=args.mode, entry=config['id'], version=config['version'], started=time.time(), pid=os.getpid(), work=str(work))

    def save():
        temp = work / 'state.tmp'
        temp.write_text(json.dumps(state, indent=2) + '\n')
        temp.replace(work / 'state.json')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    base = 'http://' + config['listen']

    def call(method, path, body=None, timeout=900, port=None, key=None):
        headers = {'Content-Type': 'application/json'}
        if key:
            headers['Authorization'] = 'Bearer ' + key
        url = (f'http://127.0.0.1:{port}' if port else base) + path
        req = urllib.request.Request(url, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        with opener.open(req, timeout=timeout) as response:
            return response.status, response.read()
    launch_attempted = False
    owned = lock = None
    tail = None
    save()
    try:
        require_verified_pair()
        require_host_staged()
        if not ('VERIFIED' in subprocess.check_output(['gpu-unlock-health', 'status', '--brief'], text=True)):
            raise RuntimeError('GPU unlock unverified')
        if not (inactive() and not (ROOT / 'data/GPU-LOCK').exists()):
            raise RuntimeError('Independent GPU owner preserved')
        for unit in (UNIT, 'llm-comfy-images.service'):
            if not (property_of(unit, 'ActiveState') not in ('active', 'activating')):
                raise RuntimeError(unit + ' already running')
        key = (ROOT / 'data/local-api-key').read_text().strip()
        busy_fields = ('busy', 'inflight', 'queued', 'loading_model', 'idle_unloading_model', 'switching', 'admission_active')
        health = json.loads(call('GET', '/health', port=10100, key=key, timeout=10)[1])
        if any(health.get(k) for k in busy_fields):
            raise RuntimeError('Router busy')
        print('Verifying pinned Tela ' + config['version'] + ', ffmpeg and publisher hashes (44.8 GB, about 2 minutes); guards=' +
              json.dumps(comfy['guard_policy']), flush=True)
        verify_install(config)
        host, port = config['listen'].rsplit(':', 1)
        check_port(host, int(port))
        lock = dict(owner='tela-minimax-h3', pid=os.getpid(), unit=UNIT, nonce=uuid.uuid4().hex, started=time.time())
        fd = os.open(ROOT / 'data/GPU-LOCK', os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w') as stream:
            stream.write(json.dumps(lock) + '\n')
        if not (inactive()):
            raise RuntimeError('New independent GPU owner preserved')
        health = json.loads(call('GET', '/health', port=10100, key=key, timeout=10)[1])
        if any(health.get(k) for k in busy_fields):
            raise RuntimeError('Router became active during preflight')
        apps = subprocess.check_output(['nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader,nounits'], text=True).strip()
        if apps:
            raise RuntimeError('Independent CUDA process preserved')
        free = [int(x) for x in subprocess.check_output(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], text=True).splitlines()]
        if not (len(free) == 2 and free[0] >= 11520 and free[1] >= 9472):
            raise RuntimeError('Both main GPUs must be idle before Tela admission')
        state['baseline_free_MiB'] = free
        launch_attempted = True
        subprocess.run(['systemd-run', '--user', '--collect', '--unit=' + UNIT,
                        '--property=MemoryHigh=' + budget_systemd_size(budget['high']),
                        '--property=MemoryMax=' + budget_systemd_size(budget['max']), '--property=MemorySwapMax=infinity',
                        '--property=OOMPolicy=kill', '--property=KillMode=control-group', '--property=TimeoutStopSec=45',
                        '--property=NoNewPrivileges=yes', '--property=UMask=0077',
                        '--property=StandardOutput=append:' + str(work / 'engine.log'),
                        '--property=StandardError=append:' + str(work / 'engine.log'),
                        '/usr/bin/python3', str(ROOT / 'scripts/tela_worker.py'), str(work), args.mode], check=True)
        owned = property_of(UNIT, 'InvocationID')
        if not (owned):
            raise RuntimeError('Missing invocation ID')
        state.update(phase='starting', invocation=owned)
        save()
        if args.foreground_backend:
            tail = subprocess.Popen(['tail', '-n', '+1', '-F', str(work / 'engine.log')])
        t0 = time.monotonic()
        deadline = t0 + 180
        while time.monotonic() < deadline:
            if not (property_of(UNIT, 'InvocationID') == owned and property_of(UNIT, 'ActiveState') == 'active'):
                raise RuntimeError('Owned Tela worker stopped')
            try:
                if json.loads(call('GET', '/health', timeout=3)[1]).get('ready'):
                    break
            except OSError:
                pass
            time.sleep(1)
        else:
            raise TimeoutError('Tela did not become ready')
        state.update(phase='ready', ready_s=round(time.monotonic() - t0, 1))
        save()
        endpoint = config['modes'][args.mode]['endpoint']
        print(f'Tela MiniMax H3 {args.mode} ready at {base}{endpoint}. '
              'Idle stop after 600 s. Ctrl+C stops it now.', flush=True)
        if args.serve:
            try:
                while property_of(UNIT, 'InvocationID') == owned and property_of(UNIT, 'ActiveState') == 'active':
                    time.sleep(2)
            except KeyboardInterrupt:
                state['stop_requested'] = True
            if (work / 'guard-stop.json').exists():
                raise RuntimeError('Tela guard stopped the worker')
        else:
            modes = config['modes']
            if args.mode == 'image':
                t = time.monotonic()
                status, body = call('POST', modes['image']['endpoint'], dict(modes['image']['request'], prompt=IMAGE_PROMPT, seed=27001))
                if not (status == 200):
                    raise RuntimeError('Image request rejected')
                image = base64.b64decode(json.loads(body)['data'][0]['b64_json'])
                if not (image[:8] == b'\x89PNG\r\n\x1a\n' and image[16:24] == (1024).to_bytes(4, 'big') * 2):
                    raise RuntimeError('Invalid image format or dimensions')
                (work / 'image-1024-seed27001.png').write_bytes(image)
                state['image'] = dict(wall_s=round(time.monotonic() - t, 2), sha256=hashlib.sha256(image).hexdigest())
                save()
                print('Image PASS: ' + json.dumps(state['image']), flush=True)
            else:
                t = time.monotonic()
                status, body = call('POST', modes['video']['endpoint'], dict(modes['video']['request'], prompt=VIDEO_PROMPT, seed=27001))
                if not (status == 202):
                    raise RuntimeError('Video request rejected')
                job = json.loads(body)
                while time.monotonic() - t < 1200:
                    if not (property_of(UNIT, 'InvocationID') == owned and property_of(UNIT, 'ActiveState') == 'active'):
                        raise RuntimeError('Owned Tela worker stopped')
                    job = json.loads(call('GET', '/v1/videos/' + job['id'])[1])
                    if job['status'] in ('completed', 'failed', 'cancelled'):
                        break
                    time.sleep(1)
                if not (job['status'] == 'completed'):
                    raise RuntimeError(str(job)[:1000])
                clip = work / 'video-512x288-39f-seed27001.mp4'
                clip.write_bytes(call('GET', '/v1/videos/' + job['id'] + '/content')[1])
                probe = subprocess.check_output([str(ROOT / config['ffmpeg']['directory'] / 'ffprobe'), '-v', 'error', '-show_entries',
                                                 'stream=codec_type,codec_name,width,height,nb_frames,channels', '-of', 'json', str(clip)], text=True)
                streams = json.loads(probe)['streams']
                if not ({s['codec_type'] for s in streams} == {'video', 'audio'}):
                    raise RuntimeError('Video must carry an audio track')
                video = next(s for s in streams if s['codec_type'] == 'video')
                audio = next(s for s in streams if s['codec_type'] == 'audio')
                if not ((video['codec_name'], video['width'], video['height'], int(video['nb_frames'])) == ('h264', 512, 288, 39)):
                    raise RuntimeError('Invalid video format or dimensions')
                if not ((audio['codec_name'], audio['channels']) == ('aac', 2)):
                    raise RuntimeError('Invalid audio format')
                state['video'] = dict(wall_s=round(time.monotonic() - t, 2), tela=job.get('tela'), streams=streams,
                                      sha256=hashlib.sha256(clip.read_bytes()).hexdigest())
                save()
                print('Video PASS: ' + json.dumps(state['video']), flush=True)
            if (work / 'guard-stop.json').exists():
                raise RuntimeError('Guard stopped worker')
        state['phase'] = 'pass'
        save()
    except BaseException as error:
        state.update(phase='failed', error=type(error).__name__ + ': ' + str(error))
        save()
        raise
    finally:
        for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(sig, signal.SIG_IGN)
        released = not launch_attempted
        if launch_attempted:
            try:
                current = property_of(UNIT, 'InvocationID')
                command = property_of(UNIT, 'ExecStart')
                # Recover a lost InvocationID only for this unique work directory.
                if (current and (not owned or owned == current)
                        and str(ROOT / 'scripts/tela_worker.py') in command
                        and any(token.rstrip(';') == str(work) for token in command.split())
                        and property_of(UNIT, 'InvocationID') == current):
                    subprocess.run(['systemctl', '--user', 'stop', UNIT], check=True, timeout=60)
                released = ended_unit()
            except (OSError, subprocess.SubprocessError, RuntimeError) as error:
                state['cleanup_error'] = type(error).__name__
        if lock and released:
            try:
                if json.loads((ROOT / 'data/GPU-LOCK').read_text()) == lock:
                    (ROOT / 'data/GPU-LOCK').unlink()
                    state['reservation_released'] = True
            except (OSError, ValueError):
                pass
        time.sleep(2)
        try:
            state['after_used_MiB'] = subprocess.check_output(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], text=True, timeout=5).split()
        except (OSError, subprocess.SubprocessError):
            state['after_used_MiB'] = None
        state.update(worker_inactive=released, guard_stop=(work / 'guard-stop.json').exists(),
                     idle_stop=(work / 'idle-stop').exists(), finished=time.time())
        save()
        if tail:
            tail.terminate()
            try:
                tail.wait(timeout=5)
            except subprocess.TimeoutExpired:
                tail.kill()
        print('Final state: ' + str(work / 'state.json'), flush=True)
    if not (released and state.get('reservation_released') and not state['guard_stop']):
        raise RuntimeError('Worker shutdown or reservation release failed')
    if args.validate:
        if not (state['after_used_MiB'] == ['1', '1']):
            raise RuntimeError('GPU memory still occupied after validation')


if __name__ == '__main__':
    main()
