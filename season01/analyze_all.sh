#!/usr/bin/env bash
# Season 01 Stockfish analysis: 2 M nodes per move (MultiPV 3), 15 M at critical moves, 40 M at decisive ones.
# Skips a game whose analysis already used these settings. Log: work/season01/analysis.log
cd "$(dirname "$0")/.."
mkdir -p work/season01
# COVUA_SEASON=S02 analyses Season 02; EPS="WCL021,WCL022" limits it to some episodes (parallel sessions)
SD=season01; [ "${COVUA_SEASON:-S01}" = "S02" ] && SD=season02
for g in $(SD=$SD python3 -c "
import json,os
e=json.load(open(os.environ['SD']+'/selection.json'))['episodes']
w=set(filter(None,os.environ.get('EPS','').split(',')))
print(' '.join(x['game'] for x in e if not w or x['ep'] in w))"); do
  if python3 -c "import json,sys;a=json.load(open('evidence/analysis/$g.json'));sys.exit(0 if a['settings'].get('decisive_nodes')==40000000 else 1)" 2>/dev/null; then
    echo "skip $g"; continue; fi
  t0=$(date +%s)
  python3 -m chess_analysis.analyze --pgn $( [ $SD = season02 ] && echo chess_database/season02/pgn || echo chess_database/world_championship/pgn )/$g.pgn --index 0 --id $g \
     --nodes 2000000 --critical-nodes 15000000 --decisive-nodes 40000000 --multipv 3 > work/season01/analysis_$g.log 2>&1
  echo "$g rc=$? $(( $(date +%s) - t0 ))s"
done
echo ALL_DONE
