"""Shared API model names, identical on the AMD and NVIDIA servers.

The owner's rule (November 26, 2026): clients see the same model names on both servers.
benchmarks/shared/models.json maps each shared API name to this server's internal route.
Internal route ids and each server's legacy aliases stay accepted, so saved selections keep working.
"""
import json
from pathlib import Path


def api_names(root, server):
    """Shared API name -> this server's internal route; {} when the shared file is unreadable."""
    try:
        names = json.loads((Path(root) / 'benchmarks/shared/models.json').read_text()).get('api_names', {})
    except (OSError, ValueError, AttributeError):
        return {}
    return {public: routes[server] for public, routes in names.items()
            if isinstance(routes, dict) and routes.get(server)}


def resolve(name, routes, names, aliases=None):
    """The internal route for a request's model field, or None when unknown or retired.

    Order: an internal route id, then a legacy alias, then a shared API name.
    """
    if not isinstance(name, str):
        return None
    if name in routes:
        return name
    route = (aliases or {}).get(name) or names.get(name)
    return route if route in routes else None


def public_ids(routes, names):
    """Internal route -> the id clients see (its shared API name where one exists)."""
    public = {route: name for name, route in names.items() if route in routes}
    return {route: public.get(route, route) for route in routes}


def rename_model(value, name):
    """Show the client the model name it asked for, in Chat, Completions and Responses payloads."""
    if isinstance(value, dict):
        if 'model' in value:
            value['model'] = name
        if isinstance(value.get('response'), dict) and 'model' in value['response']:
            value['response']['model'] = name
    return value


def rename_frame(raw, name):
    """Rewrite the model field inside one SSE frame; anything that is not a JSON data line passes unchanged."""
    if b'"model"' not in raw:
        return raw
    out = []
    for line in raw.split(b'\n'):
        if line.startswith(b'data:') and line[5:].strip() not in (b'', b'[DONE]'):
            ending = b'\r' if line.endswith(b'\r') else b''
            try:
                line = b'data: ' + json.dumps(rename_model(json.loads(line[5:]), name)).encode() + ending
            except (ValueError, UnicodeDecodeError):
                pass
        out.append(line)
    return b'\n'.join(out)


def rename_body(raw, name):
    """Rename a whole JSON response body; bodies without a model field pass byte-for-byte."""
    if b'"model"' not in raw:
        return raw
    try:
        value = json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return raw
    if not isinstance(value, dict):
        return raw
    return json.dumps(rename_model(value, name)).encode()
