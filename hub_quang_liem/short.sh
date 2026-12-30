#!/bin/bash
# Làm Short trên máy của nhóm (xem hub_quang_liem/PARALLEL_SHORTS.md). Chạy từ gốc repo:
#   short.sh giong QLxx…   thu và nghe lại giọng, lần lượt (chạy nền); nhật ký work/shorts_ql/giong.log
#   short.sh dung  QLxx…   chờ giọng, dựng hình, đo; nhật ký work/shorts_ql/hang.log
#   short.sh cham          in các thư mục đang chờ chấm
#   short.sh chot  QLxx    sau khi có điểm: chốt QA; đạt thì xuất SEO và gom 4 tệp đưa lên Drive vào work/shorts_ql/drive/QLxx/
set -u
cd "$(dirname "$0")/.." || exit 1
V=${1:-}; shift || true; L=work/shorts_ql; mkdir -p $L; export COVUA_SEASON=QL CLAUDE_QUA_PHIEN=1 API_BUDGET_USD=0.01 PYTHONUNBUFFERED=1
S() { echo hub_quang_liem/shorts/$1.json; }
nguon() { [ -f work/episodes/$1/v3/battle.json ] || tar xzf hub_quang_liem/shorts_nguon/$1.tar.gz; }
case $V in
giong) for c in "$@"; do nguon $c; python3 -m cinematic_engine.trailer --spec $(S $c) --out $L/$c.mp4 --voice > $L/$c.giong.log 2>&1 && k=giọng-xong || k="giọng HỎNG: $(tail -1 $L/$c.giong.log | cut -c1-300)"; echo "$(date -u +%T) $c $k" >> $L/giong.log; done;;
dung) for c in "$@"; do nguon $c
  if [ ! -f $L/$c.mp4 ]; then
    until grep -q " $c giọng" $L/giong.log 2>/dev/null; do sleep 5; done
    grep " $c giọng" $L/giong.log | tail -1 | grep -q HỎNG && { echo "$(date -u +%T) $c bỏ qua: giọng hỏng" >> $L/hang.log; continue; }
    python3 -m cinematic_engine.trailer --spec $(S $c) --out $L/$c.mp4 > $L/$c.log 2>&1
  fi
  [ -f $L/$c.mp4 ] && python3 -m quality_control.qa_trailer --spec $(S $c) --video $L/$c.mp4 > $L/$c.qa.log 2>&1
  echo "$(date -u +%T) $c $([ -f $L/$c.mp4 ] && echo xong || echo HỎNG) $(python3 -c "import json;d=json.load(open('evidence/hub_quang_liem/shorts/$c.json'));print(d['verdict'],d['failed'])" 2>/dev/null)" >> $L/hang.log; done;;
cham) python3 - <<'P'
import glob,json,os
for a in sorted(glob.glob('work/phien/*/about.json')):
    d=os.path.dirname(a); n=json.load(open(a))['label']
    if n.startswith('vision_qa_trailer') and not os.path.exists(d+'/answer.json'): print(n,os.path.abspath(d))
P
;;
chot) c=$1; python3 -m quality_control.qa_trailer --spec $(S $c) --video $L/$c.mp4 > $L/$c.qa.log 2>&1
  python3 - $c <<'P'
import json,sys
d=json.load(open(f'evidence/hub_quang_liem/shorts/{sys.argv[1]}.json')); s=d['scores'] or {}
print(d['ep'],d['verdict'],d['failed'],'trung bình',d['mean'],{k:v['score'] for k,v in s.items()})
for k,v in s.items():
    if v['score']<7.3: print('  ',k,v['issues'][:3])
P
  if grep -q '"verdict": "PASS"' evidence/hub_quang_liem/shorts/$c.json; then python3 -m hub_quang_liem.shorts_seo $c; rm -rf $L/drive/$c; python3 -m hub_quang_liem.shorts_seo --drive $L/drive/$c $c; sha256sum $L/drive/$c/*; fi;;
*) sed -n 2,6p "$0"; exit 2;;
esac
