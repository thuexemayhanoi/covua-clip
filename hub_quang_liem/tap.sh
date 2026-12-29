#!/bin/bash
# Làm một tập QL trên máy của nhóm (xem hub_quang_liem/PARALLEL.md). Chạy từ gốc repo:
#   tap.sh chuan-bi QLxx            lấy lời đã soát trong repo, tạo giọng đọc và kế hoạch hình
#   tap.sh dung QLxx                dựng hình rồi đo; in thư mục cần chấm
#   tap.sh chot QLxx                sau khi có điểm: chốt QA, đóng gói; in thư mục cần viết SEO
#   tap.sh giao QLxx <ten_tep.mp4>  sau khi có SEO: xong gói giao, kiểm tệp, ghép ảnh để xem
set -u
cd "$(dirname "$0")/.." || exit 1
V=${1:-}; E=${2:-}; L=work/hub_quang_liem; mkdir -p $L; export COVUA_SEASON=QL CLAUDE_QUA_PHIEN=1 API_BUDGET_USD=0.01 PYTHONUNBUFFERED=1
[[ $E =~ ^QL[0-3][0-9]$ ]] || { sed -n 2,7p "$0"; exit 2; }
mo() { python3 - "$E" "$@" <<'P'
import json,sys
p=f'evidence/hub_quang_liem/{sys.argv[1]}.json'; d=json.load(open(p))
for k in sys.argv[2:]:
    if k in d['stages']: d['stages'][k]['done']=False
json.dump(d,open(p,'w'),ensure_ascii=False,indent=1)
P
}
cho() { python3 - "$1" <<'P'
import glob,json,os,sys
for a in glob.glob('work/phien/*/about.json'):
    d=os.path.dirname(a)
    if json.load(open(a))['label']==sys.argv[1] and not os.path.exists(d+'/answer.json'): print('CẦN TRẢ LỜI:',os.path.abspath(d))
P
}
case $V in
chuan-bi)
  W=work/episodes/$E; mkdir -p $W
  if [ ! -f $W/script.json ]; then cp evidence/hub_quang_liem/scripts/$E.json $W/script.json; mo script render qa deliver; fi
  python3 -m season01.run --ep $E --until script > $L/$E.script.log 2>&1; tail -1 $L/$E.script.log | cut -c1-300
  python3 - $E <<'P'
import json,sys
e=sys.argv[1]; s=json.load(open(f'evidence/hub_quang_liem/{e}.json')); c=json.load(open(f'work/episodes/{e}/v3/ui.json'))
a,b=(json.load(open(p))['lines'] for p in(f'evidence/hub_quang_liem/scripts/{e}.json',f'work/episodes/{e}/script.json'))
print(s['status'],'| dài',round(c['duration']/60,1),'phút | lời giữ nguyên:',[x['text'] for x in a]==[x['text'] for x in b],'| phụ đề nhanh nhất',round(max(len(x['text'])/(x['t1']-x['t0']) for x in c['captions']),2),'chữ/giây (tối đa 21)')
P
  cho fact_audit:$E; cho outro_audit:$E;;
dung)
  python3 -m season01.run --ep $E --until render > $L/$E.render.log 2>&1 || { tail -3 $L/$E.render.log; exit 1; }
  python3 -m season01.run --ep $E --until qa > $L/$E.qa.log 2>&1
  python3 - $E <<'P'
import json,sys
g=json.load(open(f'evidence/qa/{sys.argv[1]}_v3.json'))['gates']; print(sum(bool(v.get('pass')) for v in g.values()),'/',len(g),'phép đo đạt'); [print('TRƯỢT',k,str(v)[:500]) for k,v in g.items() if not v.get('pass')]
P
  cho vision_qa_v3:$E;;
chot)
  mo qa; python3 -m season01.run --ep $E --until qa > $L/$E.qa.log 2>&1
  python3 - $E <<'P' || { echo "KHÔNG ĐẠT: không giao, báo phiên gốc"; exit 1; }
import json,sys
d=json.load(open(f'evidence/qa/{sys.argv[1]}_v3.json')); print(d['verdict'],d.get('mean'),d.get('failed'),{k:v['score'] for k,v in (d.get('categories') or {}).items()}); sys.exit(d['verdict']!='PASS')
P
  python3 -m season01.run --ep $E --until deliver > $L/$E.deliver.log 2>&1; cho seo:$E;;
giao)
  python3 -m season01.run --ep $E --until deliver > $L/$E.deliver.log 2>&1 || { tail -4 $L/$E.deliver.log; exit 1; }
  O=out/WORLD_CHESS_LEGENDS_QL; mkdir -p $O/gui; F=$O/$E/${E}_FILM_1080p.mp4; ln -f $F "$O/gui/$3"; ls -la "$O/gui/$3" seo/hub_quang_liem/$E
  ffmpeg -v error -i $F -map 0:v -c copy -f null - && echo "đọc trọn tệp: được"
  python3 - $E $F $L/xem_$E.jpg <<'P'
import hashlib,json,os,subprocess,sys
from PIL import Image
e,f,out=sys.argv[1:]; d=json.load(open(f'seo/hub_quang_liem/{e}/{e}.json')); m=d['metadata']; T=m['duration_seconds']
print(d['title'],'|',T,'giây | mã băm khớp:',hashlib.sha256(open(f,'rb').read()).hexdigest()==m['video_sha256'],'| dưới 400 MB:',os.path.getsize(f)<400e6)
r=Image.new('RGB',(1920,1620))
for i,t in enumerate((6,T*.3,T*.6,T*.8,T-3)):
    subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',f,'-frames:v','1','-vf','scale=960:-1','work/g.jpg'],check=True); r.paste(Image.open('work/g.jpg'),(i%2*960,i//2*540))
r.paste(Image.open(f'seo/hub_quang_liem/{e}/{e}.jpg').convert('RGB').resize((960,540)),(960,1080)); r.save(out); print('XEM ẢNH:',os.path.abspath(out))
P
  ;;
*) sed -n 2,7p "$0"; exit 2;;
esac
