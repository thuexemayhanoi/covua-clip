"""Chia khung cho nhiều máy. Không tham số: in ds, rong, cao, luot cho GitHub Actions. --du A B: kiểm đủ khung trong từng thư mục. --chi-tieng kiem.json: chỉ cho qua khi mục hỏng duy nhất là chưa có tiếng."""
import json
import math
import os
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
tl = json.loads((D / "am/tl.json").read_text(encoding="utf-8")); N = round(tl["dai"] * tl["fps"])


def chia(n, may):
    """Các đoạn a-b liền nhau, phủ đủ 0..n-1, không chồng."""
    k = max(1, min(may, 40, n)); c = math.ceil(n / k)
    return [f"{a}-{min(n, a + c) - 1}" for a in range(0, n, c)]


if __name__ == "__main__":
    if "--du" in sys.argv:
        for d in sys.argv[sys.argv.index("--du") + 1:]:
            thieu = [i for i in range(N) if not list(Path(d).glob(f"{i:04d}.*"))]
            if thieu: raise SystemExit(f"{d} thiếu {len(thieu)} khung: {thieu[:12]}")
            print(d, "đủ", N, "khung")
    elif "--chi-tieng" in sys.argv:
        h = [k["muc"] for k in json.loads(Path(sys.argv[-1]).read_text(encoding="utf-8"))["muc"] if k["ket"] == "hỏng"]
        print("Mục hỏng:", h); sys.exit(h != ["Có tiếng"])
    else:
        yc = json.loads((D / "yeu-cau.json").read_text(encoding="utf-8")); g = lambda k: int(os.environ.get(k.upper()) or yc[k])
        w = g("rong"); print("ds=" + json.dumps(chia(N, g("may")))); print(f"rong={w}\ncao={round(w * 16 / 9)}\nluot={g('luot')}")
