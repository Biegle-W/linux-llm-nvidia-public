# Compare a local run with the published benchmarks

[Results](../README.md) · [First model](LOCAL-SETUP.md) · [Full data](WEBSITE-SUMMARY.md)

| Question | Measurement | How to read it |
|---|---|---|
| How long will I wait? | Time to first token (TTFT) | Lower is better. Record cold model loading separately. |
| How quickly does the model read? | Native prefill tokens/s | Compare similar input lengths and prompt cache hits. |
| How quickly does it write? | Native decode tokens/s | Compare the same generation settings and answer length. |
| Does it answer correctly? | [Rank tier](../benchmarks/shared/rank/README.md) | Strict correct out of 45, with a 30-item core. |
| Can it use tools reliably? | [Tool-use test](QUALITY-FAST-TEST-PLAN.md) | Half single-turn accuracy, half multi-turn episode success. |

## Work through one result

Inkling processed 6,965 prompt tokens with zero prompt cache hits and generated 64 tokens on December 14. The client waited 3.32 seconds for its first meaningful output. Dividing 6,965 by the rounded wait gives about 2,098 tokens/s. This includes request overhead. The engine measured **2,136.7 tokens/s** for prefill alone. Similarly, client streaming measured 67.7 tokens/s versus 65.5 in the engine. Compare like columns in the [detailed tables](WEBSITE-SUMMARY.md#speed-standard-short-tool-call-check). Token buffering and rounding affect the client calculation.

## Record your own run

1. Save the checkout revision, driver, GPU order, engine build, quantization, checkpoint digest, context, drafting and storage. Start with the worker idle. Record startup time separately.
2. For a short DSH check, have the model request a file read, supply the result and verify the exact follow-up. Time the first response. Record prompt, cached and generated token counts. An ordinary chat request checks connectivity only.
3. Note free VRAM on each card, peak RAM, swap and disk reads during generation. Release the worker you started. Keep the first valid run, label repeats and state when filesystem cache history is unknown.
4. For quality, use the [frozen order and scoring instructions](../benchmarks/shared/rank/README.md#run-one-route). The checkout includes the runner, grader and IDs. The benchmark text, gold answers and matching item manifest must be supplied separately. Verify their hashes and the sandbox before grading generated code. A different prompt set is a separate experiment.

For an existing installation with DSH and the reference guards ready, run a single validation from the checkout root after the [preflight](LOCAL-SETUP.md#4-optional-guarded-router). Use the internal profile ID here.

```bash
python3 -B scripts/visible_terminal.py run --title "Inkling DSH check" -- /usr/bin/python3 -B "$PWD/scripts/daily_engine_update.py" --smoke-current inkling-strata
```

The following conventions keep the published tables consistent. Include each model, quantization and engine combination once.

## Categories, in order

1. **VRAM-only models**: all execution weights, including any active draft model,
   stay in GPU memory during inference. Loading from SATA does not change this
   classification. Ordinary host loading buffers and control work are allowed.
2. **MoE models with CPU RAM offload**: expert/model weights outside VRAM remain
   resident in host RAM during inference; SSD is only the checkpoint/load source.
   State whether CPU executes experts or RAM supplies weights to GPU kernels when
   known. A startup/load test alone does not establish RAM residency.
3. **MoE models with SSD streaming**: the engine reads model/expert weights from
   SSD during inference. GPU and CPU RAM caches do not move this profile into the
   RAM-offload category. Classify the selected setting, rather than the model name
   or engine brand alone.

Show all three categories, including a clear "None currently kept" for an empty
category. An unverified future profile must be marked unclassified pending
runtime evidence, rather than assigned by guesswork.

## Required table layout

| Model / quant | Engine | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Context limit (tokens) | Storage size (GB) | Storage location |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |

Use these six metric/location columns in exactly this order. Identify the engine
or fork explicitly and retain the quantization. Report the measured prefill phase
separately from end-to-end first-output latency. State whether decode is native
engine timing or observed client stream throughput, with the same definition
across comparable rows. Use "Not measured" for missing values.

State benchmark date, hardware, input/output lengths, repetitions and aggregation,
cache warmth, and whether model loading is included. The context limit column is
the kept configured total window; distinguish it from tested input length and
full-window retrieval/quality qualification. Preserve raw and superseded results.

Storage size uses decimal GB and must state its scope: the current reference
counts base checkpoint GGUF/safetensors weights. Identify separate auxiliary
packs, draft assets, caches and duplicate trial files if reporting their extra
space; do not silently include them in one row and exclude them in another.
Shared checkpoints have the same size on each engine row but count only once in
physical-storage totals. Storage location must identify both the actual drive
and folder. In local chat, provide the resolved path or a clickable path with the
mount mapping. In public exports, use sanitized relative paths plus drive type
and the shared-weight relationship; keep live user/mount details private.

## Required resource-guard table

Standing reporting instruction, November 1: every future benchmark result list must include each reported profile's RAM, VRAM and swap guards alongside its performance results. Keep the existing performance columns in order and add a companion guard table keyed by profile/model and engine. Include it in chat summaries, saved reports and machine-readable benchmark evidence. Do not rerun models merely to document configured guards.

| Model / quant | Engine | RAM guards | VRAM guards | Swap guards |
| --- | --- | --- | --- | --- |

RAM guards: worker soft/high and hard/max limits in GiB, plus the minimum host MemAvailable reserve. State explicitly when a worker limit is unlimited. Include loading/inference memory-pressure thresholds and their sustained-sample rules where enforced; distinguish cgroup PSI from host-available RAM.

VRAM guards: minimum free MiB on each GPU, any model-specific exception, and consecutive-sample stop rule. Report startup admission requirements separately from the active/readiness floor if they differ. Use the current deployed policy (256 MiB per card for dense entries, `GPU_FREE_MIB` in `scripts/inference_swap_guard.py`); do not substitute another engine's default.

Swap guards: worker occupancy cap (including explicitly unlimited), maximum write MiB/s and combined read+write MiB/s, averaging window, and sustained-violation rule. Unlimited occupancy does not mean unlimited swap I/O. Note any different loading/inference/idle enforcement rather than implying one threshold applies in every phase.

Read effective guard values from the selected configuration, kernel cgroup settings and supervisor policy used for the observation. Keep configured limits separate from measured RAM/VRAM/swap consumption. If usage peaks or transient minima were not measured, say so; never invent them from the limits or call a readiness snapshot a full-run peak. Record guard-triggered failures with the actual trigger and threshold, without presenting the run as a qualified operating benchmark. Historical runs retain the guard policy that applied when measured.

## Current classification

- VRAM-only: shared Qwen3.8-27B AutoRound INT4/INT8 on HyperQwen/vLLM and SGLang, and Inkling SQ-10 load from SATA.
- GPU and host RAM — Qwen4 Strata loads from SATA.
- SSD streaming — Flash-Next IQ3_XXS, GLM Maya-S24 and Hy4 Strata use NVMe.

The [November 5 all-models rerun](evidence/ALL-MODELS-RERUN-20261105.md) is a full
result table in this format; current numbers are in [CURRENT-STATE.md](CURRENT-STATE.md). The [storage policy](STORAGE-POLICY.md) reserves NVMe for
SSD-streaming models and puts GPU/RAM-resident checkpoints on SATA. New results
must update both repositories while preserving dated benchmark evidence.

## Repeating exact prompts with persistent conversation KV

A fresh process may still restore a saved conversation prefix from disk. Reusing exact fixtures therefore requires checking native cached-token counts, not just restarting the worker. Reject cached-prefill attempts. For an uncached repeat, preserve and temporarily isolate only the conversation-KV snapshots while workers are idle, retain expert-cache settings and exact prompts, then restore the snapshots byte-for-byte after owned-worker cleanup. Preserve rejected attempts separately. The October 29 SSD-policy report records this correction; it does not turn a rejected cached response into a speed result.

## Short actual-tool observations

The current default measures prefill, TTFT and decode during the same short actual DSH read call and then unloads. Report token/cache counts and parser buffering explicitly. This differs from historical controlled uncached repeat suites below: no extra replay or cache-isolation suite is implied. [November 1 evidence](evidence/SHORT-TOOL-BENCHMARKS-20261101.md).

## Future model test sequence

Use the [future model short harness test plan](FUTURE-MODEL-TEST-PLAN.md): guarded load, short actual tool/result round trip with request-scoped metrics, owned unload and verified resource release, then switch to the next requested profile. Include both performance and resource-guard tables.
