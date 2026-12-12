# Rank tier: the shared main quality ranking

Use the first 45 scored items in frozen order as the common headline on both servers. Report strict correct counts, tied ranks, the 30-item core and total coverage. A missing grade within the first 45 makes that route ineligible for the headline. Preserve longer comparisons separately.

Owner, December 4, 2026: both servers have the same quality tests. Since then the rank tier, built on AMD on November 25, is the **main quality ranking on both servers**. The [short tool-use test](../README.md#tests) is the tool-calling ranking on both. This folder is byte-identical in both private repositories, like the rest of `benchmarks/shared/`. It runs only when the owner asks for it.

## What is shared

| File | What it is |
|---|---|
| [rank-items.json](rank-items.json) | The frozen list: 144 public-suite item ids in a fixed order. The first 30 are the core; it also holds the token caps and checkpoints (30, 45, … 135, 144). Unchanged from AMD's freeze of November 25 (sha256 `caf36d87…5cd3`). Its `item_seconds`, `predicted_*` and `speeds_sha256` fields are AMD's selection-time forecasts, not part of the test. |
| [run_rank.py](run_rank.py) | One timed route: warm-up outside the clock, then items in frozen order, one at a time, at temperature 0 with thinking off. It stops before an item whose estimate no longer fits the budget. |
| [score_rank.py](score_rank.py) | The ranking: the 30-item core and the extension checkpoints, Wilson intervals, exact McNemar with Holm. |
| [pub/](pub/) | The public-suite request, item check and grading code the runner and scorer use: `run_pub.py`, `suite_pub.py`, `grade_pub.py`, `check_sandbox.py`, `analyze.py`. These are copies of AMD's `hardware/quant-eval/pub/`. The one change is in `run_pub.post`: it sends a bearer token when `PUB_API_KEY_FILE` is set, which NVIDIA's router needs. |
| `test_run_rank.py`, `test_score_rank.py` | Offline tests (`python3.14 -m unittest` here). `RANK_SPEEDS=<AMD speeds.json>` adds the check against AMD's frozen forecasts. |

**The test itself:** 144 items from MMLU-Pro, MATH-500 and AIME, BigCodeBench, IFEval, MuSR and BFCL single turn. Every route must finish the 30-item core. Small routes get **15 minutes** and large routes **30 minutes**, counted after a successful warm-up; load, warm-up and grading are outside the clock. Answer caps: 2,048 tokens, 3,072 for math and code, 4,096 for AIME. A capped answer counts as wrong. Code is graded in a `bwrap` sandbox with no network. Design and validation: AMD's `hardware/quant-eval/rank/DESIGN.md`.

**Items:** `items.jsonl` and `items.manifest.json` from the public suite (sha256 of `items.jsonl` `9c7929bf…117de`). They hold benchmark text and gold answers and are not committed. AMD built them with `hardware/quant-eval/pub/build_items.py` from its pinned `sources.lock.json`. Copy that pair to the other server, and check the hash `suite_pub` verifies, before the first run there.

## What stays on each server

The hub or router URL (`--url`), the API key (`--key-file`, NVIDIA), the speed file (`--speeds`; it only sets the relative cost of items, because the runner rescales every estimate to the observed pace), the small or large class of each route (the same rule as the tool-use groups: experts or tables in RAM, or streamed from SSD, means large), guards and GPU holds, the outer kill timer, and where the items and results live.

## Run one route

From this folder, with the server's own values:

```sh
python3.14 pub/check_sandbox.py --temp-root <tmp> &&
python3.14 run_rank.py <out>/<api-name> <api-name> --class small|large --items <items.jsonl> \
  --speeds <server speed file> --url <hub or router>/v1/chat/completions [--key-file <key>] --abort-file <GPU-LOCK>
python3.14 pub/grade_pub.py <out>/<api-name> <api-name> --items <items.jsonl> --tier all --temp-root <tmp>
python3.14 score_rank.py <out>/*/graded.json --run <out>/<route>/run.json ... --output-prefix <out>/ranking
```

Use the route's shared API name, the name `/v1/models` lists. Each server ranks its own routes. Scores from the two servers use the same items and settings, but different weights and engines.
