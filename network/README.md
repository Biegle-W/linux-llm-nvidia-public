# Router, model hub, DSH and desktop launchers

Reference for the network side of the server. What is live right now (models, versions, speeds) is in [docs/CURRENT-STATE.md](../docs/CURRENT-STATE.md); the dated log this file used to carry is archived in [NETWORK-README-LOG-THROUGH-20261108.md](../docs/evidence/NETWORK-README-LOG-THROUGH-20261108.md).

## Components

| Unit | Code | Listens on | Role |
|---|---|---|---|
| `nvidia-model-router.service` | `network/api.py` + `router/shared/` | 10100 (loopback + Tailscale) | Authenticated OpenAI-compatible API and web-search bridge |
| `nvidia-model-hub.service` | `network/hub.py` + `router/shared/` | 127.0.0.1:10101 | Private model hub: queue, switching, one worker at a time |
| model worker (one at a time) | `scripts/supervise_dense.py`, `scripts/serve_router_moe.py` | private port 10000 | The engine process for the selected entry; its own web UI is on this port |
| `nvidia-dsh.service` | `dsh/` | local port 3080 | DeepSeek Harness web client; lists the router models |

## Using the API

Base URL `http://127.0.0.1:10100/v1` (or the server's Tailscale address) with `Authorization: Bearer <key>`; the key is `data/local-api-key` and is never printed, committed or exported. `/v1/models` is the authoritative list; the model id picks model, quantization and engine together. Since November 26 the ids it lists are the names shared with the AMD server (`api_names` in `benchmarks/shared/models.json`). The registry id is in each entry's `route` field and is still accepted in requests.

- The text-only entry `hy4-flash-maya` exposes 131,072 tokens and runs with its soft memory cap at its hard limit (owner-approved).
- Chat Completions with streaming and tool calls; dense engines also expose legacy Completions.
- The first request to an unloaded model waits for the load (tens of seconds for most entries; DeepSeek prefill can take minutes, and `hy4-flash-maya` took 6.4-14.4 minutes through the router), so use long client timeouts. Streams receive keep-alive comments while waiting.
- `POST /router/select {"model": "<id>"}` preloads; `POST /router/unload {}` unloads an idle worker (refused while a reply or switch is active). `/health` shows in-flight and queued counts. All endpoints need the key.
- Admission: one active request, up to 8 waiting in FIFO order (up to 256 MiB of queued bodies, one hour wait); a full queue returns 429 with `Retry-After: 5`. Same-model concurrency is off because every engine runs one sequence.
- Responses web search: a request that declares a `web_search` tool goes through the shared search bridge, which lets the model run up to three searches against a local keyless SearXNG on 127.0.0.1:10001. Start it once with `python3 router/shared/search/start-search.py` (Docker Compose; settings under ignored `data/search/`).
- Since December 2026 the gateway, hub, queue and search bridge are the shared router in [`router/shared/`](../router/shared/README.md), identical on the AMD server. NVIDIA-specific parts (owned units, RAM budgets, latches, idle probe) are in `network/router_driver.py` and `network/worker_manager.py`; settings in `router/server.json`.
- Idle workers unload after 600 s (`config/inference-policy.json`). Unknown or retired ids return 404 and never start a worker.
- The router stops only its own systemd units; an unmanaged listener on port 10000 blocks loading instead of being killed. `data/GPU-LOCK`, if present, blocks load/unload for anyone but its owner.

## Guards

Every entry runs under the per-entry worker RAM budget in the registry (`worker_memory_gib`; 87.77 GiB soft / 89.77 GiB hard for nine text entries, and 89.77 GiB soft / 89.77 GiB hard for `hy4-flash-maya` as approved), with a 2 GiB host-available floor and GPU temperature and pressure/swap watches in `scripts/inference_swap_guard.py`. Policy background: [INFERENCE-SWAP-POLICY.md](../docs/INFERENCE-SWAP-POLICY.md).

## Desktop shortcuts and commands

- Shortcuts: **HyperQwen vLLM**, **SGLang**, **Strata** (pick Flash-Next or DeepSeek, then open Strata's web UI on port 10000), **Maya** (pick GLM or DeepSeek, same port), **DeepSeek Harness**. All go through the router. Icon sources: [assets/icons/README.md](../assets/icons/README.md).
- PATH commands: `llm-hyperqwen`, `llm-sglang`, `llm-strata`, `llm-maya` (accept `--model <id>`; Strata/Maya accept `--web`) and `dsh`.
- `scripts/start_model.sh qwen | qwen27b [hyperqwen|sglang] | glm | maya-deepseek | strata-deepseek | inkling | hy4 | hy4-maya | qwen4` loads an entry through the router.
- Native UI setting changes only affect the private generated run config; maintained settings live in the registry.

## Install and maintenance

```bash
python3 dsh/configure.py          # regenerate DSH's model list from the registry
python3 network/install.py        # install/refresh user services, commands and shortcuts
systemctl --user status nvidia-model-router nvidia-model-hub nvidia-dsh
python3 -m unittest discover -s tests -q
```

DSH uses `@deepseek-ai/dsh@0.3.0-rc.2` and a private Node.js 24.24.0. For a staged install, copy both `dsh/package*.json` files to a new directory. Verify the [official Node Linux x64 archive checksum](https://nodejs.org/dist/v24.24.0/SHASUMS256.txt) and unpack it under `node/` with the top directory stripped. Put its `node/bin` first on PATH for `npm ci --ignore-scripts` and `npm rebuild --offline node-pty koffi @deepseek-ai/dsh-subprocess-local`. Swap the complete directory into `runtimes/deepseek-harness/` with the launcher and pins. Preserve the previous runtime and back up `data/dsh` with the service stopped. DSH picks up a regenerated model list when `nvidia-dsh` restarts. The installer refuses to replace unrelated commands, shortcuts or services and does not touch Tailscale ACLs, SSH or firewall rules; user lingering keeps services running after logout. The router re-adopts its running worker after a restart.
