# Shared model router (AMD and NVIDIA servers)

Since December 2026 both servers route requests through the same code. This folder is
byte-identical in `linux-llm-amd` and `linux-llm-nvidia`; `MANIFEST.json` records its hashes and
`tests/test_shared_manifest.py` fails if a copy drifts. Change it in one repository, copy the whole
folder to the other, then run `python3 router/shared/tests/test_shared_manifest.py --update` in both.

## How a request flows

```
client --key--> gateway (LAN/Tailscale)  -->  hub (127.0.0.1)  -->  one model worker
                shared_gateway.py              shared_hub.py          started by the server's driver
                + Responses web search         + FIFO queue, latches
```

| | AMD | NVIDIA |
|---|---|---|
| API gateway | `network/gateway.py`, port 10000 | `network/api.py`, port 10100 |
| Hub | `dsh/model_hub.py`, 127.0.0.1:30100 | `network/hub.py`, 127.0.0.1:10101 |
| Driver | `dsh/router_driver.py` (guarded launchers, 5 backend routers) | `network/router_driver.py` (two owned systemd units) |
| Settings | `router/server.json` | `router/server.json` |

## What the shared part does

- **Names.** `/v1/models` lists the shared API names from `benchmarks/shared/models.json`; each entry
  carries its internal id in `route`. Requests may use the shared name, the internal id or a legacy
  alias, and replies carry the name the client sent.
- **Endpoints.** `GET /health`, `GET /v1/models`, `GET /v1/models/{id}`, `POST /v1/chat/completions`,
  `/v1/completions`, `/v1/responses`, plus `POST /router/select {"model": ...}` (preload; also clears a
  safety-guard latch) and `POST /router/unload {}` (stops an idle worker; 409 while busy). All need the key.
- **Admission.** One active model. Requests queue in FIFO order, bounded by count and bytes, with a wait
  timeout; a full queue answers 429 with `Retry-After: 5`. A queued model switch is never starved by
  later requests for the active model. Idle unload and `/router/unload` never overtake queued work.
- **Safety latches.** If a guard stopped a model (`guard-stops/<route>.json`), the hub will not reload it
  on an ordinary request; `/router/select` clears the latch (not while the GPUs are reserved).
- **Streaming.** Keep-alive comments while a model loads; errors after the headers travel as SSE error
  events with the original status and code; credentials and private paths are redacted.
- **Web search.** Responses requests that declare a `web_search` tool use `shared_web_search.py`: the
  model chooses up to three queries, results come from a local keyless SearXNG on 127.0.0.1:10001
  (`search/start-search.py`, Docker Compose), client function tools keep working, and follow-up turns
  can use `previous_response_id`.

## What stays per server (`router/server.json` and the driver)

Ports, the private access file, allowed networks, whether the loopback hub needs the key (AMD: no,
local benchmark scripts call it directly; NVIDIA: yes), queue sizes and timeouts, the idle timeout,
the search data folder, and everything about starting, stopping and guarding models: launchers,
RAM/VRAM/swap/thermal guards, per-entry RAM budgets (NVIDIA) or the single free-RAM floor (AMD),
GPU reservations and idle detection.

## Tests

`python3 -m unittest discover -s router/shared/tests -t router/shared/tests` (CPU only). Each repository
also runs them through its own suite (`hardware/test_shared_router.py`, `tests/test_shared_router.py`).
