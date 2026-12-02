#!/usr/bin/env python3
"""NVIDIA entry point for the shared authenticated API gateway (router/shared/shared_gateway.py).

Port 10100 on loopback and Tailscale; only the private hub on 127.0.0.1:10101 owns model state.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'network'))
sys.path.insert(0, str(ROOT / 'router/shared'))
import shared_gateway  # noqa: E402


def main():
    from router import load_config
    shared_gateway.main(load_config())


if __name__ == '__main__':
    main()
