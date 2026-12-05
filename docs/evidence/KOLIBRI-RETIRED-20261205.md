# Kolibri 1.1 router entry retired — December 5, 2026

At the owner's request ("retire Kolibri 1.1 and Ripple-65B from both server") `kolibri-llamacpp` (Kolibri 1.1 Q5_K_M on the pinned llama.cpp pull-request 32891 build) was retired. Ripple-65B ran only on the AMD server and was retired there in the same change. The route was not loaded at the time.

## What changed

- Registry entry, pinned runtime manifest (`config/kolibri-llamacpp-runtime.json`), its preset checker (`scripts/kolibri_llamacpp_runtime.py`) and the shared llama.cpp worker (`scripts/llamacpp_worker.py`, no other route used it) removed, with the branches for them in `start_model.sh`, `serve_router_moe.py`, the swap guard, the worker manager, the daily-update config and the benchmark helpers. No entry runs on llama.cpp any more.
- Saved web-client selections of `kolibri-llamacpp` move to `qwen27b-hyperqwen`. The router answers `model_not_found` for the route id and the shared API name (`tests/test_kolibri_retired.py`).
- `benchmarks/shared/` (byte-identical on both servers): `kolibri-1.1-llamacpp` dropped from `api_names`, the Kolibri 1.1 model entry and the AMD-only `ripple-65b-vllm` extra removed; six shared models. `check_shared.py` passes on both servers.
- Unit tests: the same failures as on `main` (no new ones).

## API check

Afterwards the hub and router were restarted: `/v1/models` lists the ten remaining names and none of the retired ones, and `kolibri-1.1-llamacpp`, `kolibri-llamacpp` and `ripple-65b-vllm` get `model_not_found` (HTTP 404). The validation test (`scripts/daily_engine_update.py --smoke-current inkling-strata`) was held: after the restart the router reported `deepseek-maya` as active although its worker had stopped and both GPUs were at 1 MiB, so the test's idle-and-unloaded precondition failed. At the owner's word ("fix them") the stale state was cleared with the owned unload (`POST /router/unload`); the test then **passed** on `inkling-strata`: one strict DSH read-tool round trip, prompt read 2,146.6 tok/s, first token 3.32 s, decode 65.7 tok/s, owned unload, both GPUs back at 1 MiB.

## Weights and build

Deleted at the owner's request (card "Delete all of it", then "go go go", December 5): the Q5_K_M GGUF (`models/engine-tests/kolibri-1.1-gguf`, 50 GiB on sharedSATA2) and the PR 32891 build (`runtimes/llamacpp-manual/kolibri-pr32891-5f4d222-20261124`, 873 MiB). Free space on sharedSATA2 516 → 566 GiB. Before that: the Q5_K_M GGUF (`models/engine-tests/kolibri-1.1-gguf`, on sharedSATA2, 50 GiB on disk) and the PR 32891 build (`runtimes/llamacpp-manual/`, 873 MiB) stay as unused files until the owner decides.
