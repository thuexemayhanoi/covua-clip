"""Short trailer dọc 9:16, 30-55 giây, cho một phim dài đã có kế hoạch battle.json. Nước đi, quân và thế cờ lấy từ ván của phim dài;
chỉ nhịp đi là mới, theo độ dài thật của từng câu đọc.

    COVUA_SEASON=QL python -m cinematic_engine.trailer --spec hub_quang_liem/shorts/QL01.json --out work/shorts_ql/QL01.mp4

Kịch bản: {"code", "giong" (bỏ trống: giọng của kênh; QL là giọng cũ, xem tts/giong.py), "from", "key", "cover", "titles": {hook, lead, ask, answer, end}, "lines": [{"s", "text", "play", "close"}]}
  s: hook (cận cảnh đòn "key"), lead (dẫn vào), ask (dừng hỏi), answer (lời giải), end (mời xem phim dài)
  play: các nửa nước đi trong câu đó, liền nhau từ "from"; close: nửa nước xem cận cảnh
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import shutil
import subprocess
from pathlib import Path

import chess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter

from audio import mixer
from audio import synth as S
from cinematic_engine import intro
from cinematic_engine import short as SH
from cinematic_engine.produce import srt
from cinematic_engine.v3_render import layer_slices
from tts.giong import GIONG_CU, GIONG_KENH, giong_cho, lo_ten

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS, BOARD = SH.W, SH.H, SH.FPS, SH.BOARD
LAYER = (BOARD[0], BOARD[1] * 2)               # nửa trên: cả bàn; nửa dưới: cận cảnh, chỉ có hình trong các cửa sổ "close"
VN = "Lê Quang Liêm"
SECTIONS = ("hook", "lead", "ask", "answer", "end")
CLASH = (SH.CLASH[1] + SH.CLASH[2]) / FPS
GAP, THINK, TAIL, TOTAL = 0.22, 2.2, 0.9, (30.0, 55.0)
CHAM = 75                                          # khung mỗi giây của cảnh quay chậm ở đoạn mồi: phát ở 30 thì chậm còn 0,4 lần
DOC_NHANH = 19.5                                   # ký tự mỗi giây, trần của một dòng phụ đề
ELEV = 80                                          # nhìn gần thẳng xuống để quân cao không che quân đứng sau
NAMES_Y, TITLE_Y, CAP_Y = 223, 327, 435       # chừa đủ chỗ cho chữ hai dấu như Ấ, Ắ và dấu nặng
TAKES = 4
MAX_BYTES = 6_700_000                              # đường tải lên Google Drive nhận tối đa khoảng 7 MB một tệp


def load(p) -> dict:
    return json.loads((ROOT / p).read_text())


def game(code: str) -> dict:
    return next(e for e in load("hub_quang_liem/games.json")["episodes"] if e["code"] == code)


def frame(t: float) -> float:
    return round(t * FPS) / FPS


def names(im: Image.Image, g: dict) -> tuple[str, list[int]]:
    """Dòng tên hai kỳ thủ, tên danh thủ Việt Nam màu vàng."""
    last = lambda n: VN if "Quang" in n else n.split()[-1]
    phan = [("Trắng: ", 0), (last(g["white"]), 1), ("  ·  Đen: ", 0), (last(g["black"]), 1)]; d, f = ImageDraw.Draw(im), SH.font(50, "ExtraBold")
    x0 = x = (W - sum(d.textlength(q, font=f) for q, _ in phan)) / 2
    for q, _ in phan:
        d.text((x, NAMES_Y), q, font=f, fill=SH.VANG if q == VN else "white", anchor="lm", stroke_width=4, stroke_fill=(10, 5, 2)); x += d.textlength(q, font=f)
    y = d.textbbox((x0, NAMES_Y), VN, font=f, anchor="lm", stroke_width=4)
    return "".join(q for q, _ in phan), [round(x0) - 4, round(y[1]), round(x) + 4, round(y[3])]


def proven(q: dict, an: dict) -> bool:
    """Lời nói về một nước chiếu hết không có trong ván phải kèm biến: đi thử từ thế sau nửa nước "after" và thấy chiếu hết thật."""
    b = chess.Board()
    for x in an["plies"][:q["after"]]:
        b.push_san(x["san"])
    try:
        for m in q["moves"]:
            b.push_san(m)
    except ValueError:
        return False
    return b.is_checkmate()


def errors(sp: dict) -> list[str]:
    """Kiểm kịch bản trước khi thu giọng: thứ tự đoạn, nước liền nhau, lời đúng dữ kiện của ván, số có trong kịch bản phim dài."""
    from commentary import writer
    g, bad = game(sp["code"]), []
    an, kb = load(f"evidence/analysis/{g['id']}.json"), load(f"work/episodes/{sp['code']}/script.json")["lines"]
    thu = [x["s"] for x in sp["lines"]]
    if [k for i, k in enumerate(thu) if i == 0 or thu[i - 1] != k] != list(SECTIONS):
        bad.append(f"thứ tự đoạn sai: {thu}")
    di = [p for x in sp["lines"] for p in x.get("play", [])]
    if di != list(range(sp["from"], sp["from"] + len(di))) or sp["key"] not in di or di[-1] > g["plies"]:
        bad.append(f"các nước không liền nhau hoặc thiếu nước chính: {di}")
    if [x["s"] for x in sp["lines"]].count("answer") < 2:
        bad.append("lời giải cần ít nhất hai câu: giải và kết")
    if any(x.get("play") for x in sp["lines"] if x["s"] in ("hook", "ask", "end")):
        bad.append("hook, ask, end không được đi quân")
    if sp["key"] not in [p for x in sp["lines"] if x["s"] == "answer" for p in x.get("close", [])]:
        bad.append("nước chính phải có cận cảnh trong phần lời giải")
    co, nam = SH.quantities(" . ".join(x["text"] for x in kb)), {g["moves"], int(g["date"][:4])}
    so = {n for n, _ in co} | nam
    now, lines = sp["from"] - 1, []
    for x in sp["lines"]:
        now = x["play"][-1] if x.get("play") else now
        ply = sp.get("hook_ply", sp["key"]) if x["s"] == "hook" else now
        lines.append({"anchor": "ply", "ply": max(1, ply), "text": x["text"]})
        bad += [f"số không có trong kịch bản phim dài: {n} {dv}: {x['text']}" for n, dv in sorted(SH.quantities(x["text"])) if n != 1 and n not in so]
    chung = {x["text"] for x in sp["lines"] if x.get("proof") and proven(x["proof"], an)}
    bad += [f"biến chứng minh sai: {x['text']}" for x in sp["lines"] if x.get("proof") and x["text"] not in chung]
    bad += [f"{x['kind']}: {x['text']}" for x in writer.validate(lines, an) if not (x["kind"] == "unsupported_tactic" and x["text"] in chung)]
    bad += [f"câu thiếu chữ lớn riêng: {x['text']}" for i, x in enumerate(sp["lines"]) if x["s"] in ("lead", "answer") and thu[i - 1] == x["s"] and not x.get("title") and heading(sp, i) == sp["titles"][x["s"]]]
    bad += [f"giọng chưa được duyệt: {sp['giong']}"] if giong_cua(sp) not in GIONG_DUOC_DUNG else []
    bad += [f"có tên giọng: {q}" for q in lo_ten(sp)]
    bad += [f"thiếu tiêu đề {k}" for k in (*SECTIONS, "final") if not sp["titles"].get(k)]
    if sp.get("hook_ply", sp["key"]) not in [p for x in sp["lines"] for p in x.get("close", [])]:
        bad.append("mồi phải là một nước có cận cảnh")
    bad += [f"câu móc dài quá 9 chữ: {x['text']}" for x in sp["lines"] if x["s"] == "hook" and len(x["text"].split()) > 9]
    bad += [f"mỗi câu chỉ kể tối đa hai cận cảnh và năm nửa nước: {x['text']}" for x in sp["lines"] if len(x.get("play", [])) > 5 or len(x.get("close", [])) > 2]
    return bad


def source(code: str) -> dict:
    """Kế hoạch hình của phim dài, kèm số giây từ lúc quân bắt đầu đi tới lúc trúng đòn của từng nước ăn quân."""
    ev = load(f"work/episodes/{code}/v3/timeline.json")["events"]
    return load(f"work/episodes/{code}/v3/battle.json") | {"impact": {e["ply"]: e["impact_time"] - e["start_time"] for e in ev if e.get("captured_piece_id")}}


def nang(q: str) -> int:
    """Độ dài đọc ước lượng của một đoạn chữ: thêm phần nghỉ ở dấu câu."""
    return len(q) + 5 * q.count(",") + 7 * sum(q.count(x) for x in ".!?")


def heading(sp: dict, i: int) -> str:
    """Chữ lớn đi theo từng câu: câu nào có title thì dùng, không thì giữ chữ của đoạn; câu giải cuối là kết quả."""
    x = sp["lines"][i]; cuoi = max(j for j, y in enumerate(sp["lines"]) if y["s"] == "answer")
    return sp["titles"]["final"] if i == cuoi else x.get("title") or sp["titles"][x["s"]]


def timeline(sp: dict, vo: list[dict], src: dict) -> dict:
    """Mốc giây của cả Short, theo độ dài thật của giọng và của từng nước."""
    P = {p["ply"]: p for p in src["plies"]}
    t, plies, cua, sec, dam, trung = 0.0, {}, [], {}, src.get("impact", {}), {}
    for i, v in enumerate(vo):
        k = v["s"]
        if k not in sec:
            if k == "lead":
                sec["clash"] = [frame(t), frame(t) + CLASH]; t = frame(t) + CLASH
            sec[k] = [frame(t), None]
        v["t"] = frame(t) + (0.12 if k in ("hook", "end") else 0.2)
        q, close = v["t"] + 0.1, v.get("close", [])
        ve = v["t"] + v["seconds"] * nang(re.split(r"(?<=[.,!?])", v["text"])[0]) / nang(v["text"]) - 0.35 if v.get("lead_in") else 0.0
        for n in v.get("play", []):
            p = P[n]; nhanh = close and n < close[0]                                  # nước dẫn tới cận cảnh thì đi nhanh, giọng chờ tới đúng cú đánh
            d = min(p["t1"] - p["t0"], 9 if p.get("capture") else 1.5 if p.get("check") else 0.85 if nhanh else 1.05)
            if n in close[:1]:
                q = max(q, ve)                          # lead_in: vế đầu kể nước dẫn, vế sau mới tới cú đánh
            a = math.ceil(q * FPS) / FPS + 0.004
            plies[n] = [round(a, 3), round(a + d, 3)]
            q = a + d + 0.12
            if n in close:
                if n == close[0] and not v.get("lead_in"):
                    v["t"] = max(v["t"], frame(a) - 0.1)
                z = a + d + 0.85; quan = [] if p.get("capture") else [p["moves"][0]["id"]]
                mo = a
                if n in dam:                            # quân đi đường dài thì người xem vẫn thấy cả bàn, cận cảnh mở ra ngay trước cú đánh
                    trung[n] = round(a + dam[n], 3); mo = max(a, trung[n] - 0.92)
                cua.append([round(math.floor(mo * FPS) / FPS, 4), round(math.floor(z * FPS) / FPS, 4), round(a, 3), *quan]); q = z + 0.05
        t = max(v["t"] + v["seconds"], q - 0.1 if v.get("play") else 0) + GAP
        if k == "ask" and (i + 1 == len(vo) or vo[i + 1]["s"] != "ask"):
            t += THINK
        if k == "hook" and vo[i + 1]["s"] != "hook":
            t = max(t, 2.6)
        if k == "end" and i + 1 == len(vo):
            t += TAIL
        if i + 1 == len(vo) or vo[i + 1]["s"] != k:
            t = frame(t); sec[k][1] = t
    return {"seconds": t, "sections": sec, "plies": plies, "cua": cua, "impact": trung}


def replay(src: dict, tl: dict, first: int) -> dict:
    """Kế hoạch của phim dài với nhịp mới: nước trước đoạn trích coi như đã đi xong, nước sau đoạn trích bỏ đi."""
    b = copy.deepcopy(src); last = max(tl["plies"]); out = []
    for p in b["plies"]:
        if p["ply"] > last:
            break
        p["t0"], p["t1"] = tl["plies"].get(p["ply"], (-200.0 + p["ply"], -199.5 + p["ply"]))
        out.append(p)
    b.update(plies=out, duration=tl["seconds"], overlays=[], crowd=[[0, 0.15]], final_fen=out[-1]["fen_after"])
    return b


def board_layer(sp: dict, tl: dict, src: dict, work: Path, workers: int) -> Path:
    from cinematic_engine.broadcast import board_calm
    b = replay(src, tl, sp["from"])
    b.update(width=BOARD[0], height=BOARD[1], fps=FPS, shots=[{"t0": 0, "t1": tl["seconds"], "shot": "bt_board", "params": {}}], calmStride=3,
             canCanh={"w": BOARD[0], "h": BOARD[1], "cua": tl["cua"], **{k: v for k, v in (src.get("canCanh") or {}).items() if k == "vua"}})
    b["canCanh"]["vua"] = 1; b["canCanh"]["on"] = 1; b["boardView"] = {**b["boardView"], "elev": ELEV, "ten": 1, "ro": 1}
    b["calm"] = [[a, z] for a, z in board_calm(b) if not any(x < z and y > a for x, y, *_ in tl["cua"])]
    plan = work / "board.json"; plan.write_text(json.dumps(b))
    a = round(tl["sections"]["lead"][0] * FPS)
    return layer_slices(plan, "arena", work / "board", a, round(tl["seconds"] * FPS), workers)


def slow_layer(sp: dict, tl: dict, work: Path, workers: int) -> Path | None:
    """Mồi quay chậm: từ lúc trúng đòn tới hết đoạn mồi, dựng dày CHAM khung mỗi giây rồi phát ở FPS, để người lướt kịp thấy cú đánh."""
    n = sp.get("hook_ply", sp["key"])
    if n not in tl["impact"]:
        return None
    b = json.loads((work / "board.json").read_text()) | {"fps": CHAM, "calm": []}; plan = work / "mo.json"; plan.write_text(json.dumps(b))
    a, w = round(tl["impact"][n] * CHAM), hook_window(sp, tl)
    dai = round(tl["sections"]["hook"][1] * FPS) - round((tl["impact"][n] - w[0]) * FPS)
    return layer_slices(plan, "arena", work / "mo", a, min(a + max(dai, 4 * workers), int(w[1] * CHAM)), workers)


def clash_layer(workers: int) -> Path:
    """Hai Vua chạm kiếm, giống nhau ở mọi Short nên chỉ dựng một lần."""
    d = ROOT / "work" / "shorts_ql" / "clash"; d.mkdir(parents=True, exist_ok=True)
    plan = d / "clash.json"; f = round(SH.CLASH[0] * 60)
    if not (d / "layer.mp4").exists():
        plan.write_text(json.dumps({"width": W, "height": H, "fps": 60, "duration": intro.SECONDS}))
        layer_slices(plan, "intro", d, f, f + 2 * SH.CLASH[1] + SH.CLASH[2], workers)
    return d / "layer.mp4"


GIONG_DUOC_DUNG = (GIONG_KENH, GIONG_CU)


def giong_cua(sp: dict) -> str:
    return sp.get("giong") or giong_cho(sp["code"])


def kho(text: str, giong: str = GIONG_KENH) -> Path:
    khoa = text if giong == GIONG_CU else f"{giong}|{text}"      # giọng cũ giữ khóa cũ để dùng lại được bản đã thu
    return ROOT / "work/shorts_ql/giong" / f"{hashlib.sha256(khoa.encode()).hexdigest()[:16]}.wav"


def keep(x: dict, giong: str = GIONG_KENH) -> None:
    """Cất bản thu đã nghe đúng trên bản trộn, theo nội dung câu."""
    k = kho(x["text"], giong); k.parent.mkdir(parents=True, exist_ok=True)
    if Path(x["wav"]) != k:
        shutil.copy2(x["wav"], k); k.with_suffix(".json").write_text(json.dumps({"text": x["text"], "heard": x["heard"]}, ensure_ascii=False))


def voices(sp: dict, work: Path, bo: set[str]) -> list[dict]:
    """Chọn cho mỗi câu bản thu nghe rõ nhất. bo: các bản đã nghe sai khi trộn cùng nhạc và tiếng thép, không chọn lại.
    Câu nào hết bản dùng được thì thu thêm, tối đa 16 bản."""
    from season03 import sua_loi as L
    ds = [{"id": f"S{i + 1}", "new": x["text"]} for i, x in enumerate(sp["lines"])]; con, chon = list(ds), {}
    giong = giong_cua(sp); o = work / ("thu" if giong == GIONG_CU else f"thu_{giong.replace(' ', '_')}")   # đổi giọng thì thu mới, không lẫn bản cũ
    for d in ds:                                    # câu y hệt đã thu tốt ở một Short khác hay lần dựng trước thì dùng lại
        cu = kho(d["new"], giong)
        if cu.exists() and str(cu) not in bo:
            chon[d["id"]] = ((sf.info(cu).duration, 0.0, cu), json.loads(cu.with_suffix(".json").read_text())["heard"]); con.remove(d)
    for n in range(TAKES, 17, 4):
        if not con:
            break
        L.BAN_THU = n; chu: dict = {}
        thu = L.takes(con, o, giong); khop = L.hear(con, thu, o, chu)
        for d in list(con):
            tot = [c for c in thu[d["id"]] if c[1] < 0.985 and str(c[2]) not in bo and khop[c[2]] >= SH.MATCH_MIN and not SH.lost_facts(d["new"], chu[c[2]])]
            if tot:
                c = max(tot, key=lambda c: (round(khop[c[2]], 2), -c[0])); chon[d["id"]] = (c, round(khop[c[2]], 2)); con.remove(d)
    if not con:
        return [{**x, "id": d["id"], "seconds": chon[d["id"]][0][0], "wav": str(chon[d["id"]][0][2]), "heard": chon[d["id"]][1]} for d, x in zip(ds, sp["lines"])]
    raise SystemExit("không bản thu nào nghe rõ và đúng: " + " | ".join(f"{d['id']} {d['new']} => {sorted({chu[c[2]] for c in thu[d['id']]})[:3]}" for d in con))


def speak(sp: dict, src: dict, work: Path) -> list[dict]:
    """Giọng đã chọn, sau khi nghe lại từng câu trên bản trộn hoàn chỉnh. Kết quả giữ trong voice.json để khâu dựng hình dùng lại."""
    from quality_control import audio_v3 as A
    p, bo = work / "voice.json", set()
    dau = lambda: hashlib.sha256((work / "short.wav").read_bytes()).hexdigest()
    if p.exists() and (cu := json.loads(p.read_text()))["lines"] == sp["lines"] and cu.get("giong", GIONG_CU) == giong_cua(sp):
        sound(sp, cu["voice"], timeline(sp, cu["voice"], src), src, work)
        if cu.get("mix") == dau():                 # mã dựng đổi thì bản trộn đổi: phải nghe lại trước khi dựng hình (QL08 từng lọt lỗi ở đây)
            return cu["voice"]
    while True:
        vo = voices(sp, work, bo); tl = timeline(sp, vo, src)
        if not TOTAL[0] <= tl["seconds"] <= TOTAL[1]:
            raise SystemExit(f"dài {tl['seconds']:.1f} giây, cần {TOTAL[0]:.0f}-{TOTAL[1]:.0f}")
        nen = work / "nghe.m4a"                    # nghe đúng thứ tiếng sẽ nằm trong tệp giao, không phải bản WAV
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(sound(sp, vo, tl, src, work)), *intro.AUDIO, "-t", f"{tl['seconds']:.4f}", str(nen)], check=True)
        nghe = A.run_asr(nen, [{"id": x["id"], "t0": max(0, x["t"] - 0.1), "t1": min(tl["seconds"], x["t"] + x["seconds"] + 0.15)} for x in vo], work / "asr")["lines"]
        hong = [(x, h["text"]) for x, h in zip(vo, nghe) if A.accuracy(x["text"], h["text"]) < SH.MATCH_MIN or SH.lost_facts(x["text"], h["text"])]
        print(f"{sp['code']} {tl['seconds']:.1f} giây, nghe sai trên bản trộn:", [(x["id"], t) for x, t in hong], flush=True)
        if not hong:
            for x in vo:
                keep(x, giong_cua(sp))
            p.write_text(json.dumps({"lines": sp["lines"], "giong": giong_cua(sp), "mix": dau(), "voice": vo}, ensure_ascii=False, indent=1))
            return vo
        bo |= {x["wav"] for x, _ in hong}


DINH = set("con cả một của vào và để lê quang năm quân hai ba với là cùng không đã sau ở trong cho vẫn chỉ nước mà rồi nhưng thì cũng cờ bị luôn có ngay thêm "
           "đang lại trận đỡ đâu từ tới bằng các những mỗi chiếc nhà hàng bên ra xe đứng ăn đánh lấy".split())     # chữ không nên đứng cuối dòng phụ đề


GHEP = {tuple(x.split()) for x in """liên tục|hàng cuối|Quang Liêm|Lê Quang|bàn cờ|đáp trả|chiến thắng|nửa điểm|áp sát|quân trắng|quân đen|Tốt đen|Tốt trắng|Xe đen|Xe trắng
Mã đen|Mã trắng|Tượng đen|Tượng trắng|Hậu đen|Hậu trắng|Vua đen|Vua trắng|Vua cờ|lá chắn|phá nốt|xin thua|hai Tốt|thảm họa|sai lầm|lợi thế|chiếu hết|ăn lại|ăn luôn|ăn Tốt|ăn Mã|ăn Xe|ăn Tượng|ván cờ|nước cờ
bất ngờ|cân bằng|biên bản|chung kết|thế giới|cờ chớp|cờ nhanh|đối phương|đe dọa|một bước|sát đích|tới đích|phim dài|trên kênh|trọn ván|hai bên|con Tốt|con Mã|con Xe|con Tượng|chiếc Xe|vào góc|giữa bàn|lao xuống|lao lên|nhảy vào|chạy thoát|bỏ ngỏ
yếu nhất|Champions Chess|lao cả|lao vào|xông xuống|nhắm thẳng|dồn Tượng|một Tượng|hơn hẳn|hẳn một|trả hết|sụp đổ|vớt vát|táo bạo|trọn vẹn|chống trả|gay cấn|trừng phạt|rời thành|buộc phải|đứng sau|cản nổi|vì sao|báo chí|đập bàn|cơ hội|đứng yên|đánh trả|đứng ngay|tự tay|đường chạy|điểm yếu|thua cả|đang hơn|vừa đổi|không còn|không thoát|chỉ còn|chỉ có""".replace("\n", "|").split("|")}


GHEP_THUONG = {tuple(q.lower() for q in x) for x in GHEP}


def chunks(text: str, t0: float, dur: float) -> list[dict]:
    """Cắt câu thành các dòng vừa khung ở cỡ chữ lớn, ngắt ở dấu câu hoặc giữa hai cụm, không bỏ lửng "con | Xe"."""
    w = text.split(); d = ImageDraw.Draw(Image.new("RGB", (8, 8))); f = SH.font(54, "Bold")
    rong = lambda i, j: d.textlength(" ".join(w[i:j]), font=f)
    best: list[tuple[float, int]] = [(0.0, 0)] + [(1e9, 0)] * len(w)
    for j in range(1, len(w) + 1):
        for i in range(max(0, j - 10), j):
            if rong(i, j) > W - 110:
                continue
            c = best[i][0] + 2.0 + (0 if w[j - 1][-1] in ".,!?:" else 12.0 if j < len(w) and (w[j - 1].lower(), w[j].strip(".,!?:").lower()) in GHEP_THUONG else 6.0 if w[j - 1].lower() in DINH else 2.0) + (9.0 / (j - i) if j - i < 3 else 0)
            if any(q[-1] in ".!?" for q in w[i:j - 1]):
                c += 4.0
            best[j] = min(best[j], (c, i))
    cat, j = [], len(w)
    while j:
        cat.append((best[j][1], j)); j = best[j][1]
    dong = [" ".join(w[i:j]) for i, j in reversed(cat)]; tong = sum(nang(q) + 4 for q in dong)      # mỗi dòng thêm một chút để dòng ngắn không vụt qua
    dai = [dur * (nang(q) + 4) / tong for q in dong]; can = [len(q) / DOC_NHANH for q in dong]
    if sum(can) <= dur:                             # dòng nào phải đọc quá nhanh thì mượn thời gian của dòng còn dư
        thieu = sum(max(0.0, c - x) for c, x in zip(can, dai)); du = sum(max(0.0, x - c) for c, x in zip(can, dai))
        dai = [c if x < c else x - (x - c) * (thieu / du if du else 0.0) for c, x in zip(can, dai)]
    else:                                           # cả câu đọc nhanh: chia đều tốc độ
        dai = [dur * c / sum(can) for c in can]
    t, out = t0, []
    for q, x in zip(dong, dai):
        e = min(t + x, t0 + dur); out.append({"t0": round(t, 3), "t1": round(e, 3), "text": q}); t = e
    return out


def captions(vo: list[dict], tl: dict) -> list[dict]:
    cs = [{**c, "in": v["s"]} for v in vo for c in chunks(v["text"], v["t"], v["seconds"] + 0.2)]       # dòng cuối nán lại tới sát câu sau
    for c, sau in zip(cs, [*cs[1:], None]):
        c["t1"] = round(min(c["t1"], sau["t0"] if sau else 1e9, tl["sections"][c["in"]][1]), 3)
    return cs


def hook_window(sp: dict, tl: dict) -> list[float]:
    """Cận cảnh dùng làm mồi: mặc định là nước chính, hook_ply để chọn cú ăn quân khác khi mồi không nên lộ đáp án."""
    n = sp.get("hook_ply", sp["key"]); p = tl["plies"][n][0]; c = next(c for c in tl["cua"] if abs(c[2] - p) < 2e-3)
    return [max(c[0], tl["impact"][n] - 0.6) if n in tl["impact"] else c[0], *c[1:]]      # vào thẳng nhịp vung tay, không chờ quân đi tới


def sound(sp: dict, vo: list[dict], tl: dict, src: dict, work: Path) -> Path:
    ep = replay(load(f"work/episodes/{sp['code']}/episode.json"), tl, sp["from"]) | {"piece_set": "steel", "intro_s": 1}
    T, n = tl["seconds"], int(tl["seconds"] * S.SR)
    ev = {e["ply"]: e for e in load(f"work/episodes/{sp['code']}/v3/timeline.json")["events"]}
    va = {k: a + ev[k]["impact_time"] - ev[k]["start_time"] for k, (a, _) in tl["plies"].items() if ev[k].get("captured_piece_id")}
    st = mixer.stems(ep, [], impact_at=va)
    voice, bed, fx = np.zeros(n), np.asarray(st["bed_dry"][:n], float), np.asarray(st["sfx"][:n], float)
    a, z = tl["sections"]["hook"]; w = hook_window(sp, tl)
    dau = np.asarray(st["sfx"][int(w[0] * S.SR):int((w[0] + z - a) * S.SR)], float); dau[-4800:] *= np.linspace(1, 0, 4800); intro._put(fx, dau, 0.0, 1.0)
    t1 = tl["sections"]["clash"][0]; k = 1.7
    cut = lambda x, t, s: np.asarray(x[int(t * S.SR):int((t + s) * S.SR)], float)
    e = cut(intro.effects(), SH.CLASH[0], k); e *= np.minimum(1, np.linspace(k, 0, len(e)) / 1.1)
    c = cut(intro.score(), SH.CLASH[0], 0.78); c[-2400:] *= np.linspace(1, 0, 2400)
    intro._put(fx, e, t1, 0.55); intro._put(fx, c, t1, 0.4)
    for v in vo:
        y, sr = sf.read(v["wav"])
        if sr != S.SR:
            y = np.interp(np.arange(int(len(y) * S.SR / sr)) * sr / S.SR, np.arange(len(y)), y)
        intro._put(voice, y / (np.sqrt((y[np.abs(y) > 0.02] ** 2).mean()) + 1e-9) * 0.13, v["t"], 1.0)
    f32 = lambda x: x.astype(np.float32)
    nen = mixer.duck(0.6 * f32(bed), f32(voice), depth_db=9.0) + mixer.duck(0.75 * f32(fx), f32(voice), depth_db=10.0); mix = voice + nen
    sf.write(work / "nen.wav", nen / max(1.0, np.abs(nen).max() / 0.98), S.SR, subtype="FLOAT")      # phần không có giọng, để đo nhịp tiếng thép
    m = int(0.4 * S.SR); mix[-m:] *= np.linspace(1, 0, m)
    sf.write(work / "raw.wav", mix / max(1.0, np.abs(mix).max() / 0.98), S.SR, subtype="FLOAT")
    print(json.dumps(mixer.master_for_aac(work / "raw.wav", work / "short.wav")))
    return work / "short.wav"


def grab(video: Path, i: int, size=LAYER) -> Image.Image:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, i / FPS - 1e-3):.4f}", "-i", str(video), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    return Image.frombuffer("RGB", size, raw)


def backdrop(ban: Image.Image) -> Image.Image:
    im = ban.resize((1774, 1920)).crop((347, 0, 1427, 1920)).filter(ImageFilter.GaussianBlur(30)).point(lambda v: int(v * 0.45)).convert("RGBA")
    SH.shade(im, 0, 520, 0.8, 0.15); SH.shade(im, 1500, H, 0.0, 0.55)
    return im.convert("RGB")


def compose(sp: dict, tl: dict, caps: list[dict], layer: Path, clash: Path, cham: Path | None, wav: Path, work: Path, out: Path) -> None:
    g, sec = game(sp["code"]), tl["sections"]
    f0, N = round(sec["lead"][0] * FPS), round(tl["seconds"] * FPS)
    w = hook_window(sp, tl); ha, hz = round(w[0] * FPS) - f0, round(w[1] * FPS) - f0 - 1
    nb = round(sec["hook"][1] * FPS)
    ban = lambda f: f.crop((0, 0, *BOARD))
    can = lambda f: f.crop((0, BOARD[1], BOARD[0], 2 * BOARD[1]))
    nen = backdrop(ban(grab(layer, 0)))
    mask = np.full((BOARD[1], BOARD[0]), 255, np.uint8); k = np.clip((np.arange(SH.FADE) - 14) / (SH.FADE - 14), 0, 1) * 255
    mask[:SH.FADE] = k.astype(np.uint8)[:, None]; mask = Image.fromarray(mask)
    vi_tri, chu = [], {}
    note = lambda where, s, box, **kw: vi_tri.append({"where": where, "text": s, "box": box, **kw})
    giong = json.loads((work / "timeline.json").read_text())["voice"]; doan = [i for i, v in enumerate(giong) if v["s"] in ("lead", "ask", "answer")]
    for k in ("hook", *doan, "end"):
        cau = heading(sp, k if isinstance(k, int) else 0)
        a = Image.new("RGBA", (W, H))
        note(k, "CỜ VUA 3D", SH.text(a, "—  CỜ VUA 3D  —", 118, 54, (226, 205, 150), "ExtraBold", 3), decor=True)
        if k == "end":
            for s, y in zip(sp["titles"]["end"], (290, 420), strict=True):
                note(k, s, SH.text(a, s, y, 118))
        else:
            note(k, *names(a, g))
            note(k, cau, SH.text(a, cau, TITLE_Y, 82))
        chu[k] = a
    ten = Image.new("RGBA", (W, H)); note("clash", "CỜ VUA 3D", SH.text(ten, "CỜ VUA 3D", 1380, 116, stroke=9))
    bia = Image.open(ROOT / "seo/hub_quang_liem" / sp["code"] / f"{sp['code']}.jpg").convert("RGB"); bia = bia.resize((1000, round(bia.height * 1000 / bia.width)), Image.LANCZOS)
    the = Image.new("RGBA", (W, H)); y = 640; ImageDraw.Draw(the).rounded_rectangle((32, y - 8, 1048, y + bia.height + 8), 18, fill=SH.VANG); the.paste(bia, (40, y))
    note("end", "ảnh bìa phim dài", [32, y - 8, 1048, y + bia.height + 8], decor=True)
    note("end", sp["titles"]["end_pill"], SH.pill(the, sp["titles"]["end_pill"], y + bia.height + 90))
    for c in caps:
        c["im"] = Image.new("RGBA", (W, H)); note("caption", c["text"], SH.pill(c["im"], c["text"], 540 if c["in"] == "end" else CAP_Y))
    (work / "layout.json").write_text(json.dumps(vi_tri, ensure_ascii=False, indent=1))
    tam = out.with_suffix(".part.mp4")
    wr = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
                           "-map", "0:v", "-map", "1:a", "-vf", "setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", *intro.VIDEO, *intro.AUDIO, "-t", f"{tl['seconds']:.4f}", "-movflags", "+faststart", str(tam)], stdin=subprocess.PIPE)
    n = 0

    def put(im: Image.Image) -> None:
        nonlocal n
        for c in caps:
            if c["t0"] <= n / FPS < c["t1"]:
                im.alpha_composite(c["im"])
        wr.stdin.write(im.convert("RGB").tobytes()); n += 1

    def stage(pic: Image.Image, k: str | int) -> Image.Image:
        im = nen.copy(); im.paste(pic, (0, SH.BOARD_Y), mask); im = im.convert("RGBA"); im.alpha_composite(chu[k])
        return im
    # mở đầu: cận cảnh đòn quyết định, lấy lại từ lớp bàn; hết cửa sổ thì giữ khung cuối và tiến gần dần
    clip = [can(f) for i, f in enumerate(SH.frames(layer, LAYER)) if ha <= i <= hz]
    if cham:
        clip = clip[:round((tl["impact"][sp.get("hook_ply", sp["key"])] - w[0]) * FPS)] + [can(f) for f in SH.frames(cham, LAYER)]
    for i in range(nb):
        f = clip[min(i, len(clip) - 1)]; z = 1 + 0.05 * i / nb; m = (BOARD[0] * (1 - 1 / z) / 2, BOARD[1] * (1 - 1 / z) / 2)
        put(stage(f.transform(BOARD, Image.AFFINE, (1 / z, 0, m[0], 0, 1 / z, m[1]), Image.BICUBIC), "hook"))
    for i, f in enumerate(x for j, x in enumerate(SH.frames(clash, (W, H))) if j >= 2 * SH.CLASH[1] or j % 2 == 0):
        im = f.convert("RGBA")
        if i >= SH.CLASH[1]:
            im.alpha_composite(ten)
        put(im)
    if n != f0:
        raise RuntimeError(f"mở đầu và intro: {n} khung, cần {f0}")
    a, z = sec["ask"]; cuoi = None
    for f in SH.frames(layer, LAYER):
        t = n / FPS; k = next(k for k in SECTIONS[1:] if t < sec[k][1] - 1e-6)
        gan = any(x - 1e-6 <= t < y - 1e-6 for x, y, *_ in tl["cua"])
        if k == "end":
            cuoi = cuoi or backdrop(ban(f)); im = cuoi.convert("RGBA"); im.alpha_composite(chu[k])
            u = min(1, (t - sec["end"][0] + 1 / FPS) / 0.3); im.alpha_composite(the, (0, round(900 * (1 - u) ** 3)))
        else:
            i = next((i for i in reversed(doan) if giong[i]["s"] == k and t >= giong[i]["t"] - 0.1), next(i for i in doan if giong[i]["s"] == k))
            im = stage(can(f) if gan else ban(f), i)
        if k == "ask":
            ImageDraw.Draw(im).rectangle((0, SH.BOARD_Y + BOARD[1], W * (1 - (t - a) / (z - a)), SH.BOARD_Y + BOARD[1] + 14), fill=SH.VANG)
        put(im)
    if n != N:
        raise RuntimeError(f"{n} khung, cần {N}")
    wr.stdin.close()
    if wr.wait():
        raise RuntimeError("ffmpeg")
    tam.replace(out)


def shrink(goc: Path, seconds: float, out: Path) -> None:
    """Bản giao: nén hai lượt cho vừa mức tải lên Drive. Âm thanh giữ nguyên."""
    v = int((MAX_BYTES * 8 / seconds - 200_000) * 0.985); log = str(goc.with_suffix(".pass"))
    x = ["-c:v", "libx264", "-preset", "slow", "-tune", "animation", "-b:v", str(v), "-maxrate", str(v * 4), "-bufsize", str(v * 6), *intro.VIDEO[6:]]
    dau = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(goc), *x, "-passlogfile", log]
    subprocess.run([*dau, "-pass", "1", "-an", "-f", "null", "-"], check=True)
    tam = out.with_suffix(".part.mp4")
    subprocess.run([*dau, "-pass", "2", "-c:a", "copy", "-movflags", "+faststart", str(tam)], check=True)
    if tam.stat().st_size > MAX_BYTES * 1.03:
        raise RuntimeError(f"bản giao nặng {tam.stat().st_size} byte")
    tam.replace(out)


def thumbnail(sp: dict, layer: Path, tl: dict, out: Path) -> None:
    """Ảnh bìa dọc: khung cận cảnh lúc ra đòn, tên danh thủ Việt Nam trên cùng, rồi câu móc."""
    w = hook_window(sp, tl); n = sp.get("hook_ply", sp["key"]); f = grab(layer, round((tl["impact"][n] + 0.12 if n in tl["impact"] else w[0] + sp.get("cover", 1.15)) * FPS) - round(tl["sections"]["lead"][0] * FPS))
    im = backdrop(f.crop((0, 0, *BOARD))); can = f.crop((0, BOARD[1], BOARD[0], 2 * BOARD[1])).resize((1300, 1406), Image.LANCZOS).crop((110, 0, 1190, 1406))
    mask = np.full((1406, W), 255, np.uint8); k = np.clip(np.arange(160) / 160, 0, 1) * 255
    mask[:160] = k.astype(np.uint8)[:, None]; mask[-160:] = k[::-1].astype(np.uint8)[:, None]
    im.paste(can, (0, 400), Image.fromarray(mask)); im = im.convert("RGBA"); SH.shade(im, 0, 620, 0.85, 0.0)
    SH.text(im, "LÊ QUANG LIÊM", 270, 132)
    SH.text(im, sp["titles"]["hook"], 420, 104, (255, 255, 255))
    im.convert("RGB").save(out, quality=90)


def build(sp: dict, out: Path, workers: int, voice_only: bool = False) -> None:
    if out.exists():
        raise FileExistsError(out)
    if bad := errors(sp):
        raise SystemExit("kịch bản chưa dùng được:\n- " + "\n- ".join(bad))
    work = out.with_suffix(""); work.mkdir(parents=True, exist_ok=True)
    (work / "spec.json").write_text(json.dumps(sp, ensure_ascii=False, indent=1))
    src = source(sp["code"])
    vo = speak(sp, src, work)
    if voice_only:
        return
    tl = timeline(sp, vo, src); caps = captions(vo, tl); wav = work / "short.wav"          # đúng bản trộn mà speak() vừa nghe duyệt
    (work / "timeline.json").write_text(json.dumps(tl | {"voice": vo}, ensure_ascii=False, indent=1))
    print(json.dumps({"seconds": tl["seconds"], "sections": tl["sections"], "cua": tl["cua"]}), flush=True)
    clash = clash_layer(workers); layer = board_layer(sp, tl, src, work, workers)
    goc = work / "goc.mp4"
    compose(sp, tl, caps, layer, clash, slow_layer(sp, tl, work, workers), wav, work, goc); shrink(goc, tl["seconds"], out)
    thumbnail(sp, layer, tl, out.with_suffix(".jpg"))
    out.with_suffix(".srt").write_text(srt(caps))
    (work / "film.json").write_text(json.dumps({"sha256": hashlib.sha256(out.read_bytes()).hexdigest()}))
    (work / "captions.json").write_text(json.dumps([{k: c[k] for k in ("t0", "t1", "text")} for c in caps], ensure_ascii=False, indent=1))
    print(json.dumps({"out": str(out), "seconds": tl["seconds"]}))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4); ap.add_argument("--check", action="store_true"); ap.add_argument("--voice", action="store_true")
    a = ap.parse_args(); sp = json.loads(Path(a.spec).read_text())
    if a.check:
        bad = errors(sp); print("\n".join(bad) or "ổn"); raise SystemExit(bool(bad))
    build(sp, Path(a.out).resolve(), a.workers, a.voice)


if __name__ == "__main__":
    main()
