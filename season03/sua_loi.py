"""Sửa vài câu lời đọc sai của một tập Mùa 3 đã giao, xuất thành bản phim mới. Phim cũ giữ nguyên.

    COVUA_SEASON=S03 python -m season03.sua_loi --ep WCL099 --sua season03/sua_loi_cau/WCL099.json      # dựng bản mới, chưa giao
    CLAUDE_QUA_PHIEN=1 COVUA_SEASON=S03 python -m season03.sua_loi --ep WCL099 --qa                 # đo và chấm (một lần)
    COVUA_SEASON=S03 python -m season03.sua_loi --ep WCL099 --giao                                  # chỉ khi QA đạt

Tệp sửa: [{"id": "L059", "old": "câu cũ nguyên văn", "new": "câu mới", "why": "lý do"}].
Chỉ câu đó được thu lại, vừa khoảng trống cũ nên mốc thời gian không đổi. Bàn 3D dùng lại lớp đã dựng; tiếng ngoài các câu sửa là
đúng bản trộn cũ; lớp bảng vẽ lại vì có phụ đề. Tập bóng <TẬP>_v<n> giữ mọi tệp của bản mới. Không gọi API."""
import argparse
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from cinematic_engine import intro, v3_render as R
from cinematic_engine.broadcast import hold_captions
from cinematic_engine.produce import caption_chunks, srt
from season01 import run as S
from season03.relabel import panel_diff

BAN_THU = 10                                  # số bản thu thử cho mỗi câu


def load(p: Path):
    return json.loads(p.read_text())


def save(p: Path, x, **k) -> None:
    p.write_text(json.dumps(x, ensure_ascii=False, **k))


def held(ep: dict) -> list[dict]:
    """Phụ đề trên hình, đúng công thức của broadcast.ui_plan."""
    return hold_captions(ep["hud"]["captions"], ep["duration"], max_cps=(ep.get("caption_max_cps") or 20.5) if ep.get("pacing") else None,
                         lead_s=ep.get("caption_lead_s") or 0.0)


def swap_captions(caps: list[dict], old: str, new: str, t: float, dur: float) -> list[dict]:
    """Thay các mẩu phụ đề của một câu (bắt đầu ở t) bằng mẩu của câu mới."""
    i = next((k for k, c in enumerate(caps) if abs(c["t0"] - t) < 0.01), None)
    if i is None:
        raise SystemExit(f"không thấy phụ đề ở {t}")
    j, chu = i, ""
    while j < len(caps) and chu != old:
        chu = (chu + " " + caps[j]["text"]).strip(); j += 1
        if not old.startswith(chu):
            raise SystemExit(f"phụ đề ở {t} không khớp câu cũ: {chu!r}")
    return caps[:i] + caption_chunks(new, t, dur) + caps[j:]


def takes(sua: list[dict], out: Path, voice: str) -> dict[str, list[tuple[float, float, Path]]]:
    """Thu mỗi câu nhiều bản (hạt giống khác nhau); trả về (giây, đỉnh, tệp)."""
    out.mkdir(parents=True, exist_ok=True)
    ds = [{"id": f"{x['id']}_{k}", "text": x["new"]} for x in sua for k in range(BAN_THU)]
    if not ((out / "lines.json").exists() and load(out / "lines.json") == ds and all((out / f"{d['id']}.wav").exists() for d in ds)):
        save(out / "lines.json", ds)
        subprocess.run([str(S.ROOT / ".cache/tts/venv/bin/python"), "tts/vieneu_tts.py", "--lines", str(out / "lines.json"), "--out", str(out),
                        "--voice", voice], cwd=S.ROOT, check=True, stdout=subprocess.DEVNULL)
    kq = {}
    for d in ds:
        x, sr = sf.read(out / f"{d['id']}.wav")
        kq.setdefault(d["id"].rsplit("_", 1)[0], []).append((len(x) / sr, float(np.abs(x).max()), out / f"{d['id']}.wav"))
    return kq


def hear(sua: list[dict], thu: dict, out: Path, chu: dict[Path, str] | None = None) -> dict[Path, float]:
    """Máy nghe từng bản thu (cùng bộ nghe với QA): độ khớp với câu mới, 1 là nghe đúng từng chữ. chu: nhận lại chữ nghe được."""
    from quality_control import audio_v3
    cau, segs, khuc, t, sr = {x["id"]: x["new"] for x in sua}, [], [], 0.5, None
    for i, ds in thu.items():
        for s, _, tep in ds:
            x, sr = sf.read(tep); im = np.zeros(sr)
            segs.append({"id": tep.stem, "t0": round(t, 3), "t1": round(t + s, 3)}); khuc += [x, im]; t += s + 1.0
    gop = out / "tat_ca.wav"
    sf.write(gop, np.concatenate([np.zeros(int(sr * 0.5)), *khuc]), sr)
    kq = audio_v3.run_asr(gop, segs, out)
    if kq.get("skipped"):
        raise SystemExit(f"cần máy nghe để chọn bản thu: {kq['skipped']}")
    nghe = {x["id"]: x["text"] for x in kq["lines"]}
    diem = {tep: audio_v3.accuracy(cau[i], nghe.get(tep.stem, "")) for i, ds in thu.items() for _, _, tep in ds}
    if chu is not None:
        chu.update({tep: nghe.get(tep.stem, "") for tep in diem})
    for tep, d in diem.items():
        print(f"  {tep.stem} khớp {d:.2f}: {nghe.get(tep.stem, '')}")
    return diem


def choose(ds: list[tuple[float, float, Path]], slot: float, goc: float, khop: dict | None = None) -> tuple[float, float, Path]:
    """Bản không vỡ đỉnh, nằm gọn trong chỗ của câu cũ; máy nghe rõ nhất trước, rồi dài gần câu cũ nhất."""
    ok = [d for d in ds if d[1] < 0.985 and d[0] <= slot]
    if not ok:
        raise SystemExit(f"không bản thu nào vừa {slot:.2f} giây: {[(round(a, 2), round(b, 2)) for a, b, _ in ds]}; rút ngắn câu")
    return min(ok, key=lambda d: (-round((khop or {}).get(d[2], 0), 3), abs(d[0] - goc)))


def splice(cu: np.ndarray, moi: np.ndarray, sr: int, cua: list[tuple[float, float]], mo: float = 0.05) -> np.ndarray:
    """Bản trộn cũ, chỉ thay các khoảng cua bằng bản trộn mới, chuyển mềm mo giây ở hai đầu."""
    n = min(len(cu), len(moi)); out = cu.copy(); w = np.zeros(n)
    t = np.arange(n) / sr
    for a, b in cua:
        w = np.maximum(w, np.clip(np.minimum((t - a) / mo, (b - t) / mo), 0, 1))
    if cu.ndim > 1:
        w = w[:, None]
    out[:n] = cu[:n] * (1 - w) + moi[:n] * w
    return out


def level_gap(cu: np.ndarray, moi: np.ndarray, sr: int, cua: list[tuple[float, float]]) -> float:
    """Độ lệch mức lớn nhất (dB) của hai bản trộn, đo 3 giây ngay trước mỗi câu sửa; câu ở đầu phim thì đo 3 giây ngay sau câu."""
    db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
    kq = []
    for p, q in cua:
        lat = slice(int((p - 3) * sr), int(p * sr)) if p >= 3 else slice(int(q * sr), int((q + 3) * sr))
        if min(len(cu[lat]), len(moi[lat])) < sr:
            raise SystemExit(f"không đủ tiếng để so mức quanh giây {p:.2f}: dừng")
        kq.append(abs(db(cu[lat]) - db(moi[lat])))
    return float(max(kq))


def version(ep: str) -> tuple[str, int]:
    n = 2
    while (S.DELIV / ep / f"{ep}_FILM_1080p_v{n}.mp4").exists():
        n += 1
    return f"{ep}_v{n}", n


def kiem_som(ban: str, game: str) -> None:
    """Hai cổng QA chỉ cần kịch bản và mốc thời gian (nhịp nghỉ 1–3 giây, lời bình đúng dữ kiện), chạy trước khi dựng cho khỏi mất công."""
    from quality_control import qa_v3
    d = S.WORK / "episodes" / ban
    cong = {"pacing": qa_v3.gate_pacing(ban),
            "commentary": qa_v3.gate_commentary(ban, load(d / "v3" / "timeline.json"), load(S.ROOT / "evidence" / "analysis" / f"{game}.json"))}
    hong = {k: {x: y for x, y in v.items() if isinstance(y, list) and y and x not in ("edits", "duration_window_s")} for k, v in cong.items() if v["pass"] is False}
    if hong:
        raise SystemExit(f"{ban} trượt trước khi dựng (chạy lại với --lam-lai sau khi sửa câu): {json.dumps(hong, ensure_ascii=False)[:900]}")
    print("cổng kiểm sớm:", {k: v["pass"] for k, v in cong.items()})


def dung(ep: str, sua: list[dict], workers: int, bang_moi: bool = False, lam_lai: bool = False) -> None:
    ban, n = version(ep)
    goc, d = S.WORK / "episodes" / ep, S.WORK / "episodes" / ban
    moi, cu_film = S.DELIV / ep / f"{ep}_MASTER_1080p_v{n}.mp4", S.master_path(ep)
    if n > 2:                                  # đã có bản sửa nhãn (season03.relabel): sửa tiếp trên bản đó
        cu_film = S.DELIV / ep / f"{ep}_MASTER_1080p_v{n - 1}.mp4"
    lop = S.WORK / "render" / f"{ep}_v3_battle"
    for p in (goc, cu_film, lop / "layer.mp4"):
        if not p.exists():
            raise SystemExit(f"thiếu {p}")
    if lam_lai and d.exists() and not (S.DELIV / ep / f"{ep}_FILM_1080p_v{n}.mp4").exists():   # bản chưa giao: cất đi, không xóa
        import time
        dau = f"cat_{int(time.time())}_"
        for p in (d, moi, S.WORK / "render" / f"{ban}_v3_ui", S.WORK / S._S["dir"] / "drafts" / f"{ban}.mp4"):
            if p.exists():
                p.rename(p.with_name(dau + p.name)); print("cất", p.name, "->", dau + p.name)
    if d.exists() or moi.exists():
        raise SystemExit(f"{d} hoặc {moi} đã có: không ghi đè")
    e, ui = load(goc / "episode.json"), load(goc / "v3" / (f"ui_v{n - 1}.json" if n > 2 else "ui.json"))
    if held(e) != ui["captions"] or srt(e["hud"]["captions"]) != (goc / "subtitles.srt").read_text():
        raise SystemExit("phụ đề của tập không dựng lại được y như cũ: dừng")
    sc, narr, man = load(goc / "script.json"), load(goc / "narration.json"), load(goc / "tts" / "manifest.json")
    vi = {l.get("id"): k for k, l in enumerate(sc["lines"])}; tN = {x["id"]: x["t"] for x in narr}
    moc = sorted([x["t"] for x in narr] + [e["duration"]])
    for x in sua:
        if sc["lines"][vi[x["id"]]]["text"] != x["old"]:
            raise SystemExit(f"{x['id']}: câu cũ không khớp kịch bản: {sc['lines'][vi[x['id']]]['text']!r}")
    thu = takes(sua, S.WORK / "episodes" / f"{ban}_thu", next(iter(man.values()))["voice"])
    khop = hear(sua, thu, S.WORK / "episodes" / f"{ban}_thu")
    shutil.copytree(goc, d)
    cua = []
    for x in sua:
        i, t, g = x["id"], tN[x["id"]], man[x["id"]]["seconds"]
        slot = next(m for m in moc if m > t + 1e-6) - t - 0.2
        s, dinh, tep = choose(thu[i], max(slot, g), g, khop)
        shutil.copy(tep, d / "tts" / f"{i}.wav")
        man[i] = {**man[i], "seconds": round(s, 3), "words": len(x["new"].split()), "rate_wps": round(len(x["new"].split()) / s, 2), "retake": tep.name, "heard": round(khop[tep], 3)}
        man[i].pop("key", None)
        e["hud"]["captions"] = swap_captions(e["hud"]["captions"], x["old"], x["new"], t, s)
        sc["lines"][vi[i]]["text"] = x["new"]
        sc.setdefault("edits", []).append({"index": vi[i], "old": x["old"], "new": x["new"], "why": x["why"], "version": n})
        cua.append((t - 0.1, t + max(s, g) + 0.35))
        print(i, f"{g:.2f}s -> {s:.2f}s, chỗ {slot:.2f}s, đỉnh {dinh:.2f}, bản {tep.stem}, máy nghe khớp {khop[tep]:.2f}", x["new"])
    for x in narr:
        x["wav"] = str(d / "tts" / Path(x["wav"]).name)
    ui["captions"] = held(e)
    save(d / "episode.json", e); save(d / "script.json", sc, indent=1); save(d / "narration.json", narr); save(d / "tts" / "manifest.json", man, indent=1)
    save(d / "v3" / "ui.json", ui); (d / "subtitles.srt").write_text(srt(e["hud"]["captions"]))
    save(d / "sua_loi.json", {"ep": ep, "version": n, "lines": sua, "windows": cua, "from": cu_film.name}, indent=1)
    link = S.WORK / "render" / f"{ban}_v3_battle"
    if not link.exists():
        link.symlink_to(lop, target_is_directory=True)
    kiem_som(ban, S.config(ep)["game"])
    # tiếng
    from audio import mixer
    wav = S.WORK / "audio" / f"{ban}.wav"
    mixer.build(e, narr, wav, impact_at=R.impact_times(d / "v3" / "timeline.json"))
    ta = S.WORK / "audio" / f"{ban}_cu.wav"    # đúng tiếng của phim đã giao; phim hai kênh, mỗi kênh nhỏ hơn bản trộn một kênh 3 dB
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(cu_film), "-map", "0:a:0", "-af", "pan=mono|c0=0.70711*FL+0.70711*FR", "-ar", "48000", str(ta)], check=True)
    (a, sr), (b, sr2) = sf.read(ta), sf.read(wav)
    assert sr == sr2 == 48000 and a.ndim == b.ndim == 1
    db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
    if (g := S.WORK / "audio" / f"{ep}.wav").exists():   # bản trộn gốc còn trên máy và đúng là tiếng của phim: dùng nó, khỏi nén hai lần
        x = sf.read(g)[0]; k = min(len(x), len(a)); du = db(x[:k] - a[:k]) - db(a[:k])
        print(f"bản trộn gốc so với phim: phần lệch {du:.0f} dB"); a = x if du < -20 else a
    lech = level_gap(a, b, sr, cua)
    if not lech <= 1.0:                       # NaN cũng dừng
        raise SystemExit(f"bản trộn mới lệch mức với phim cũ {lech:.2f} dB cạnh câu sửa: dừng")
    sf.write(wav, splice(a, b, sr, cua), sr, subtype="PCM_24")
    # hình
    lay = R.render_layer(d / "v3" / "ui.json", "broadcast", S.WORK / "render" / f"{ban}_v3_ui", workers, 240, crf=14)
    tam = S.WORK / S._S["dir"] / "drafts" / f"{ban}.mp4"
    tam.unlink(missing_ok=True)
    R.composite(Path(lay["video"]), lop / "layer.mp4", ui["layout"]["hole"], wav, d / "subtitles.srt", tam, ui["duration"], preset="faster",
                draft=True, can=ui.get("can_canh"))
    print(json.dumps({"level_diff_db": round(lech, 2)}))
    chot(ep, bang_moi)


def chot(ep: str, bang_moi: bool = False) -> None:
    """So bản nháp với phim đã giao rồi mới nhận. bang_moi: tập dựng trước khi bảng thông tin đổi kiểu (26/12/2026) nên bảng vẽ lại mang
    kiểu mới, như season03.relabel; khi đó chỉ bàn 3D phải y nguyên, độ lệch cả khung vẫn đo và ghi vào sua_loi.json."""
    ban, n = version(ep)
    d, tam, moi = S.WORK / "episodes" / ban, S.WORK / S._S["dir"] / "drafts" / f"{ban}.mp4", S.DELIV / ep / f"{ep}_MASTER_1080p_v{n}.mp4"
    if moi.exists() or not tam.exists():
        raise SystemExit(f"cần có {tam} và chưa có {moi}")
    ghi, ui = load(d / "sua_loi.json"), load(d / "v3" / "ui.json")
    cu_film, cua = S.DELIV / ep / ghi["from"], ghi["windows"]
    ngoai = [t for t in (ui["duration"] * k / 25 for k in range(1, 25)) if not any(p - 4 <= t <= q + 4 for p, q in cua)]
    lech_hinh = max(panel_diff(cu_film, tam, t, [0, 0, 1920, 1080]) for t in ngoai)
    ban3d = max(panel_diff(cu_film, tam, t, ui["layout"]["hole"]) for t in ngoai)
    if (ban3d if bang_moi else lech_hinh) > 1.5:
        raise SystemExit(f"hình ngoài các câu sửa lệch {lech_hinh:.2f}, bàn 3D lệch {ban3d:.2f}: dừng, bản nháp ở {tam}")
    save(d / "sua_loi.json", {**ghi, "new_panel_style": bang_moi, "frame_diff_max": round(lech_hinh, 3), "board_diff_max": round(ban3d, 3)}, indent=1)
    shutil.move(str(tam), moi)
    print(json.dumps({"master": str(moi), "picture_diff_max": round(lech_hinh, 3), "board_diff_max": round(ban3d, 3), "new_panel_style": bang_moi}, ensure_ascii=False))


def ban_moi(ep: str) -> tuple[str, int, Path]:
    ban, n = version(ep)
    p = S.DELIV / ep / f"{ep}_MASTER_1080p_v{n}.mp4"
    if not p.exists():
        raise SystemExit(f"chưa dựng {p}")
    return ban, n, p


def qa(ep: str) -> dict:
    from quality_control import qa_v3
    ban, _, p = ban_moi(ep)
    rep = qa_v3.run(ban, p, S.config(ep)["game"], True, S.QA_PROFILE, None, None)
    v = rep["profiles"][S.QA_PROFILE]
    print(json.dumps({"verdict": v["verdict"], "mean": v["mean"], "failed": v["failed"], "unchecked": v["unchecked"],
                      "scores": {k: (c["score"], c.get("raw_score")) for k, c in rep["categories"].items()}}, ensure_ascii=False))
    return v


def ban_gui(ep: str, n: int, film: Path) -> Path:
    """Phim vừa giới hạn gửi thì dùng luôn; quá thì nén ra tệp riêng của bản này, không đụng (và không lấy nhầm) _SEND_ của bản cũ."""
    if film.stat().st_size <= S.SEND_MAX:
        return film
    ra = film.with_name(f"{ep}_SEND_1080p_v{n}.mp4")
    if ra.exists():
        raise SystemExit(f"{ra} đã có: không ghi đè")
    goc, S.DELIV = S.DELIV, film.parent / f"gui_v{n}"
    try:
        (S.DELIV / ep).mkdir(parents=True, exist_ok=True)
        kq = S.send_copy(ep, film)
        (S.DELIV / ep / kq["file"]).replace(ra)
    finally:
        S.DELIV = goc
    return ra


def giao(ep: str) -> None:
    ban, n, p = ban_moi(ep)
    v = load(S.ROOT / "evidence" / "qa" / f"{ban}_v3.json")["profiles"][S.QA_PROFILE]
    if v["verdict"] != "PASS":
        raise SystemExit(f"{ban}: QA {v['verdict']}, không giao")
    d, film = S.DELIV / ep, S.DELIV / ep / f"{ep}_FILM_1080p_v{n}.mp4"
    tmp = d / f"{ep}_FILM_v{n}.tmp.mp4"
    for x in (tmp, tmp.with_suffix(".srt")):
        x.unlink(missing_ok=True)
    phu = S.WORK / "episodes" / ban / "subtitles.srt"
    intro.attach(S.opening_file(), p, tmp, phu)
    tmp.with_suffix(".srt").unlink(missing_ok=True)
    tmp.replace(film)
    film = ban_gui(ep, n, film)
    dur = float(S.ffprobe(film)["format"]["duration"])
    sub = d / f"{ep}_SUBTITLE_v{n}.srt"
    sub.write_text(intro.shift_srt(phu.read_text()))
    pack = S.ROOT / "seo" / S._S["dir"] / ep
    s, bia = load(d / f"{ep}_SEO.json"), d / f"{ep}_THUMBNAIL_v{n}.jpg"
    if not bia.exists():
        shutil.copy(pack / f"{ep}.jpg", bia)       # ảnh bìa đang dùng, không đổi
    cu = load(pack / f"{ep}.json")
    S.publish_pack(ep, {"file": film.name, "sha256": S.sha256(film)}, sub, bia, s, S.shift_chapters(S.chapters(ep), intro.SECONDS), dur)
    moi = load(pack / f"{ep}.json")
    doi = [k for k in moi if k != "metadata" and moi[k] != cu.get(k)]
    if doi:                                       # gói đang dùng có thể đã được sửa tay sau khi giao: giữ nguyên các mục đó
        save(pack / f"{ep}.json", {**moi, **{k: cu[k] for k in doi if k in cu}}, indent=1)
        (pack / f"{ep}.json").write_text((pack / f"{ep}.json").read_text() + "\n")
    print(json.dumps({"film": str(film), "seconds": round(dur, 2), "MiB": round(film.stat().st_size / 2**20), "kept_from_pack": doi}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True); ap.add_argument("--sua"); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chot", action="store_true", help="nhận bản nháp đã dựng xong mà chưa qua chốt hình")
    ap.add_argument("--lam-lai", action="store_true", help="cất bản _v<n> chưa giao rồi dựng lại; bản thu cũ được dùng lại nếu câu không đổi")
    ap.add_argument("--bang-moi", action="store_true", help="bảng thông tin được phép mang kiểu mới; bàn 3D vẫn phải y nguyên")
    ap.add_argument("--qa", action="store_true"); ap.add_argument("--giao", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"WCL\d{3}", a.ep):
        raise SystemExit(a.ep)
    if a.sua:
        dung(a.ep, load(Path(a.sua)), a.workers, a.bang_moi, a.lam_lai)
    if a.chot:
        chot(a.ep, a.bang_moi)
    if a.qa:
        qa(a.ep)
    if a.giao:
        giao(a.ep)


if __name__ == "__main__":
    main()
