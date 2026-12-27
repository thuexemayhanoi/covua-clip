"""QA cho Short dọc 9:16 (cinematic_engine/short.py). Phần đo được thì đo; phần nhìn do giám khảo chấm từ các khung lấy theo luật cố
định bên dưới, không ai chọn khung đẹp. Đạt khi mọi cổng đo đều đạt và mọi hạng mục từ 7/10 trở lên (mức chủ repo đặt).

    COVUA_SEASON=S03 CLAUDE_QUA_PHIEN=1 python -m quality_control.qa_short --spec season03/shorts/WCL099.json --video work/shorts/WCL099.mp4

Chưa có câu trả lời của giám khảo thì verdict là INCOMPLETE. Mỗi bản dựng chỉ chấm một lần.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
from pathlib import Path

import chess
import numpy as np

from cinematic_engine import short as SH
from quality_control import qa as Q
from quality_control.qa_v3 import SESSION_BIAS

ROOT = Path(__file__).resolve().parents[1]
MINIMUM = 7.0
CATEGORIES = {
    "hook": "ba giây đầu: hiểu ngay câu đố là gì, có muốn xem tiếp không",
    "board": "bàn cờ: nhận ra từng quân, Vua bị vây ở đâu, ô và tọa độ rõ, vệt nước đi rõ",
    "characters_3d": "quân thép 3D: hình khối, chi tiết giáp, vật liệu, nhận ra vai trò quân",
    "climax": "cao trào: nước chiếu hết và cú ngã của Vua thua (qua các khung 'fall')",
    "camera": "máy quay: góc, cỡ cảnh, quân chính không bị che hay cắt mất",
    "lighting": "ánh sáng và vật liệu",
    "composition": "bố cục khung dọc: cân đối, không trống trải, không chật, phân cấp thị giác",
    "mobile": "đọc được trên điện thoại cầm dọc (chấm trên các khung 'phone' 360x640)",
    "commentary": "lời đọc (văn bản kèm theo): đúng cờ, gọn, tiếng Việt tự nhiên, kéo người xem",
    "subtitles": "phụ đề và chữ lớn: cỡ chữ, tương phản, vị trí, không đè lên quân cờ",
    "editing": "dựng: nhịp cắt theo danh sách đoạn kèm theo, chuyển cảnh, thứ tự câu đố, intro ngắn, lời giải, mời xem",
}
# Độ rộng tay của giám khảo trong phiên, đo trên phim dài (session_judge_bias.json), được trừ đi như ở phim dài. "hook" chưa đo
# nên trừ bằng mức cao nhất trong các mục đã đo, không kể "mobile". Luật này chốt trước khi có điểm.
BIAS_KEY = {"board": "board_2d", "climax": "combat"}
SYSTEM = (
    "Bạn là giám khảo độc lập, khó tính, chấm video ngắn (Short) về cờ vua cho YouTube theo chuẩn kênh chuyên nghiệp. Video dọc 9:16, "
    "xem trên điện thoại, dài khoảng 15 giây: câu đố trên bàn cờ thép 3D, intro rất ngắn, lời giải, cận cảnh Vua bị chiếu hết ngã xuống, "
    "mời xem video dài. Giao diện YouTube đè lên khoảng 190 điểm ảnh trên cùng, 390 điểm ảnh dưới cùng và 190 điểm ảnh bên phải ở nửa dưới "
    "(trên khung 1080x1920). Chấm 0-10 từng hạng mục dựa CHỈ trên những gì thấy trong khung hình và văn bản được cung cấp. 10 = ngang các "
    "kênh Short cờ vua hàng đầu; 8.5 = đủ chất lượng phát hành; dưới 7 = lỗi rõ. Nêu lỗi cụ thể cho mọi hạng mục dưới 9. Không khen chung chung."
)
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["scores", "summary"],
    "properties": {"summary": {"type": "string"}, "scores": {
        "type": "object", "additionalProperties": False, "required": list(CATEGORIES),
        "properties": {k: {"type": "object", "additionalProperties": False, "required": ["score", "issues"], "properties": {
            "score": {"type": "number"}, "issues": {"type": "array", "items": {"type": "string"}}}} for k in CATEGORIES}}},
}


def seen_hits(sp: dict, video: Path) -> dict[str, float]:
    """Đo trên hình, không dựa vào hằng số của bộ dựng: khung chớp sáng lúc hai Vua chạm kiếm, và khung Vua thua hết đổ."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vf", "scale=270:480,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 480, 270).astype(np.float32); c = SH.cuts(sp)
    a, z = c["clash"]; sang = np.diff(v[a:z].mean((1, 2))); chop = a + 1 + int(sang.argmax())
    a, z = c["close"]; dong = np.abs(np.diff(v[a:min(z, a + 75), 130:340], axis=0)).mean((1, 2))      # bỏ vùng chữ; Vua đổ xong trong 2,5 giây đầu
    dinh = int(np.convolve(dong, np.ones(5) / 5, "same").argmax()); im = dinh + int((dong[dinh:] < 0.3 * dong[dinh]).argmax())
    return {"hai Vua chạm kiếm": chop / SH.FPS, "Vua thua chạm đất": (a + im) / SH.FPS}


def unsafe(layout: list[dict]) -> list[str]:
    """Các dòng chữ quan trọng nằm dưới giao diện của YouTube. Phần trang trí (decor) được phép bị che, và báo riêng."""
    s, bad = SH.SAFE, []
    for q in layout:
        x0, y0, x1, y1 = q["box"]
        if y0 < s["top"] or y1 > s["bottom"] or x0 < 0 or x1 > SH.W or (y1 > s["right_from"] and x1 > s["right"]):
            bad.append(f"{q['where']}: {q['text']} {q['box']}")
    return bad


def picks(sp: dict) -> list[tuple[str, float]]:
    """Luật lấy khung: giữa mỗi đoạn; sáu mốc cách đều; ngay sau khi Hậu tới ô và 0,7 rồi 1,4 giây sau đó; hai khung cỡ điện thoại."""
    T, roi = sp["seconds"], landing(sp)
    out = [("section", (a + b) / 2 / SH.FPS) for a, b in SH.cuts(sp).values()]
    out += [("even", T * (i + 0.5) / 6) for i in range(6)] + [("fall", roi + d) for d in (0.15, 0.7, 1.4)]
    return [(k, min(t, T - 0.1)) for k, t in out + [("phone", T * 0.1), ("phone", T * 0.65)]]


def landing(sp: dict) -> float:
    """Giây trên Short lúc quân chiếu hết tới ô."""
    b = json.loads((ROOT / "work" / "episodes" / sp["ep"] / "v3" / "battle.json").read_text())
    p = SH.mating_ply(sp, b)
    return SH.cuts(sp)["move"][0] / SH.FPS + p["t1"] - sp["move"]["from"]


def gates(sp: dict, video: Path, work: Path) -> dict:
    from quality_control import audio_v3 as A
    pr = Q.probe(video); v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    n = round(sp["seconds"] * SH.FPS)
    out = {"container": {"pass": (v["width"], v["height"], v["codec_name"], a["codec_name"], int(v["nb_frames"])) == (SH.W, SH.H, "h264", "aac", n)
                         and abs(float(pr["format"]["duration"]) - sp["seconds"]) < 0.06,
                         "size": [v["width"], v["height"]], "frames": int(v["nb_frames"]), "seconds": float(pr["format"]["duration"])}}
    mates = list(SH.answers(sp["fen"]).values()); che = SH.hidden_action(sp)
    out["puzzle"] = {"pass": len(mates) == 1 and sp["answer"] in mates[0], "mates_in_one": mates}
    out["action_visible"] = {"pass": not che, "covered_squares": che}
    layout = json.loads((work / "layout.json").read_text()); bad = unsafe([q for q in layout if not q.get("decor")])
    out["safe_area"] = {"pass": not bad, "texts": len(layout), "outside": bad, "decor_covered": unsafe([q for q in layout if q.get("decor")])}
    err = SH.text_errors(sp) + SH.source_errors(sp); SH.mating_ply(sp, json.loads((ROOT / "work" / "episodes" / sp["ep"] / "v3" / "battle.json").read_text()))
    out["chess_text"] = {"pass": not err, "wrong": err}
    caps = json.loads((work / "captions.json").read_text())
    cps = [round(len(c["text"]) / (c["t1"] - c["t0"]), 1) for c in caps]
    out["captions"] = {"pass": max(cps) <= 21 and all(x["t1"] <= y["t0"] + 1e-6 for x, y in zip(caps, caps[1:])), "chars_per_second": cps}
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tail = err[err.rindex("Summary:"):]; num = lambda k: float(tail.split(k)[1].split()[0])
    lufs, peak, clip = num("I:"), num("Peak:"), A.clipped_samples(video)
    out["loudness"] = {"pass": abs(lufs + 14) <= 1 and peak <= -1 and clip == 0, "lufs": lufs, "true_peak_db": peak, "clipped": clip}
    r = A.run_asr(video, [{"id": x["id"], "t0": max(0, x["t"] - 0.1), "t1": min(sp["seconds"], x["t"] + x["slot"])} for x in sp["voice"]], work / "asr")
    if r.get("skipped"):
        out["speech"] = {"pass": None, "skipped": r["skipped"]}
    else:
        rows = [{"id": x["id"], "text": x["text"], "heard": h["text"], "match": round(A.accuracy(x["text"], h["text"]), 2),
                 "facts_lost": SH.lost_facts(x["text"], h["text"])} for x, h in zip(sp["voice"], r["lines"])]
        out["speech"] = {"pass": all(q["match"] >= SH.MATCH_MIN and not q["facts_lost"] for q in rows), "lines": rows}     # ô cờ, quân, phe và số phải nghe đúng từng chữ
    rows = A.sfx_sync(A.decode(video), [{"what": k, "t": round(t, 3)} for k, t in seen_hits(sp, video).items()])
    # mốc lấy từ hình: chớp sáng chính xác tới một khung; "hết đổ" chậm hơn lúc chạm đất vài khung nên cho tiếng tới sớm hơn 0,12 giây
    ok = [r["found"] and (-40 if "kiếm" in r["what"] else -120) <= r["offset_ms"] <= 60 for r in rows]
    out["sync"] = {"pass": all(ok), "hits": rows}
    return out


def score(key: str, raw: float) -> float:
    b = json.loads(SESSION_BIAS.read_text())["bias"]
    k = BIAS_KEY.get(key, key)
    off = b[k] if k in b else max(v for q, v in b.items() if q != "mobile")
    return math.floor((raw - max(0.0, off)) * 100 + 1e-6) / 100


def judge(sp: dict, video: Path, work: Path) -> dict:
    from commentary import claude_client as cc
    d = work / "qa"; d.mkdir(parents=True, exist_ok=True)
    content: list = [{"type": "text", "text": "Hạng mục cần chấm:\n" + "\n".join(f"- {k}: {v}" for k, v in CATEGORIES.items())}]
    ds = picks(sp)
    for i, (k, t) in enumerate(ds):
        f = d / f"{i:02d}_{k}.jpg"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1", "-vf", f"scale={'360:640' if k == 'phone' else '720:1280'}:flags=lanczos",
                        "-q:v", "3", str(f)], check=True)
        content += [{"type": "text", "text": f"Khung {i} ({k}, t={t:.2f}s):"}, cc.image_block(f)]
    ten = {"puzzle": "câu đố", "clash": "intro ngắn", "move": "lời giải trên bàn", "close": "cận cảnh Vua ngã", "end": "mời xem video dài"}
    doan = "\n".join(f"- {a / SH.FPS:.1f}-{b / SH.FPS:.1f}s: {ten[k]}" for k, (a, b) in SH.cuts(sp).items())
    loi = "\n".join(f"- {v['t']:.1f}s: {v['text']}" for v in sp["voice"])
    content.append({"type": "text", "text": f"Lời đọc tiếng Việt (có nhạc và tiếng thép):\n{loi}\n\nCác đoạn:\n{doan}\n\nThế cờ câu đố (FEN): {sp['fen']}; đáp án duy nhất: {sp['answer']}.\n\nChấm từng hạng mục."})
    try:
        data, r = cc.ask_json("vision_qa_short", SYSTEM, content, SCHEMA, max_tokens=16000, effort="medium", label=f"vision_qa_short:{sp['ep']}")
    except (cc.ApiUnavailable, cc.BudgetExceeded, cc.Truncated) as e:
        return {"skipped": str(e)[:300]}
    return {**data, "model": r.model, "cost_usd": r.cost_usd, "frames": [{"kind": k, "t": round(t, 2)} for k, t in ds]}


def final_scores(j: dict) -> dict | None:
    """Điểm dùng để xét đạt: giám khảo trong phiên thì trừ độ rộng tay đã đo, giám khảo API thì giữ nguyên."""
    from commentary.claude_client import SESSION_MODEL
    if "scores" not in j:
        return None
    if la := {k: v["score"] for k, v in j["scores"].items() if not 0 <= v["score"] <= 10}:
        raise ValueError(f"điểm ngoài thang 0-10: {la}")
    return {k: {"score": score(k, v["score"]) if j["model"] == SESSION_MODEL else v["score"], "raw": v["score"], "issues": v["issues"]} for k, v in j["scores"].items()}


def verdict(g: dict, scores: dict | None) -> tuple[str, list[str]]:
    bad = [k for k, v in g.items() if v["pass"] is False] + [k for k, v in (scores or {}).items() if v["score"] < MINIMUM]
    return ("FAIL" if bad else "INCOMPLETE" if scores is None or any(v["pass"] is None for v in g.values()) else "PASS"), bad


def same_picture(a: Path, b: Path) -> bool:
    """Bản sao đóng dấu phải là đúng phim gốc: cùng số khung, không khung nào lệch quá 3 mức sáng."""
    v = [np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-vf", "scale=270:480,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout, np.uint8) for p in (a, b)]
    return v[0].size == v[1].size > 0 and max(float(np.abs(x.astype(np.int16) - y).mean()) for x, y in zip(*(z.reshape(-1, 480 * 270) for z in v))) < 3.0


def run(sp: dict, video: Path, vision: bool = True, work: Path | None = None) -> dict:
    """work: thư mục dựng của phim, mặc định cùng tên với phim. Bản sao đã đóng dấu CVW1 thì chỉ rõ thư mục của bản gốc:
    các cổng được đo lại trên bản sao, còn điểm hình lấy từ bản gốc chứ không chấm lần nữa."""
    chi_ro, work = work is not None, work or video.with_suffix("")
    if not (work / "film.json").exists():
        raise SystemExit(f"{work}: thiếu film.json, không phải thư mục của một bản dựng xong")
    if json.loads((work / "spec.json").read_text()) != sp:
        raise SystemExit("kịch bản đã đổi sau khi dựng phim này: dựng lại rồi mới QA")
    p, sha = ROOT / "evidence" / "qa" / f"{video.stem}_short.json", hashlib.sha256(video.read_bytes()).hexdigest()
    goc = json.loads((work / "film.json").read_text())["sha256"]; ban_sao = sha != goc
    if ban_sao and not (chi_ro and same_picture(video, work.with_suffix(".mp4"))):
        raise SystemExit("tệp phim không phải bản mà thư mục dựng này tạo ra, cũng không phải bản sao của nó")
    da_cham = {q: r for q in p.parent.glob("*_short.json") for r in [json.loads(q.read_text())] if r.get("scores")}
    cu = next((q for q, r in da_cham.items() if r["sha256"] == goc), None)
    if cu and not ban_sao:
        raise SystemExit(f"{cu.name}: phim này đã chấm rồi, mỗi bản dựng chỉ chấm một lần")
    if p in da_cham and da_cham[p]["sha256"] != sha:
        raise SystemExit(f"{p.name}: đã có điểm của một phim khác cùng tên, đổi tên tệp phim")
    g = gates(sp, video, work)
    if ban_sao:
        j, sc = {"from": cu.name if cu else None, "skipped": "bản sao: điểm hình lấy từ bản gốc"}, da_cham[cu]["scores"] if cu else None
    else:
        j = judge(sp, video, work) if vision and all(v["pass"] is True for v in g.values()) else {"skipped": "chưa chấm: cổng đo chưa đạt đủ hoặc tắt phần nhìn"}
        sc = final_scores(j)
    ver, bad = verdict(g, sc)
    out = {"ep": sp["ep"], "kind": "short", "video": video.name, "sha256": sha, "source_sha256": goc, "spec_sha256": hashlib.sha256(json.dumps(sp, sort_keys=True).encode()).hexdigest(), "minimum": MINIMUM, "verdict": ver, "failed": bad,
           "mean": round(sum(v["score"] for v in sc.values()) / len(sc), 2) if sc else None, "gates": g, "scores": sc,
           "judge": {k: v for k, v in j.items() if k != "scores"}, "copyright_mark": "CHECK_WITH_COPYRIGHT_GUARD" if ban_sao else "PENDING_MARK"}
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--video", required=True); ap.add_argument("--vision", type=int, default=1); ap.add_argument("--work")
    a = ap.parse_args()
    r = run(json.loads(Path(a.spec).read_text()), Path(a.video).resolve(), bool(a.vision), Path(a.work).resolve() if a.work else None)
    print(json.dumps({"verdict": r["verdict"], "failed": r["failed"], "mean": r["mean"], "gates": {k: v["pass"] for k, v in r["gates"].items()},
                      "scores": {k: v["score"] for k, v in (r["scores"] or {}).items()}, "judge": r["judge"].get("skipped")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
