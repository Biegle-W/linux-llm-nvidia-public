# Native setup

> The dependency and build steps below still apply. The sections from
> "Requested large-model setup" onward describe the October 26-28, 2026 setup
> unless they say otherwise. For the live models, contexts, versions and guards
> read [CURRENT-STATE.md](CURRENT-STATE.md) and the
> [connection and service handoff](../network/README.md).

The original installation used llama.cpp at commit
`caa8191df159f764fb0160e3d2fc6be008948aee`, built for Ampere CUDA architecture 86. No entry runs on llama.cpp since `inkling-llamacpp` (Nov 24) and `kolibri-llamacpp` (Dec 5) were retired; Inkling 2 Mini now runs on Strata (`inkling-strata`).
The small Qwen2.5 installation-test model and its dedicated launcher were removed
at the user's request after the initial smoke checks. Historical test evidence
remains in ignored `data/` and `logs/`.

## Dependencies and build

On Ubuntu, install these packages:

```bash
sudo apt-get install -y --no-install-recommends gh cmake ninja-build \
  python3-venv libcurl4-openssl-dev nvidia-cuda-toolkit gcc-13 g++-13
./scripts/build_native_llama.sh
```

GCC 13 is selected explicitly for the distribution's CUDA 12.4 toolkit.
The driver-reported CUDA version is its compatibility ceiling; it is not the
installed toolkit version. This build uses layer splitting without NCCL.

The initial setup does not enable compute unlock, install a P2P driver, change
boot arguments, mount model storage, or configure remote access. Follow the
migration handoff after retaining a stock baseline. The user controls reboots.
Raw local inventory, hashes, build logs and smoke-test results belong in ignored
`data/` and `logs/`.

## Requested large-model setup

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

After setup finishes, start a configured model with one of:

```bash
./scripts/start_model.sh qwen
./scripts/start_model.sh inkling
./scripts/start_model.sh hy4
./scripts/start_model.sh hy4-maya
./scripts/start_model.sh glm
./scripts/start_model.sh strata-deepseek
./scripts/start_model.sh maya-deepseek
```

Each uses the same authenticated localhost port 10000 and the key from
`data/local-api-key`. The launcher refuses a second worker while that port is
occupied or while the setup queue is active. Stop Qwen with
`runtimes/bin/strata launch --stop --preset qwen-flash-next`. Stop Strata DeepSeek
with `runtimes/bin/strata runtime stop --profile deepseek-maya-s`.
Stop a foreground Maya server with Ctrl+C.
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
Start it with `./scripts/start_model.sh qwen27b`; stop it with
`systemctl --user stop llm-test-qwen27b`. Use `./scripts/start_model.sh qwen27b sglang`
for the deployed pinned SGLang TP2/MTP3 W4A8 profile (32K when deployed, now 57,344). Its runtime and
version pins are in config/sglang-runtime.json; see [SGLANG-DEPLOYMENT-20261028.md](evidence/SGLANG-DEPLOYMENT-20261028.md). The slower IQ4_XS llama.cpp
profile and its dedicated weights have been removed. Only one engine runs at a time. All use authenticated
port 10000; all model weights and active MTP weights remain in VRAM.

## Managed router and desktop clients

The [router deployment](evidence/ROUTER-DEPLOYMENT-20261027.md) adds on-demand model/engine
selection on authenticated port 10100 over loopback and Tailscale. Worker port
10000 remains private. Use the new Desktop engine entries for safe switching;
Strata/Maya open their own native web pages and DSH remains separate. GLM expert
RAM was capped at 32 GiB inside its managed production budget at that time; earlier GLM
speeds retain their original uncapped allocation. Every entry now runs under
87.77 GiB soft / 89.77 GiB hard worker RAM. See the
[connection and service handoff](../network/README.md).

## Current model storage policy

[Reserve NVMe for SSD-streaming models](STORAGE-POLICY.md). Dense Qwen27B and
preserved dense trial checkpoints now live on SATA through the existing
`models/engine-tests` alias. Engines and virtual environments stay on Linux ext4.

Current MoE cache budgets and vision lifecycle are described in the
[October 27 optimization](evidence/MOE-OPTIMIZATION-20261027.md); earlier cache caps above
remain historical. All maintained MoE start commands now select through the
router for the qualified bounded worker budget.

The installed Maya Python server includes
[`maya-lazy-cpu-vision.patch`](../scripts/patches/maya-lazy-cpu-vision.patch).
When recreating that runtime, apply the patch once from the repository
root with `patch -p1 -d runtimes/project-maya < scripts/patches/maya-lazy-cpu-vision.patch`.
The two vision regression tests require the local runtime; the public reference
checkout skips them until that runtime is installed.
