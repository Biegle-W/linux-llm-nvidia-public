#!/usr/bin/env python3
"""Prepare/apply a narrow GPU-lock-aware idle adapter to pinned native controls."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

MARKER = '# Managed NVIDIA idle reservation'


def adapt_idle_timer(source):
    """Keep managed idle deadlines fixed when newer controls add keep_alive."""
    sleeps = ('time.sleep(max(1.0, min(30.0, self.idle_unload_s / 4)))',
              'time.sleep(max(1.0, min(30.0, (limit or 120.0) / 4)))')
    matched = [value for value in sleeps if source.count(value)]
    assert len(matched) == 1 and source.count(matched[0]) == 1
    sleep = matched[0]
    sleep_line = next(line for line in source.splitlines() if line.strip() == sleep)
    indent = sleep_line[:len(sleep_line)-len(sleep_line.lstrip())]
    source = source.replace(sleep, sleep.replace('min(30.0,', 'min(5.0 if getattr(self, "idle_lock_path", None) else 30.0,'), 1)
    if '(limit or 120.0)' in sleep:
        query = indent + 'limit = self.idle_limit()'
        assert source.splitlines().count(query) == 2
        source = source.replace('\n'+query+'\n', '\n'+indent+'limit = self.idle_unload_s if getattr(self, "idle_lock_path", None) else self.idle_limit()\n')
    return source


def vision_phases(source):
    """Observe encoder loading separately from image computation, including errors."""
    # Newer Maya only releases an on-demand encoder when GPU lending is used.
    # Preserve this project's request-scoped CPU encoder release as well.
    # Maya 1.1.72 added a second on-demand case (room beside the model); both forms are rewritten.
    for release in ('if self.lend is not None and self.proc is not None:',
                    'if (self.lend is not None or self.room is not None) and self.proc is not None:'):
        if release in source:
            assert source.count(release) == 1
            source = source.replace(release, 'if self.proc is not None:')
    tree = ast.parse(source)
    vision = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Vision')
    lines = source.splitlines(keepends=True)
    methods = [n for n in vision.body if isinstance(n, ast.FunctionDef) and n.name in ('_start', 'encode')]
    assert len(methods) == 2
    for method in sorted(methods, key=lambda n: n.lineno, reverse=True):
        name = method.name
        field = '_managed_loading_depth' if name == '_start' else '_managed_encoding_depth'
        helper = '_managed_original_' + name.lstrip('_')
        original = ''.join(lines[method.lineno - 1:method.end_lineno])
        original = original.replace('def ' + name + '(', 'def ' + helper + '(', 1)
        wrapper = (f'    def {name}(self, *args, **kwargs):\n'
                   f'        self.{field} = getattr(self, "{field}", 0) + 1\n'
                   f'        try:\n            return self.{helper}(*args, **kwargs)\n'
                   f'        finally:\n            self.{field} -= 1\n\n')
        lines[method.lineno - 1:method.end_lineno] = [wrapper + original]
    return ''.join(lines)


def transform(text, family):
    newline = '\r\n' if '\r\n' in text else '\n'
    source = text.replace('\r\n', '\n')
    if MARKER in source:
        return text
    tree = ast.parse(source)
    service = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Service')
    method = next(node for node in service.body if isinstance(node, ast.FunctionDef) and node.name == 'unload')
    lines = source.splitlines(keepends=True)
    body = ''.join(lines[method.lineno - 1:method.end_lineno])
    assert body.count('        try:\n') == 1
    body = body.replace('        try:\n', '        idle_owner = None\n        lock_path = getattr(self, "idle_lock_path", None)\n        try:\n', 1)
    anchor = '            self.engine.close()' if family == 'maya' else '            self.engine.unload()'
    assert body.count(anchor) == 1
    reservation = '''            # Managed NVIDIA idle reservation: FIFO ownership makes native request admission atomic.
            if idle_for is not None and lock_path:
                idle_owner = {"owner": "native-idle", "pid": os.getpid(), "nonce": time.monotonic_ns()}
                try:
                    with Path(lock_path).open("x") as stream:
                        json.dump(idle_owner, stream)
                except FileExistsError:
                    idle_owner = None
                    return "busy"
'''
    if family == 'maya':
        reservation += '''            if idle_owner is not None and self.vision is not None and hasattr(self.vision, "_stop"):
                with self.vision.lock:
                    self.vision._stop()
'''
    body = body.replace(anchor, reservation + anchor, 1)
    old_activity = '            if idle_for is not None and time.time() - (self.last_request_at or self.started_at) < idle_for:'
    assert body.count(old_activity) == 1
    body = body.replace(old_activity, '''            managed_last = self.last_request_at or self.started_at
            activity_path = getattr(self, "idle_activity_path", None)
            if idle_for is not None and activity_path:
                try:
                    managed_last = max(managed_last, float(Path(activity_path).read_text()))
                except (OSError, ValueError):
                    return "busy"
            if idle_for is not None and time.time() - managed_last < idle_for:''', 1)
    old = '        finally:\n            self.fifo.release()'
    assert body.count(old) == 1
    body = body.replace(old, '''        finally:
            try:
                if idle_owner is not None and json.loads(Path(lock_path).read_text()) == idle_owner:
                    Path(lock_path).unlink()
            except (OSError, ValueError):
                pass
            finally:
                self.fifo.release()''', 1)
    lines[method.lineno - 1:method.end_lineno] = [body]
    source = ''.join(lines)
    if family == 'maya':
        # Maya 1.2.10 reads the setting through idle_unload_setting(); older servers compute it in place.
        anchors = ('    svc.idle_unload_s = idle_unload_setting(cfg, cli=a.idle_unload)',
                   '    svc.idle_unload_s = max(0.0, a.idle_unload if a.idle_unload is not None else float(cfg.get("idle_unload_s") or 0))')
        matched = [value for value in anchors if source.count(value)]
        assert len(matched) == 1
        anchor = matched[0]
    else:
        anchor = '    svc.idle_unload_s = a.idle_unload if a.idle_unload is not None else float(cfg.get("idle_unload_s") or 0)'
    assert source.count(anchor) == 1
    source = source.replace(anchor, anchor + '\n    svc.idle_lock_path = cfg.get("idle_lock_path")\n    svc.idle_activity_path = cfg.get("idle_activity_path")', 1)
    source = adapt_idle_timer(source)
    status_anchor = '                now = time.time()\n                if s.get("busy"):'
    assert source.count(status_anchor) == 1
    loading = ('svc._engine_start.locked() or svc.reloading() or vision_loading or (svc.fifo.locked() and not s.get("busy") and not vision_compute)' if family == 'maya'
               else 'vision_loading or (svc.fifo.locked() and not s.get("busy") and not vision_compute)')
    loaded = ('not hasattr(svc.engine, "alive") or svc.engine.alive()' if family == 'maya'
              else 'svc.loaded()')
    source = source.replace(status_anchor, '                vision_loading = bool(getattr(svc.vision, "_managed_loading_depth", 0))\n'
                            + '                vision_compute = bool(getattr(svc.vision, "_managed_encoding_depth", 0)) and not vision_loading\n'
                            + '                s["compute_active"] = vision_compute\n'
                            + '                s["loading"] = bool(' + loading + ')\n'
                            + '                s["loaded"] = bool(' + loaded + ')\n' + status_anchor, 1)
    source = vision_phases(source)
    compile(source, '<native-idle-adapter>', 'exec')
    return source.replace('\n', newline)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--family', choices=['maya', 'strata'], required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected-sha256')
    args = parser.parse_args()
    raw = args.source.read_bytes()
    before = hashlib.sha256(raw).hexdigest()
    patched = transform(raw.decode(), args.family).encode()
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / 'before.py').write_bytes(raw)
    (args.output / 'after.py').write_bytes(patched)
    record = {'family': args.family, 'before_sha256': before,
              'after_sha256': hashlib.sha256(patched).hexdigest(), 'applied': False}
    if args.apply:
        if args.expected_sha256 != before:
            raise SystemExit('Review the current source hash before applying this adapter.')
        args.source.write_bytes(patched)
        record['applied'] = True
    (args.output / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record))


if __name__ == '__main__':
    main()
