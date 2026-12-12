# Local setup and operating checks

Start with the [live routes and limits](CURRENT-STATE.md), [network configuration](../network/README.md) and [storage policy](STORAGE-POLICY.md). The public checkout is a reference. Installed runtimes, credentials and model weights stay on the private host.

## Before starting a worker

1. Run `gpu-unlock-health status --brief` and require `VERIFIED`. Follow the [reboot and unlock runbook](REBOOT-AND-GPU-UNLOCK-RUNBOOK.md) if verification fails.
2. Check `data/GPU-LOCK` and the authenticated router health endpoint. Respect any existing reservation or active session.
3. Use the OpenAI-compatible endpoint on port 10100 or select a route with the desktop launcher or `scripts/start_model.sh`. The worker on port 10000 is private. The router manages switching and unloads idle workers after 600 seconds.
4. After a test, unload only the worker you own through the router and confirm that it is idle.

For engine builds and validation, follow the [hands-on update runbook](ENGINE-UPDATE-RUNBOOK.md). The llama.cpp builder and the separate Maya lazy-vision patch have been retired. The Maya builder preserves the installed vision runtime during staging. The vision regression tests require that local runtime.

## Historical setup, October 2026

The initial llama.cpp installation used commit `caa8191df159f764fb0160e3d2fc6be008948aee`, Ampere architecture 86, GCC 13 and CUDA 12.4. The last llama.cpp route retired on December 5. These early measurements and storage layouts are historical.

The current [registry](MAINTAINED-PROFILES.md) selects one setting per model, weight quantization and engine. `config/maintained-profiles.json` is the maintained registry; old benchmark snapshots are evidence rather than extra deployment presets.

The October 26 setup queue completed all four initial API checks and left Qwen
as the default. DeepSeek then used one shared Maya-S weight set with separate
engine indexes; both DeepSeek entries now share the Unsloth UD-IQ1_S set
(233 GB). Read the actual stage and individual API-check results:

```bash
python3 data/show-setup-status.py
cat data/model-setup-state.json
```

| Engine | Model | Pack selected on October 26 | Approximate download |
| --- | --- | --- | ---: |
| Strata | Qwen3.8-Flash-Next | ISTA-DASLab IQ3_XXS, MTP and CPU vision | 82 GB |
| Maya | GLM-5.3-Flash | Maya-S24 | 95 GB plus vision |
| Strata and Maya | DeepSeek-V4.1-Flash-1017 | Shared Maya-S | 339 GB plus drafter and vision, downloaded once |

Strata's small index points directly to Maya's existing GGUFs, drafter and vision
files. Maya keeps its own index. The separate 256.82 GB IST-DAS set was removed
after Strata passed streaming, authentication, arithmetic, JSON and conversation
checks on Maya-S. Its verified hashes and retired settings are retained privately
in `data/retired-strata-ista-20261026/`.

Both DeepSeek configurations stream experts from SSD because the full expert
banks exceed this machine's RAM.
The distribution driver remains installed. Compute unlock is now verified on
both cards; P2P is not enabled. See the
[unlock setup](evidence/UNLOCK-SETUP-20261026.md).

On October 27 Strata DeepSeek allocated 64K and passed 58,969-token retrieval; see the
[context expansion](evidence/DEEPSEEK-STRATA-CONTEXT-20261027.md). Current allocations are
131,072 for Flash-Next/Strata, 65,536 for GLM/Maya and 32,768 for both DeepSeek
entries. Short API smoke checks do not
validate those full input lengths or
establish sustained performance, output quality, image handling or tool use.
The shared Strata DeepSeek profile currently disables drafting and vision;
their file formats being recognized does not establish those features work.

## Speed measurements

[The October 26 benchmark](evidence/BENCHMARK-20261026.md) records three short and three
longer requests per model/engine, with 128-token outputs and an 8K context
allocation. DeepSeek used the same Maya-S weights and matched requested settings
on Strata and Maya. Temporary benchmark configs left the installed profiles
unchanged, and Qwen was restored afterward. Raw timing events and resource samples
are retained under ignored `data/benchmarks/`.

[The unlocked-versus-stock comparison](evidence/BENCHMARK-UNLOCK-20261026.md) records the
repeated protocol after successful per-card unlock and correctness checks.

[CUDA engine qualification](evidence/ENGINE-TESTS-20261026.md) records mixed-card
compatibility failures, HyperQwen CPU-offload timings, and the memory-pressure
incident. Run future experimental workers through `scripts/run_bounded_test.sh`
to give them a separate process group and a hard host-memory limit.

Dense-model deployments default to GPU-resident weights. Generic RAM weight
offload is excluded; only a community fork with documented performance
optimizations relevant to this hardware is eligible for an offload evaluation.
The historical HyperQwen CPU-offload measurement is not an approved deployment
profile under this policy. Existing MoE expert streaming is a separate case.

[The dense Qwen3.8-27B profile](evidence/DENSE-ENGINE-OPTIMIZATION-20261027.md) defaults to
HyperQwen/patched vLLM TP2 with MTP3, INT4 KV and BF16 recurrent state. It was
first deployed with a 32K allocation (now 86,016). It passed 29,496-token retrieval and measured 155 code / 108 prose tok/s.
The SGLang profile uses the same checkpoint. See [its original deployment](evidence/SGLANG-DEPLOYMENT-20261028.md) and the [current runtime pins](../config/sglang-runtime.json).

The [router deployment](evidence/ROUTER-DEPLOYMENT-20261027.md) and [October 27 optimization](evidence/MOE-OPTIMIZATION-20261027.md) document the original worker limits and cache budgets. Current limits, including the Hy4 Maya exception, are in [CURRENT-STATE.md](CURRENT-STATE.md).
