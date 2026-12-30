"""QA cho Short trailer dọc 30-55 giây (cinematic_engine/trailer.py), đo và chấm trên đúng tệp giao. Cùng luật với qa_short: mọi cổng đo
phải đạt, mọi hạng mục từ 7/10 trở lên, khung hình lấy theo luật cố định, mỗi bản dựng chỉ chấm một lần.

    COVUA_SEASON=QL CLAUDE_QUA_PHIEN=1 python -m quality_control.qa_trailer --spec hub_quang_liem/shorts/QL01.json --video work/shorts_ql/QL01.mp4
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import chess

from cinematic_engine import short as SH
from cinematic_engine import trailer as T
from quality_control import qa as Q
from quality_control import qa_short as QS

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = QS.CATEGORIES | {
    "hook": "ba giây đầu: cú ra đòn cận cảnh và câu móc, có muốn xem tiếp không",
    "board": "bàn cờ: nhận ra từng quân, ô và tọa độ rõ, vệt nước đi rõ",
    "climax": "cao trào: nước quyết định và cú ăn quân (qua các khung 'impact')",
}
SYSTEM = QS.SYSTEM.replace(
    "dài khoảng 15 giây: câu đố trên bàn cờ thép 3D, intro rất ngắn, lời giải, cận cảnh Vua bị chiếu hết ngã xuống, mời xem video dài",
    "dài 30 đến 55 giây, là trailer cho một video dài: cận cảnh đòn quyết định làm mồi, intro rất ngắn, dẫn vào thế cờ trên bàn thép 3D, "
    "dừng lại hỏi người xem đi nước nào, lời giải có cận cảnh, mời xem video dài")
NAMES = {"hook": "mồi: cận cảnh đòn quyết định", "clash": "intro ngắn", "lead": "dẫn vào thế cờ", "ask": "dừng hỏi", "answer": "lời giải", "end": "mời xem phim dài"}


def picks(tl: dict) -> list[tuple[str, float]]:
    """Luật lấy khung: giữa mỗi đoạn; sáu mốc cách đều; mỗi cận cảnh ba khung quanh lúc trúng đòn (trước 0,36, sau 0,14 và 0,74 giây; nước đi dài thì đếm từ đầu nước đi là chưa tới cú đánh); hai khung cỡ điện thoại."""
    t = tl["seconds"]
    out = [("section", (a + b) / 2) for a, b in sorted(tl["sections"].values())] + [("even", t * (i + 0.5) / 6) for i in range(6)]
    for c in tl["cua"][:2]:
        don = [x for x in tl.get("impact", {}).values() if c[0] < x < c[1]]
        out += [("impact", don[0] + d) for d in (-0.36, 0.14, 0.74)] if don else [("impact", c[2] + d) for d in (0.6, 1.1, 1.7)]
    return [(k, min(x, t - 0.1)) for k, x in out + [("phone", t * 0.2), ("phone", t * 0.65)]]


def replay_errors(sp: dict, tl: dict, work: Path) -> list[str]:
    """Kế hoạch hình của Short so với ván: cùng nước, đúng thứ tự, thế cờ sau từng nước khớp khi đi lại bằng python-chess."""
    an, plan, b, bad = T.load(f"evidence/analysis/{T.game(sp['code'])['id']}.json"), json.loads((work / "board.json").read_text()), chess.Board(), []
    for p, x in zip(plan["plies"], an["plies"]):
        b.push_san(x["san"])
        if p["san"] != x["san"] or b.board_fen() != p["fen_after"].split()[0]:
            bad.append(f"nước {p['ply']}: {p['san']} khác biên bản {x['san']}")
    di = [p for p in plan["plies"] if p["t0"] >= 0]
    if [p["ply"] for p in di] != sorted(int(k) for k in tl["plies"]) or any(x["t1"] > y["t0"] for x, y in zip(di, di[1:])):
        bad.append("thứ tự hoặc nhịp nước đi sai")
    return bad


def gates(sp: dict, tl: dict, video: Path, work: Path) -> dict:
    from quality_control import audio_v3 as A
    pr = Q.probe(video); v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    n, dai, nang = round(tl["seconds"] * T.FPS), float(pr["format"]["duration"]), video.stat().st_size
    out = {"container": {"pass": (v["width"], v["height"], v["codec_name"], a["codec_name"], int(v["nb_frames"])) == (T.W, T.H, "h264", "aac", n)
                         and abs(dai - tl["seconds"]) < 0.06 and T.TOTAL[0] <= dai <= T.TOTAL[1] and nang < 7_000_000,
                         "size": [v["width"], v["height"]], "frames": int(v["nb_frames"]), "seconds": dai, "bytes": nang}}
    err = replay_errors(sp, tl, work); out["moves"] = {"pass": not err, "wrong": err}
    err = T.errors(sp); out["chess_text"] = {"pass": not err, "wrong": err}
    layout = json.loads((work / "layout.json").read_text()); bad = QS.unsafe([q for q in layout if not q.get("decor")])
    out["safe_area"] = {"pass": not bad, "texts": len(layout), "outside": bad}
    caps = json.loads((work / "captions.json").read_text()); cps = [round(len(c["text"]) / (c["t1"] - c["t0"]), 1) for c in caps]
    out["captions"] = {"pass": max(cps) <= 21 and all(x["t1"] <= y["t0"] + 1e-6 for x, y in zip(caps, caps[1:])), "chars_per_second": cps}
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = err[err.rindex("Summary:"):]; num = lambda k: float(tail.split(k)[1].split()[0])
    lufs, peak, clip = num("I:"), num("Peak:"), A.clipped_samples(video)
    out["loudness"] = {"pass": abs(lufs + 14) <= 1 and peak <= -1 and clip == 0, "lufs": lufs, "true_peak_db": peak, "clipped": clip}
    vo = tl["voice"]
    r = A.run_asr(video, [{"id": x["id"], "t0": max(0, x["t"] - 0.1), "t1": min(tl["seconds"], x["t"] + x["seconds"] + 0.15)} for x in vo], work / "asr")
    if r.get("skipped"):
        out["speech"] = {"pass": None, "skipped": r["skipped"]}
    else:
        rows = [{"id": x["id"], "text": x["text"], "heard": h["text"], "match": round(A.accuracy(x["text"], h["text"]), 2), "facts_lost": SH.lost_facts(x["text"], h["text"])}
                for x, h in zip(vo, r["lines"])]
        out["speech"] = {"pass": all(q["match"] >= SH.MATCH_MIN and not q["facts_lost"] for q in rows), "lines": rows}
    ev = {e["ply"]: e for e in T.load(f"work/episodes/{sp['code']}/v3/timeline.json")["events"]}
    hits = [{"what": f"ăn quân, nửa nước {k}", "t": round(x[0] + ev[int(k)]["impact_time"] - ev[int(k)]["start_time"], 3)} for k, x in tl["plies"].items() if ev[int(k)].get("captured_piece_id")]
    hits += [{"what": "hai Vua chạm kiếm", "t": round(tl["sections"]["clash"][0] + SH.CLASH[1] / T.FPS, 3)}]
    # nhịp đo trên phần nhạc và tiếng động của chính bản trộn, vì phụ âm của giọng cũng là một cú vọt âm cao; nghe được hay không thì đo trên tệp giao
    rows = A.sfx_sync(A.decode(work / "nen.wav"), hits); ro = A.sfx_sync(A.decode(video), hits); gan = {round(c[2], 3) for c in tl["cua"]}
    for q, h, m in zip(rows, hits, ro):
        q["heard_in_mix"] = m["found"]                      # tiếng ở cận cảnh phải nghe rõ; tiếng trên bàn lúc đang đọc có thể chìm dưới giọng, chỉ xét nhịp
        q["close"] = "kiếm" in h["what"] or any(round(tl["plies"][k][0], 3) in gan for k in tl["plies"] if h["what"].endswith(f" {k}"))
    out["sync"] = {"pass": all(q["found"] and q["heard_in_mix"] and -60 <= q["offset_ms"] <= 60 for q in rows if q["close"]), "hits": rows}
    return out


def judge(sp: dict, tl: dict, video: Path, work: Path) -> dict:
    from commentary import claude_client as cc
    d = work / "qa"; d.mkdir(parents=True, exist_ok=True); ds = picks(tl); g = T.game(sp["code"])
    content: list = [{"type": "text", "text": "Hạng mục cần chấm:\n" + "\n".join(f"- {k}: {v}" for k, v in CATEGORIES.items())}]
    for i, (k, t) in enumerate(ds):
        f = d / f"{i:02d}_{k}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={'360:640' if k == 'phone' else '720:1280'}:flags=lanczos", "-q:v", "3", str(f)], check=True)
        content += [{"type": "text", "text": f"Khung {i} ({k}, t={t:.2f}s):"}, cc.image_block(f)]
    doan = "\n".join(f"- {a:.1f}-{b:.1f}s: {NAMES[k]}" for k, (a, b) in sorted(tl["sections"].items(), key=lambda q: q[1]))
    loi = "\n".join(f"- {v['t']:.1f}s: {v['text']}" for v in tl["voice"])
    nuoc = ", ".join(f"{p['san']} ({'Trắng' if p['ply'] % 2 else 'Đen'})" for p in json.loads((work / "board.json").read_text())["plies"] if p["t0"] >= 0)
    content.append({"type": "text", "text": f"Ván: {g['white']} (Trắng) – {g['black']} (Đen), {g['event_vi']} {g['date'][:4]}, kết quả {g['result']}.\nCác nước trên hình: {nuoc}.\n\n"
                                            f"Lời đọc tiếng Việt (có nhạc và tiếng thép):\n{loi}\n\nCác đoạn:\n{doan}\n\nChấm từng hạng mục."})
    try:
        data, r = cc.ask_json("vision_qa_trailer", SYSTEM, content, QS.SCHEMA, max_tokens=16000, effort="medium", label=f"vision_qa_trailer:{sp['code']}")
    except (cc.ApiUnavailable, cc.BudgetExceeded, cc.Truncated) as e:
        return {"skipped": str(e)[:300]}
    return {**data, "model": r.model, "cost_usd": r.cost_usd, "frames": [{"kind": k, "t": round(t, 2)} for k, t in ds]}


def run(sp: dict, video: Path, vision: bool = True) -> dict:
    work = video.with_suffix(""); sha = hashlib.sha256(video.read_bytes()).hexdigest()
    if json.loads((work / "spec.json").read_text()) != sp:
        raise SystemExit("kịch bản đã đổi sau khi dựng phim này: dựng lại rồi mới QA")
    if json.loads((work / "film.json").read_text())["sha256"] != sha:
        raise SystemExit("tệp phim không phải bản mà thư mục dựng này tạo ra")
    p = ROOT / "evidence" / "hub_quang_liem" / "shorts" / f"{video.stem}.json"; p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and (cu := json.loads(p.read_text())).get("scores"):
        raise SystemExit(f"{p.name}: {'phim này' if cu['sha256'] == sha else 'một bản khác cùng tên'} đã chấm rồi")
    tl = json.loads((work / "timeline.json").read_text()); g = gates(sp, tl, video, work)
    j = judge(sp, tl, video, work) if vision and all(v["pass"] is True for v in g.values()) else {"skipped": "chưa chấm: cổng đo chưa đạt đủ hoặc tắt phần nhìn"}
    sc = QS.final_scores(j); ver, bad = QS.verdict(g, sc)
    out = {"ep": sp["code"], "kind": "short_trailer", "video": video.name, "sha256": sha, "minimum": QS.MINIMUM, "verdict": ver, "failed": bad, "mean": round(sum(v["score"] for v in sc.values()) / len(sc), 2) if sc else None,
           "gates": g, "scores": sc, "judge": {k: v for k, v in j.items() if k != "scores"}}
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--video", required=True); ap.add_argument("--vision", type=int, default=1)
    a = ap.parse_args(); r = run(json.loads(Path(a.spec).read_text()), Path(a.video).resolve(), bool(a.vision))
    print(json.dumps({"ep": r["ep"], "verdict": r["verdict"], "failed": r["failed"], "mean": r["mean"], "gates": {k: v["pass"] for k, v in r["gates"].items()},
                      "scores": {k: v["score"] for k, v in (r["scores"] or {}).items()}, "judge": r["judge"].get("skipped")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
