"""Load this server's router settings (router/server.json) and make the shared modules importable."""
import json
from pathlib import Path
import sys

SHARED = Path(__file__).resolve().parent
ROOT = SHARED.parents[1]
if str(SHARED) not in sys.path:
    sys.path.insert(0, str(SHARED))

REQUIRED = ('server', 'api_port', 'hub_port', 'access_config', 'default_allowed_subnets',
            'hub_requires_key', 'queue', 'web_search')


def load(root=ROOT):
    """router/server.json plus 'root'. Hardware- and host-specific values live there, not in shared code."""
    root = Path(root)
    config = json.loads((root / 'router/server.json').read_text())
    missing = [key for key in REQUIRED if key not in config]
    if missing:
        raise ValueError('router/server.json lacks: ' + ', '.join(missing))
    if config['server'] not in ('amd', 'nvidia'):
        raise ValueError('router/server.json: server must be amd or nvidia')
    return dict(config, root=str(root))
