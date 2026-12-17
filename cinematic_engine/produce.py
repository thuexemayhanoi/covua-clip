"""Production planner: analysis -> key moments -> grounded commentary -> TTS -> timed episode.

Outputs (work/episodes/<EP>/):
  script.json      commentary lines (+ validation report)
  lines.json       TTS input
  tts/             wav per line + manifest (durations)
  episode.json     render timeline (16:9 or 9:16)
  narration.json   [{t, wav}] placements for the mixer
  subtitles.srt    captions
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

from cinematic_engine import episode as E
from chess_analysis import selection
from commentary import writer

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "episodes"
TTS_PY = ROOT / ".cache" / "tts" / "venv" / "bin" / "python"
GOLD, PURPLE, CYAN = "#ffd24a", "#c08cff", "#5ee0ff"


def run_tts(lines: list[dict], out: Path, voice: str, threads: int = 3) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    (out / "lines.json").write_text(json.dumps(lines, ensure_ascii=False))
    subprocess.run([str(TTS_PY), str(ROOT / "tts" / "vieneu_tts.py"), "--lines", str(out / "lines.json"), "--out", str(out),
                    "--voice", voice, "--threads", str(threads)], check=True)
    return json.loads((out / "manifest.json").read_text())


def caption_chunks(text: str, t0: float, dur: float, max_words: int = 11) -> list[dict]:
    words = text.split()
    sentences = re.split(r"(?<=[.!?…])\s+", text.strip())
    chunks = []
    for s in sentences:
        w = s.split()
        while w:
            n = len(w) if len(w) <= max_words else min(max_words, math.ceil(len(w) / math.ceil(len(w) / max_words)))
            chunks.append(" ".join(w[:n]))
            w = w[n:]
    total = sum(len(c.split()) for c in chunks) or 1
    out, t = [], t0
    for c in chunks:
        d = dur * len(c.split()) / total
        out.append({"t0": round(t, 3), "t1": round(t + d - 0.04, 3), "text": c})
        t += d
    return out


def srt(captions: list[dict]) -> str:
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    return "\n".join(f"{i}\n{ts(c['t0'])} --> {ts(c['t1'])}\n{c['text']}\n" for i, c in enumerate(captions, 1))


def plan_episode(record: dict, an: dict, script_lines: list[dict], durations: dict[str, float], *, aspect: str = "16:9",
                 env: str = "colosseum", plies: tuple[int, int] | None = None, ep_id: str = "EP", event: str = "",
                 title: str = "", subtitle: str = "", analysis_moments: list[dict] | None = None, default_hold: float = 0.5,
                 evalbar: bool = True, hook: str | None = None) -> tuple[dict, list[dict]]:
    """Compute holds from narration length, build the episode, then place lines/captions."""
    pre_ev = E.replay(record["start_fen"], record["moves"])[1]
    by_ply = {ev["ply"]: ev for ev in pre_ev}
    lo, hi = plies or (1, len(pre_ev))
    decisive = set()
    for m in analysis_moments or []:
        ev = by_ply.get(m["ply"])
        if ev and ev["capture"] and (m["label"] in ("brilliant", "great", "mate", "blunder") or any(x["type"] in ("sacrifice", "fork", "skewer") for x in m.get("motifs", []))):
            decisive.add(m["ply"])
    for ev in pre_ev:
        if ev.get("mate"):
            decisive.add(ev["ply"])
    intro = [l for l in script_lines if l["anchor"] == "intro"]
    outro = [l for l in script_lines if l["anchor"] == "outro"]
    per_ply: dict[int, list[dict]] = {}
    for l in script_lines:
        if l["anchor"] == "ply" and lo <= l["ply"] <= hi:
            per_ply.setdefault(l["ply"], []).append(l)
    gap = 0.25
    intro_s = max(4.0, sum(durations[l["id"]] + gap for l in intro) + 1.6) if intro else 4.0
    outro_s = max(5.0, sum(durations[l["id"]] + gap for l in outro) + 2.5) if outro else 5.0
    am = {m["ply"]: m for m in (analysis_moments or [])}
    holds = {}
    for n in range(lo, hi + 1):
        ev = by_ply[n]
        D = E.action_duration(ev, n in decisive)
        talk = sum(durations[l["id"]] + gap for l in per_ply.get(n, []))
        extra = 1.2 if n in am else 0.0
        holds[n] = round(max(default_hold, talk - D * 0.55 + 0.35) + extra, 3)
        if ev.get("mate"):
            holds[n] = max(holds[n], 5.5)
    rec = dict(record)
    titles = []
    if title:
        titles.append({"t0": 0.3, "t1": intro_s - 0.3, "title": title, "sub": subtitle, "full": False, "y": 0.4})
    if hook:
        titles.append({"t0": 0.2, "t1": min(intro_s, 3.2) - 0.1, "title": hook, "full": False, "y": 0.3, "size": 80})
    plan = {"aspect": aspect, "env": env, "intro_s": intro_s, "outro_s": outro_s, "holds": holds, "decisive": sorted(decisive),
            "plies": [lo, hi], "id": ep_id, "event": event, "evalbar": evalbar, "titles": titles, "default_hold": default_hold}
    ep = E.build(rec, plan)
    ply_t = {p["ply"]: p for p in ep["plies"] if p["t0"] >= 0}
    placements, captions, overlays, panels = [], [], [], []
    t = 0.8
    for l in intro:
        placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
        captions += caption_chunks(l["text"], t, durations[l["id"]])
        t += durations[l["id"]] + gap
    for n, lines in sorted(per_ply.items()):
        p = ply_t[n]
        t = p["t0"] + (p["t1"] - p["t0"]) * 0.45
        for l in lines:
            placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
            captions += caption_chunks(l["text"], t, durations[l["id"]])
            t += durations[l["id"]] + gap
        if n in am:
            m = am[n]
            nxt = min([q["t0"] for q in ep["plies"] if q["t0"] > p["t1"]] or [ep["duration"] - 2])
            hs, he = p["t1"] + 0.3, nxt - 0.2
            pv = analysis_pv_arrows(an, n)
            for k, (fr, to) in enumerate(pv[:3]):
                overlays.append({"t0": round(hs + 0.4 * k, 3), "t1": round(he, 3), "type": "arrow", "from": fr, "to": to, "color": CYAN if k % 2 == 0 else "#ff9a3c"})
            label = writer.LABEL_VI.get(m["label"], m["label"])
            lines_p = [{"text": f"Nước {p['san']}: {label}"}]
            pa = next(x for x in an["plies"] if x["ply"] == n)
            ev = pa.get("white_cp_after"); mt = pa.get("white_mate_after")
            lines_p.append({"text": ("Đánh giá: chiếu hết sau " + str(abs(mt)) + " nước") if mt else f"Đánh giá engine: {ev / 100:+.2f} (Trắng)" if ev is not None else "Đánh giá: ?"})
            if pa.get("played_pv"):
                lines_p.append({"text": "Biến tiếp theo: " + " ".join(pv_san(an, n)[:5]), "color": "#9ee8ff"})
            for mo in m.get("motifs", [])[:2]:
                lines_p.append({"text": "Chiến thuật: " + writer.MOTIF_VI.get(mo["type"], mo["type"]), "color": "#ffd27a"})
            panels.append({"t0": round(hs, 3), "t1": round(he, 3), "title": "PHÂN TÍCH ENGINE", "lines": lines_p})
    t = ep["duration"] - outro_s + 0.6
    for l in outro:
        placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
        captions += caption_chunks(l["text"], t, durations[l["id"]])
        t += durations[l["id"]] + gap
    ep["overlays"] += overlays
    ep["hud"]["captions"] = captions
    ep["hud"]["panels"] = panels
    result = record.get("result") or ""
    ep["hud"]["titles"].append({"t0": ep["duration"] - outro_s + 0.3, "t1": ep["duration"] - 0.6,
                                "title": {"1-0": "TRẮNG THẮNG", "0-1": "ĐEN THẮNG", "1/2-1/2": "HÒA"}.get(result, "KẾT THÚC"),
                                "sub": f"{record['white']['name']} {result} {record['black']['name']}", "y": 0.3})
    return ep, placements


def pv_san(an: dict, ply: int) -> list[str]:
    import chess
    pa = next(x for x in an["plies"] if x["ply"] == ply)
    b = chess.Board(pa["fen_before"])
    b.push_uci(pa["uci"])
    out = []
    for u in pa["played_pv"][1:8]:
        mv = chess.Move.from_uci(u)
        if mv not in b.legal_moves:
            break
        out.append(b.san(mv)); b.push(mv)
    return out


def analysis_pv_arrows(an: dict, ply: int) -> list[tuple[str, str]]:
    import chess
    pa = next(x for x in an["plies"] if x["ply"] == ply)
    b = chess.Board(pa["fen_before"])
    b.push_uci(pa["uci"])
    arrows = []
    for u in pa["played_pv"][1:4]:
        mv = chess.Move.from_uci(u)
        if mv not in b.legal_moves:
            break
        arrows.append((u[:2], u[2:4]))
        b.push(mv)
    return arrows


def produce(game_id: str, *, ep_id: str, aspect: str = "16:9", plies=None, target_words: int = 2600, voice: str = "Thiện Minh",
            env: str = "colosseum", event: str = "", title: str = "", subtitle: str = "", style_note: str = "", hook: str | None = None,
            k_moments: int = 8, effort: str = "medium") -> dict:
    out = WORK / ep_id
    out.mkdir(parents=True, exist_ok=True)
    an = json.loads((ROOT / "evidence" / "analysis" / f"{game_id}.json").read_text())
    gfile = ROOT / "evidence" / "games" / f"{game_id}.json"
    if gfile.exists():
        record = E.record_from_game_json(gfile)
    else:
        record = {"start_fen": an["start_fen"], "moves": an["moves"], "result": an["meta"].get("result"),
                  "white": {"name": an["meta"].get("white"), "sub": an["meta"].get("event", "")},
                  "black": {"name": an["meta"].get("black"), "sub": ""}}
        # evals for the bar come from the analysis (white POV after each ply)
        record["evals"] = [{"cp": p.get("white_cp_after"), "mate": p.get("white_mate_after")} for p in an["plies"]]
    for side in ("white", "black"):
        if isinstance(record[side], dict) and not record[side].get("sub") and an["meta"].get(f"{side}_sub"):
            record[side]["sub"] = an["meta"][f"{side}_sub"]
    lo, hi = plies or (1, len(an["plies"]))
    moments = [m for m in selection.key_moments(an, k=k_moments) if lo <= m["ply"] <= hi]
    sub_an = dict(an, plies=[p for p in an["plies"] if lo <= p["ply"] <= hi])
    script_p = out / "script.json"
    if script_p.exists():
        script = json.loads(script_p.read_text())
    else:
        script = writer.write(sub_an, an["meta"], [m["ply"] for m in moments], target_words=target_words, style_note=style_note,
                              label=ep_id, effort=effort)
        script_p.write_text(json.dumps(script, ensure_ascii=False, indent=1))
    lines = []
    for i, l in enumerate(script["lines"]):
        l["id"] = f"L{i + 1:03d}"
        lines.append({"id": l["id"], "text": l["text"]})
    man = run_tts(lines, out / "tts", voice)
    durations = {k: v["seconds"] for k, v in man.items()}
    for l in script["lines"]:
        l["wav"] = str(out / "tts" / f"{l['id']}.wav")
    ep, placements = plan_episode(record, an, script["lines"], durations, aspect=aspect, env=env, plies=(lo, hi), ep_id=ep_id,
                                  event=event, title=title, subtitle=subtitle, analysis_moments=moments, hook=hook)
    ep["voice"] = {"engine": "VieNeu-TTS v3 Turbo (Apache-2.0)", "voice": voice}
    (out / "episode.json").write_text(json.dumps(ep, ensure_ascii=False))
    (out / "narration.json").write_text(json.dumps(placements, ensure_ascii=False))
    (out / "subtitles.srt").write_text(srt(ep["hud"]["captions"]))
    info = {"episode": str(out / "episode.json"), "duration_s": ep["duration"], "lines": len(lines), "words": script["words"],
            "beat_mix_pct": script["beat_mix_pct"], "issues_final": len(script["issues_final"]), "source": script["source"],
            "game_id": game_id, "title": title, "subtitle": subtitle, "event": event, "aspect": aspect, "plies": [lo, hi],
            "result": record.get("result"), "voice": voice, "env": env,
            "key_moments": [{"ply": m["ply"], "san": next((p["san"] for p in an["plies"] if p["ply"] == m["ply"]), ""),
                             "label": next((p.get("label") for p in an["plies"] if p["ply"] == m["ply"]), None)} for m in moments]}
    (out / "plan_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
    return info


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--ep", required=True)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--plies")
    ap.add_argument("--words", type=int, default=2600)
    ap.add_argument("--voice", default="Thiện Minh")
    ap.add_argument("--env", default="colosseum")
    ap.add_argument("--title", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--event", default="")
    ap.add_argument("--hook")
    ap.add_argument("--style", default="")
    ap.add_argument("--moments", type=int, default=8)
    a = ap.parse_args()
    pl = tuple(int(x) for x in a.plies.split(":")) if a.plies else None
    print(json.dumps(produce(a.game, ep_id=a.ep, aspect=a.aspect, plies=pl, target_words=a.words, voice=a.voice, env=a.env, event=a.event,
                             title=a.title, subtitle=a.subtitle, style_note=a.style, hook=a.hook, k_moments=a.moments), ensure_ascii=False))


if __name__ == "__main__":
    main()
