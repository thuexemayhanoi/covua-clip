"""Chia khung của nhiều tập cho nhiều máy GitHub: đọc TAP, DOAN, CHI từ môi trường, in ds=[{tap,so,a,b}]. Mép đoạn đặt đúng chỗ đổi cảnh để không dựng sân hai lần."""
import json
import os
from pathlib import Path


def chia(ma, k):
    tl = json.loads((Path(__file__).resolve().parent.parent / "tap" / ma / "tl.json").read_text(encoding="utf-8")); n = round(tl["dai"] * tl["fps"])
    moc = sorted({round(x * tl["fps"]) for x in tl["canh"]}); E = [0]
    for i in range(1, k):
        m = min(moc, key=lambda x: abs(x - n * i / k))
        if m > E[-1]: E.append(m)
    E.append(n)
    return [dict(tap=ma, so=i + 1, a=a, b=b - 1) for i, (a, b) in enumerate(zip(E[:-1], E[1:]))]


if __name__ == "__main__":
    chi = {int(x) for x in os.environ.get("CHI", "").split()}
    print("ds=" + json.dumps([d for m in os.environ["TAP"].split() for d in chia(m, int(os.environ.get("DOAN") or 4)) if not chi or d["so"] in chi]))
