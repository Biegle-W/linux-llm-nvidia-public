#!/usr/bin/env python3
"""Open the existing DSH instance using its private startup URL."""
from pathlib import Path
import re
import subprocess
import time
ROOT = Path(__file__).resolve().parents[1]
from visible_terminal import open_monitor
open_monitor('DeepSeek Harness', 'nvidia-dsh.service', [ROOT / 'data/dsh-web.log'])
path = ROOT / 'data/dsh-web.log'
was_active = subprocess.run(['systemctl', '--user', 'is-active', '--quiet', 'nvidia-dsh.service']).returncode == 0
offset = 0 if was_active or not path.exists() else path.stat().st_size
subprocess.run(['systemctl', '--user', 'start', 'nvidia-dsh.service'], check=True)
for _ in range(60):
    if path.exists():
        data = path.read_bytes()
        text = (data[offset:] if len(data) >= offset else data).decode(errors='replace')
        urls = re.findall(r'https?://127\.0\.0\.1:3080/[^\s\x1b]*', text)
        if urls:
            subprocess.Popen(['xdg-open', urls[-1]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raise SystemExit(0)
    time.sleep(1)
raise SystemExit('DSH is not ready; inspect nvidia-dsh.service.')
