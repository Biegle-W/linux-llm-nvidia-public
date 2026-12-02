#!/usr/bin/env python3
"""NVIDIA entry points for the shared router (router/shared/).

hub_main(): the private loopback model hub on 127.0.0.1:10101 (network/hub.py runs it).
main():     the authenticated API gateway on port 10100 (same as network/api.py).
Settings: router/server.json and the private data/router/access.json.
"""
import json
import os
from pathlib import Path
import sys

NETWORK = Path(__file__).resolve().parent
ROOT = NETWORK.parent
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(NETWORK))
sys.path.insert(0, str(ROOT / 'router/shared'))
import shared_config as router_config  # noqa: E402
import shared_hub  # noqa: E402
from shared_hub import apply_request_defaults, HubError  # noqa: E402,F401  (scripts/smoke_dsh_tools.py)
from inference_policy import load_policy  # noqa: E402


def load_config():
    config = router_config.load(ROOT)
    if not isinstance(config.get('idle_timeout_s'), int):
        config['idle_timeout_s'] = load_policy()['idle_timeout_s']
    return config


def hub_main():
    """Run only on loopback; the separate gateway owns client authentication and bindings."""
    os.environ['NVIDIA_API_ONLY'] = '1'
    import argparse
    from router_driver import Driver
    config = load_config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / config['access_config'])
    args = parser.parse_args()
    access = json.loads(args.config.read_text())
    key_file = Path(access['key_file'])
    if key_file.stat().st_mode & 0o077:
        raise SystemExit('API key must be owner-only.')
    key = key_file.read_text().strip()
    if len(key) < 32:
        raise SystemExit('A strong API key is required.')
    shared_hub.serve(Driver(key, idle_timeout=config['idle_timeout_s']), config, key=key,
                     port=access.get('hub_port', config['hub_port']))


def main():
    # Preserve old service/CLI entry points as the thin API, not another model owner.
    from api import main as api_main
    api_main()


if __name__ == '__main__':
    main()
