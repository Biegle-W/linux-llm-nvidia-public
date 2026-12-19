# Future model short harness test plan

Standing default, November 2, 2026. Apply to each newly requested model/quant/engine profile. This plan does not itself launch or replay existing models.

## Candidates queued December 19, 2026

Both candidates became router entries on December 19, 2026 at the owner's request: `glimmer-1.5-llamacpp` and `mistral-5-nano-maya` ([entry record](evidence/GLIMMER-NANO-ENTRIES-20261219.md)). The table and trial results below are kept as the record of how they were evaluated. Check the physical mounts and classify inference access before downloading weights. Keep existing routes and weights intact.

| Candidate | First configuration to evaluate | What to verify |
|---|---|---|
| [Meta Muse Glimmer 1.5 30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) (dense, Apache 2.0) | llama.cpp CUDA 13 for sm_86, build b13489 or later, [Unsloth UD-Q4_K_XL](https://huggingface.co/unsloth/Muse-Glimmer-1.5-30B-GGUF) (15.69 GB), text only, 65,536 tokens, one slot, FP16 KV, `--split-mode layer`, resident weights on SATA | Measure headroom on the 12 and 10 GB cards with host staging. Establish a plain baseline before adding the 1.88 GB DFlash 2 drafter, which aborts under tensor split ([llama.cpp #28777](https://github.com/ggml-org/llama.cpp/issues/28777)). Check tool parsing and follow-up while the upstream tool-call fix is unmerged ([#35191](https://github.com/ggml-org/llama.cpp/pull/35191)). Qualify the 1.66 GB vision projector and any larger context separately. |
| [Mistral 5 Nano (NemoChonk-Nano-95B-A7B-Preview)](https://github.com/mw00/project-maya/releases/tag/v1.2.31) (MoE, 95.2B total, 6.7B active, Mistral 5 Ecosystem Open-Weight License) | Separate `maya-nemochonk` engine from Maya 1.2.31, Maya-L pack (60.0 GB, 72–80 GB total memory recommended), 32,768 tokens, native MTP | Verify operation without P2P (host fallback since 1.2.30), expert placement, active drafting, memory pressure against the RAM guard and tool formatting. Fall back to Maya-M (45.9 GB) or Maya-S (38.6 GB) if Maya-L exceeds resource limits. Classify resident or streamed access before choosing SATA or NVMe. The 3.34 GB vision file is separate. |

### Trial results — December 19, 2026

Both candidates were downloaded and tried the same day at the owner's request. Each loaded on the two cards and passed one real DSH read-tool round trip with zero cached prompt tokens. Both ran outside the router as unregistered trials, at reasoning effort `low`, and each row is a single observation.

| Model / quant | Engine | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Context limit (tokens) | Storage size (GB) | Storage location |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| Muse Glimmer 1.5 30B UD-Q4_K_XL, no drafter | llama.cpp b13518 | 2,311.1 | 2.85 | 43.6 | 65,536 | 15.69 | SATA |
| Same, DFlash 2 drafter, draft length 8 | llama.cpp b13518 | 1,851.1 | 3.54 | 207.8 | 65,536 | 15.69 + 1.88 | SATA |
| Mistral 5 Nano Maya-L (MXFP4), built-in MTP | `maya-nemochonk`, Maya 1.2.31 | 907.5 | 6.60 | 53.0 | 32,768 | 59.96 | SATA |

- **Glimmer:** fits entirely on the cards with 3.1 and 2.0 GB free without the drafter. DFlash 2 works under layer split, and tool calls parse on the release build without the unmerged fix. The 207.8 tok/s is on a short, predictable tool call; a free-text coding answer ran at 158.7 tok/s.
- **Nano:** Maya-L fits, so the smaller packs were not needed. The owner decided on December 19 not to test Maya-M or Maya-S. The engine kept 2,647 experts in VRAM and 11,689 in RAM with none streamed from SSD, and it ran without P2P. Memory peaked at 82.0 GiB against the 87.77 GiB soft cap, and the 3080 had 0.3 GB free.
- **Still open:** higher reasoning efforts, larger contexts and pictures. Both routes have since run under the router's resource guard and through the quality tests.

Use the short validation below for each requested trial. Keep quality rankings and full-window runs separate and on request. Obtain owner approval before adding any production entry.

## Sequence

1. Record model, quantization, engine/version, selected configuration, hardware, checkpoint size/location and intended context. Verify the current-boot transport proof (qualified P2P or explicitly disabled-P2P host staging), resource guards, telemetry and available capacity. Inspect active requests, workers, reservations and locks; defer to independent work. Preserve configuration preimages before candidate changes.
2. Select one profile through the normal guarded router/API path. Record worker ownership and invocation, loading/readiness outcome, advertised context and native KV backing when available. Loading is excluded from inference speed measurements.
3. Run one short real tool-call round trip through the supported client harness (DSH for maintained profiles). Use a harmless local read fixture with a known marker. Require a parsed tool name and valid arguments, actual harness execution, the matching tool-call ID/result, and a correct short follow-up that uses the result. Save request-scoped evidence; a model merely printing a tool call is insufficient. Exercise streaming tool arguments where that is the normal supported path.
4. During the first tool-call generation, capture input/output token counts including tool arguments, cached/reused tokens, native prefill/decode timings and client timestamps. Report prefill tok/s, time to first generated token and decode tok/s. Account for parser/SSE buffering. Exclude loading and the follow-up answer. Do not derive token rates from chunk counts or total round-trip duration. If instrumentation is incomplete, mark the metric unavailable and repair measurement before claiming a benchmark.
5. Monitor RAM, per-GPU VRAM, swap occupancy/I/O, pressure, temperature and telemetry throughout the short run. Preserve every enforced guard. Record sampled usage separately from guard thresholds, including sampling interval and coverage. A short run is not sustained-swap or full-context qualification.
6. Unload only the worker owned by this test through the normal lifecycle. Confirm the matching invocation stopped and GPU allocations were released against baseline; record unload duration/result. Preserve router/API/client services and unrelated work. If ownership changes or release cannot be established, stop the sequence and investigate without force cleanup.
7. Only after unload/release passes, select the next requested profile and repeat. Log the source/destination profile and switch outcome. After the last profile, leave the test-owned worker unloaded; do not preload a fallback.

## Acceptance and failures

Pass requires guarded readiness, a valid actual tool/result/follow-up round trip, no guard violation, and verified owned unload/resource release. Record tool success, load/unload outcomes, total tool duration and measurement method independently of speed metrics. Retain failed attempts and exact triggers/thresholds; a guard-stopped run is not a qualified operating benchmark. Do not silently retry for a better number. Missing timing does not invalidate a proven tool round trip but leaves benchmark reporting incomplete.

Default scope is one short observation per requested profile. Full-context retrieval, sustained stress, repeated reloads, repeated speed suites and timed idle-unload validation require a separate request. Configured context must not be described as tested full-window capacity.

## Required report

Use the categories and definitions in [benchmark reporting conventions](BENCHMARK-REPORTING.md). Preserve historical benchmark attribution and identify the date, hardware, exact tested token lengths, cache reuse and single-observation status.

| Model / quant | Engine | Prefill (tok/s) | Time to first token (s) | Decode (tok/s) | Context limit (tokens) | Storage size (GB) | Storage location |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |

Add this companion table for every reported profile in chat, saved reports and machine-readable evidence:

| Model / quant | Engine | RAM guards | VRAM guards | Swap guards |
| --- | --- | --- | --- | --- |

- RAM: effective worker soft/high and hard/max GiB, host available-memory reserve, loading/inference PSI thresholds and consecutive-sample stop rules; explicitly label unlimited limits.
- VRAM: each GPU's active free-memory floor, model-specific exceptions, sample/hysteresis rules, and separate startup admission requirements. Distinguish native cache allocation reserves from enforced free-memory stop floors.
- Swap: occupancy cap (including unlimited), write and combined read+write MiB/s limits, averaging window, violation rule and phase-specific enforcement.

Read effective deployed policy and kernel cgroup values used by that run. Never substitute defaults for profile exceptions. Report observed RAM/swap peaks and VRAM minima separately, or explicitly say not measured; sampled extrema are not guaranteed absolute peaks. Historical rows retain the guards applied at measurement time. Do not rerun models merely to add guard documentation.

Keep raw evidence and selected-setting records, update maintained documentation, and review public exports for private paths, credentials and session material before publishing.
