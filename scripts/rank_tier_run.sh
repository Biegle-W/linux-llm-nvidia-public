#!/bin/sh
# Shared rank tier (benchmarks/shared/rank) on NVIDIA routes, one after another, through the router.
# Owner, Dec 4: both servers have the same quality tests. Runs only when the owner asks.
# usage: scripts/rank_tier_run.sh OUTDIR api-name:small|large [...]
# Guards: gpu-unlock-health VERIFIED, no data/GPU-LOCK (also the abort file between items), router idle at the start of each route,
# outer kill timer (small 40 min, large 55 min), owned unload after each route. Items: data/rank-pub/items.jsonl (not committed).
R=$(cd -- "$(dirname -- "$0")/.." && pwd)
[ "$#" -ge 2 ] || { echo 'Expected OUTDIR and at least one route:class' >&2; exit 2; }
K=$R/data/local-api-key; LOCK=$R/data/GPU-LOCK; ITEMS=$R/data/rank-pub/items.jsonl
PYTHON=${PYTHON:-python3.14}
PORT=$(python3 -c 'import json,sys;cfg=json.load(open(sys.argv[1]));print(cfg.get("api_port",cfg.get("gateway",{}).get("port",10100)))' "$R/router/server.json") || exit 2
ROUTER=http://127.0.0.1:$PORT; S=$R/benchmarks/shared/rank; TMP=$R/data/rank-pub/sandbox
mkdir -p "$1" "$TMP" || exit 2
O=$(cd -- "$1" && pwd) || exit 2
shift; L=$O/chain.out
log() { echo "$(date -Is) $*" | tee -a "$L"; }
rank_idle() {
  PYTHONPATH="$R/scripts" python3 -B -c 'import sys; from benchmark_models import rank_idle; rank_idle(*sys.argv[1:])' "$@"
}
cd "$S" || exit 2
$PYTHON pub/check_sandbox.py --temp-root "$TMP" > "$O/sandbox.txt" 2>&1 || { log "sandbox check failed; stop"; exit 3; }
for rg in "$@"; do
  route=${rg%%:*}; cls=${rg##*:}
  case "$route" in ''|.*|*[!a-zA-Z0-9_.-]*) log "invalid route"; exit 2;; esac
  case "$rg" in "$route:small"|"$route:large") ;; *) log "invalid route class"; exit 2;; esac
  [ ! -e "$O/$route" ] || { log "existing results for $route; stop"; exit 2; }
  gpu-unlock-health status --brief | grep -q VERIFIED || { log "GPU unlock not verified; stop"; exit 5; }
  [ -e "$LOCK" ] && { log "GPU-LOCK present; stop"; exit 5; }
  rank_idle || { log "router or GPUs unavailable; stop"; exit 6; }
  [ "$cls" = small ] && HL=2400 || HL=3300
  log "start $route $cls"
  timeout $HL $PYTHON -B run_rank.py "$O/$route" "$route" --class "$cls" --items "$ITEMS" --speeds "$R/config/rank-speeds.json" \
    --url $ROUTER/v1/chat/completions --key-file "$K" --abort-file "$LOCK" > "$O/$route.log" 2>&1
  rc=$?
  log "end $route rc=$rc $(python3 -c 'import json,sys;r=json.load(open(sys.argv[1]));print(r.get("stop_reason"),"prefix",r.get("answered_prefix"),"core",r.get("core_complete"),"min",round(r.get("elapsed_s",0)/60,1))' "$O/$route/run.json" 2>/dev/null)"
  rank_idle "$route" || { log "unload unverified for $route; stop"; exit 8; }
  log "unload verified: $route"
  $PYTHON pub/grade_pub.py "$O/$route" "$route" --items "$ITEMS" --tier all --temp-root "$TMP" > "$O/$route.grade.log" 2>&1
  grade_rc=$?; log "grade $route rc=$grade_rc"
  [ $rc = 4 ] && { log "aborted by hold or failed warm-up; stop"; exit 4; }
  [ $rc = 124 ] && { log "outer timeout; stop"; exit 7; }
  [ "$grade_rc" = 0 ] || exit 9
  [ "$rc" = 0 ] || exit "$rc"
done
log "chain done"
