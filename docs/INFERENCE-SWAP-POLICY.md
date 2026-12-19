# Inference swap and memory-pressure policy

These rates are **guard stop thresholds**, not bandwidth throttles. They do not
force Linux to use more swap or change the host swap-file capacity. Raising them
permits a run to continue where it would otherwise be stopped; it does not
accelerate inference that remains below the thresholds. Worker swap occupancy
settings and host swappiness 60 remain unchanged.

## Current values

These are the values in `scripts/inference_swap_guard.py` and
`config/maintained-profiles.json`. The dated sections below are history and
keep the wording and numbers of their day.

- Swap limits of 128 MiB/s writes and 160 MiB/s combined over a 30-second window
  apply to the five profiles in `SSD_STREAMING_PROFILES`:
  `deepseek-v4.1-flash-maya`, `deepseek-v4.1-flash-strata`, `flash-next-strata`, `glm-maya`
  and `hy4-flash-strata`. Every other
  profile (dense text, `inkling-strata`, `qwen4-35b-strata`, `glimmer-1.5-llamacpp`, `mistral-5-nano-maya`, ComfyUI, Tela) gets 1 MiB/s writes and
  8 MiB/s combined.
- The full-memory-pressure limit is 15% for both DeepSeek 1214 routes and `flash-next-strata` and 10% for every other profile. Three samples
  over the limit stop the worker.
- The GPU free-memory floor is 256 MiB per card (`GPU_FREE_MIB`). It is enforced for both DeepSeek 1214 routes, `hy4-flash-strata`, `inkling-strata`, `qwen4-35b-strata`, `glimmer-1.5-llamacpp` and `mistral-5-nano-maya`.
- `glimmer-1.5-llamacpp` also stops after three samples above 15% full-memory pressure while loading, and when its log does not show the configured context and the DFlash 2 drafter with at least 4 GiB placed on each card.
- `mistral-5-nano-maya` keeps the strict 1 / 8 MiB/s swap limits. Its supervisor drops the worker's page cache of the mapped 60 GB pack every two seconds once it exceeds 2 GiB (`memory.reclaim` with `swappiness=0`, so file pages only and never swap). The engine copies the pack into VRAM and about 42 GiB of host RAM and does not read the file again; left in place, the cache filled host RAM and the kernel swapped worker pages, which stopped the first quality run on December 19 ([entry record](evidence/GLIMMER-NANO-ENTRIES-20261219.md)). A failed release counts as lost telemetry and stops the worker after three samples.
- All eleven text profiles (plus ComfyUI and Tela) run under 87.77 GiB soft /
  89.77 GiB hard worker RAM with a 2 GiB host-available floor. Dense workers are no longer uncapped.
- All supervisor guard stops (swap, PSI, host RAM, temperature, VRAM floor,
  transport, context capacity, telemetry loss) write a per-profile safety latch
  in `data/router/guard-stops/<profile>.json`.


## Targeted memory-pressure allowance — October 29

Qwen/Strata and DeepSeek/Maya now use 15% full-memory-pressure thresholds, up from 10%, with the same 30-second active window and three-sample stop rule. All other profiles retain 10%. The 128/160 MiB/s SSD swap limits and every independent RAM/VRAM/thermal/telemetry guard remain unchanged, as do contexts, weights, precision, runtime pins, expert caches, swappiness 60, concurrency 1 and idle 600 seconds. Both profiles completed a warmup and three valid 128-output measured requests without a guard violation. See [bounded two-profile screen](evidence/BENCHMARK-PRESSURE-GUARD-64GB-20261029.md).


## October 29 SSD-streaming limits

Four SSD-streaming profiles now use bounded swap limits of 128 MiB/s writes and 160 MiB/s combined over 30 seconds. Dense and unknown profiles retain 1/8 MiB/s. All other resource guards, contexts, expert-cache settings, precision choices, runtime pins and model settings are unchanged. The explicit allowlist is `flash-next-strata`, `glm-maya`, `deepseek-strata`, `deepseek-maya`; new/unknown profiles receive conservative defaults. The daily updater preserves the same scope. See [matched 64GB screen](evidence/BENCHMARK-SSD-SWAP-64GB-20261029.md). These are runtime I/O limits, not SSD-endurance budgets.

The user explicitly approved unlimited worker swap occupancy with active churn
protection on October 27. Loading and parked pages are allowed; normal workers
use `MemorySwapMax=infinity`, whose kernel readback is `memory.swap.max=max`.
The host swap file is not enlarged. Selected MoE RAM soft/hard limits, uncapped guarded dense RAM, and the user-approved 2 GiB
host-available floor across all six profiles, temperature guards and GPU placement/reserves remain.
No global swapoff or swappiness change is part of this policy. The latest user
direction supersedes an earlier separate VM10 experiment approval: keep host
swappiness at 60; that experiment never ran. The observed host
swappiness is the Linux default 60; occupancy alone does not measure swap I/O.
The former 1 GiB cap remains historical benchmark attribution, not current policy.

`scripts/inference_swap_guard.py` reads the owned cgroup's cumulative `pswpin` and
`pswpout` page counters and full-memory pressure. It distinguishes loading,
warm-up, idle and actual inference using native busy state or dense running-request
gauges. Benchmark warm-up is explicitly marked. After a continuous 30-second
inference window, more than **128 MiB/s swap writes** or **160 MiB/s combined swap
I/O** stops an allowlisted SSD worker; dense/unknown profiles retain **1/8 MiB/s**. Full-memory pressure above the selected limit (15% for Qwen/Strata and DeepSeek/Maya; 10% for all others) for three samples
after that active window also stops it. Missing telemetry and counter continuity
fail closed after the documented checks. Short requests may have no complete
30-second window; that is not a sustained-churn qualification.

Violations latch per profile. Automatic generation does not repeatedly reload a
stopped worker; an explicit model selection clears its latch, subject to normal
locks/admission. Only the configured owned worker is stopped. Router, DSH,
unrelated applications and other models' latches remain. Private per-worker logs
record counters, rates, pressure and the reason, with bounded production rotation.

These are conservative operating thresholds, not measurements of physical NAND
wear or proof of SSD damage. Model-weight SSD reads are distinct from swap writes.
The kernel documents the difference between
[swap occupancy and its hard limit](https://docs.kernel.org/admin-guide/cgroup-v2.html#memory-interface-files)
and [swappiness as relative I/O cost](https://docs.kernel.org/admin-guide/sysctl/vm.html#swappiness).
Lowering a global knob blindly is not a substitute for measuring the worker.

## Rollout and evidence — October 27

70 CPU checks (including idle, telemetry and candidate-staging drafts) passed; 50 policy/router/storage checks passed under the approved policy. A real CPU-only systemd scope
confirmed 64/128 MiB RAM limits with `memory.swap.max=max` without allocating
swap or running GPU work. Checks include loading/parked swap, active rate windows, pressure,
missing counters, latching, explicit reload and GPU-lock containment. The router
has loaded the new wrapper ownership/reload code. Dense and MoE supervisors use
the new monitor on subsequent launches; the completed GLM long-context
qualification received an owned-invocation observer without repeating its speed
tests. Normal functional verification has now passed all six launch paths with actual
RAM/swap readbacks; sustained Maya qualification remains unresolved.

Saved measurements identify why this is needed: the failed Flash host-KV trials
reclaimed heavily at the 44 GiB soft limit with full bounded swap. Their evidence
is retained; no throughput is invented. Maya DeepSeek's current-control telemetry
also contains active swap-write windows above the new threshold, so bounded
warming/cache alternatives must qualify before a new setting is promoted.
GLM's long-input observation has parked swap near 1 GiB with zero measured
active swap writes and negligible full-memory pressure. Parked pages alone do not
invalidate it. Old reports retain their original guard policy and are not
retroactively labeled as fully monitored by the new implementation.

The first new-policy Maya 64K full-cache and 36 GB warm-cap trials exercised the
active guard on the GPUs: 30-second write rates reached 5.99 and 7.73 MiB/s.
Only the owned test worker was stopped. These are threshold crossings, not proof
of physical SSD wear or a prediction that the rate would have persisted. Smaller
cache budgets remain under test; unlimited occupancy does not disable active
inference protection.

A normal HyperQwen restore has also read back its actual 30/36 GiB RAM limits
with `memory.swap.max=max`; the observer made no additional inference request.
The prepared native adapter separates lazy encoder loading from active image
computation, rather than excluding the entire image request from protection.
All six normal-profile launch paths now passed short functional checks and
actual limit readbacks. That does not supersede the failed sustained Maya
measurements; its active guard remains enabled and may stop longer requests.

## Separately approved host-policy trial

The user approved testing swappiness 10 instead of 60, with automatic restoration
and keeping 10 only after matched checks pass. Administrator authentication is
pending; no host VM setting has changed. Existing RAM/GPU/active-I/O guards remain.
The trial waits for current VM60 tests, preserves their results and records the
new host-policy configurations separately. Earlier long retrievals retain their
actual policy/date. See CURRENT-STATE.md and the private concrete proposal.

## Dense VRAM reserve update — October 28

The user explicitly lowered the dense GPU free-memory guard from 1,024 MiB to
512 MiB and authorized a visible-terminal TP2/MTP3 32K retest. The normal dense
supervisor and isolated retest share DENSE_GPU_FREE_MIB=512. Normal workers stop
after three low-headroom checks; isolated trials also require at least 512 MiB
at readiness. Swappiness stays 60; host reserve 8 GiB, worker RAM 30/36 GiB,
temperature 82°C, unlimited swap occupancy and active swap-churn guards are unchanged.
Earlier 1 GiB failures remain historical evidence under their original guard.
This approval does not promote the experimental fork or change the selected
engine settings. Future tests still run visibly and finish idle after cleanup.


## October 29: dense worker RAM caps removed

HyperQwen and SGLang no longer have the 30/36 GiB per-worker RAM caps.
Their normal guarded launches passed JSON and actual MemoryHigh/MemoryMax
infinity readbacks (cgroup memory.high/memory.max=max). Ownership enforcement,
host-available floor 2 GiB, dense free-VRAM floor 512 MiB, temperature 82 C,
active owned-worker swap/PSI/telemetry stops, swappiness 60, concurrency one and
idle unload 600 seconds remain. MoE worker RAM budgets are unchanged.
Forty-two CPU guard/ownership/budget/runtime checks passed; no dense speed or
context measurements were repeated.

GLM and both DeepSeek engines were tested with 512 MiB native VRAM allocation
reserves on the current reduced-RAM machine. Only profiles passing isolated
quality, near-window retrieval, sustained generation, fresh-process reload and
normal guarded loading were applied:

- deepseek-maya: 512 MiB candidate not applied; original 2,048 MiB reserve retained.
- glm-maya: 512 MiB reserve qualified and applied.
- deepseek-strata: 512 MiB reserve qualified and applied.

Native allocation reserves and the dense minimum-free-VRAM stop are different
controls. All model/cache/context choices were preserved, and prior benchmark
values remain historical evidence. Only applied candidates have new selected
measurements. The two early GLM/Strata connection failures occurred before engine
loading because the router cached the old dense-budget validator; corrected
trials supersede those setup failures. One idle router reload loaded the new
validator with no worker interrupted; DSH was preserved.

Final router idle, owned workers stopped and no GPU reservation; no fallback
restored. Next action: after explicit human DIMM-restoration confirmation, verify
Linux capacity, restore appropriate full-RAM cache values and verify guarded
loading. Preserve the separately approved dense cap removal, host reserve and
qualified VRAM selections unless the human revises them. No timer trigger.

See [qualification and current results](evidence/MOE-VRAM512-20261029.md) and
[numeric evidence](evidence/benchmark-results/20261029-moe-vram512.json).


The three later October 29 sections (DeepSeek/Maya 512 MiB follow-up, DeepSeek/Maya demand-cache qualification, Qwen/Flash-Next guard test) are kept only in [BENCHMARK-HISTORY.md](BENCHMARK-HISTORY.md#deepseekmaya-512-mib-follow-up--october-29).
