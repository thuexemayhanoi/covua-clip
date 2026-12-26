"""Chỉ viết lời bình (API), chưa tạo giọng: để người hoặc tác nhân soát lại trước. python -m season03.write_script WCL057"""
import json
import sys

from season01 import run as R

if __name__ == "__main__":
    for ep in sys.argv[1:]:
        if (R.WORK / "episodes" / ep / "script.json").exists():
            print(ep, "đã có script.json, không viết lại")
            continue
        R.verify(ep)
        print(ep, json.dumps(R.script_ahead(ep), ensure_ascii=False)[:700], flush=True)
