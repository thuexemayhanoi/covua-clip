#!/usr/bin/env bash
# Season 01 Stockfish analysis: 2 M nodes per move (MultiPV 3), 15 M at critical moves, 40 M at decisive ones.
# Skips a game whose analysis already used these settings. Log: work/season01/analysis.log
cd "$(dirname "$0")/.."
mkdir -p work/season01
for g in $(python3 -c "import json;print(' '.join(e['game'] for e in json.load(open('season01/selection.json'))['episodes']))"); do
  if python3 -c "import json,sys;a=json.load(open('evidence/analysis/$g.json'));sys.exit(0 if a['settings'].get('decisive_nodes')==40000000 else 1)" 2>/dev/null; then
    echo "skip $g"; continue; fi
  t0=$(date +%s)
  python3 -m chess_analysis.analyze --pgn chess_database/world_championship/pgn/$g.pgn --index 0 --id $g \
     --nodes 2000000 --critical-nodes 15000000 --decisive-nodes 40000000 --multipv 3 > work/season01/analysis_$g.log 2>&1
  echo "$g rc=$? $(( $(date +%s) - t0 ))s"
done
echo ALL_DONE
