#!/bin/sh
# Shared rank tier (benchmarks/shared/rank) on NVIDIA routes, one after another, through the router.
# Owner, Dec 4: both servers have the same quality tests. Runs only when the owner asks.
# usage: scripts/rank_tier_run.sh OUTDIR api-name:small|large [...]
# Guards: gpu-unlock-health VERIFIED, no data/GPU-LOCK (also the abort file between items), router idle at the start of each route,
# outer kill timer (small 40 min, large 55 min), owned unload after each route. Items: data/rank-pub/items.jsonl (not committed).
R=$(cd -- "$(dirname -- "$0")/.." && pwd)
K=$R/data/local-api-key; LOCK=$R/data/GPU-LOCK; ITEMS=$R/data/rank-pub/items.jsonl
PYTHON=${PYTHON:-python3.14}
PORT=$(python3 -c "import json;print(json.load(open('$R/router/server.json'))['gateway']['port'])" 2>/dev/null || echo 10100)
ROUTER=http://127.0.0.1:$PORT; S=$R/benchmarks/shared/rank; TMP=$R/data/rank-pub/sandbox
O=$1; shift; mkdir -p "$O" "$TMP"; L=$O/chain.out
log() { echo "$(date -Is) $*" | tee -a "$L"; }
health() { curl -s -m 10 -H "Authorization: Bearer $(cat $K)" $ROUTER/health; }
unload() { curl -s -m 120 -X POST -H "Authorization: Bearer $(cat $K)" -H "Content-Type: application/json" -d "{}" $ROUTER/router/unload > /dev/null; sleep 20;
  log "unload: gpu_mib=[$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr "\n" " ")]"; }
cd "$S" || exit 2
$PYTHON pub/check_sandbox.py --temp-root "$TMP" > "$O/sandbox.txt" 2>&1 || { log "sandbox check failed; stop"; exit 3; }
for rg in "$@"; do
  route=${rg%%:*}; cls=${rg##*:}
  gpu-unlock-health status --brief | grep -q VERIFIED || { log "GPU unlock not verified; stop"; exit 5; }
  [ -e "$LOCK" ] && { log "GPU-LOCK present; stop"; exit 5; }
  for i in $(seq 1 60); do health | python3 -c "import json,sys;d=json.load(sys.stdin);sys.exit(0 if not (d.get(\"busy\") or d.get(\"inflight\") or d.get(\"queued\") or d.get(\"loading_model\")) else 1)" && break; sleep 10; done
  health | python3 -c "import json,sys;d=json.load(sys.stdin);sys.exit(0 if not (d.get(\"busy\") or d.get(\"inflight\") or d.get(\"queued\") or d.get(\"loading_model\")) else 1)" || { log "router busy; stop"; exit 6; }
  [ "$cls" = small ] && HL=2400 || HL=3300
  log "start $route $cls"
  timeout $HL $PYTHON -B run_rank.py "$O/$route" "$route" --class "$cls" --items "$ITEMS" --speeds "$R/config/rank-speeds.json" \
    --url $ROUTER/v1/chat/completions --key-file "$K" --abort-file "$LOCK" > "$O/$route.log" 2>&1
  rc=$?
  log "end $route rc=$rc $(python3 -c "import json;r=json.load(open(\"$O/$route/run.json\"));print(r.get(\"stop_reason\"),\"prefix\",r.get(\"answered_prefix\"),\"core\",r.get(\"core_complete\"),\"min\",round(r.get(\"elapsed_s\",0)/60,1))" 2>/dev/null)"
  for i in $(seq 1 60); do health | grep -q "\"inflight\": 0" && break; sleep 10; done
  unload
  $PYTHON pub/grade_pub.py "$O/$route" "$route" --items "$ITEMS" --tier all --temp-root "$TMP" > "$O/$route.grade.log" 2>&1; log "grade $route rc=$?"
  [ $rc = 4 ] && { log "aborted by hold or failed warm-up; stop"; exit 4; }
  [ $rc = 124 ] && { log "outer timeout; stop"; exit 7; }
done
log "chain done"
