#!/usr/bin/env python3
"""ĐẤU TRƯỜNG CỜ VUA 3D — studio CLI.

    python studio.py doctor
    python studio.py benchmark
    python studio.py match --white P01 --black P05 --mode titan [--id G_TEST]
    python studio.py tournament --format swiss --season S1 --rounds 7 --mode fast
    python studio.py analyze --game S1-R1-B1 | --pgn chess_database/data/historical_games.pgn --index 1 --id HIST_OPERA
    python studio.py autopilot --ep EP002 --game HIST_OPERA [--aspect 16:9] [--plies 1:33] [--words 900]
    python studio.py short --ep SH001 --game HIST_OPERA --plies 25:33
    python studio.py render --ep EP002 [--workers 2]
    python studio.py qa --ep EP002 [--vision 6]
    python studio.py resume                 # resume unfinished games and autopilot jobs
    python studio.py matrix                 # rebuild MASTER_MATRIX.xlsx
    python studio.py cost                   # API spend so far vs API_BUDGET_USD
    python studio.py report                 # rebuild ENGINE_REPORT.md, API_COST.md, QA_REPORT.md from evidence

Every stage writes its output to disk and is skipped when that output already exists, so an
interrupted autopilot continues where it stopped. Nothing is uploaded to YouTube.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
JOBS = WORK / "jobs"
OUT = ROOT / "out"
sys.path.insert(0, str(ROOT))


def sh(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    print("$", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], cwd=ROOT, check=True, **kw)


def log_stage(job: dict, stage: str, status: str, **info) -> None:
    job.setdefault("stages", {})[stage] = {"status": status, "at": time.strftime("%Y-%m-%dT%H:%M:%S"), **info}
    JOBS.mkdir(parents=True, exist_ok=True)
    (JOBS / f"{job['ep']}.json").write_text(json.dumps(job, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- doctor
def cmd_doctor(a) -> int:
    checks = []

    def ok(name, cond, detail=""):
        checks.append((name, bool(cond), detail))

    sf = ROOT / ".cache" / "bin" / "stockfish"
    ok("stockfish binary", sf.exists(), str(sf))
    if sf.exists():
        r = subprocess.run([str(sf)], input="uci\nquit\n", capture_output=True, text=True, timeout=20)
        ok("stockfish uci", "uciok" in r.stdout, next((l for l in r.stdout.splitlines() if l.startswith("id name")), ""))
    syz = list((ROOT / ".cache" / "syzygy" / "tb").glob("*.rtb*"))
    ok("syzygy 3-4-5", len(syz) >= 290, f"{len(syz)} files")
    for b in ("ffmpeg", "ffprobe", "node"):
        ok(b, shutil.which(b), shutil.which(b) or "missing")
    ok("three.js r187", (ROOT / "web" / "node_modules" / "three" / "package.json").exists(), "web/node_modules/three")
    ok("chromium", Path("/opt/pw-browsers").exists() or shutil.which("google-chrome"), "playwright browser")
    venv = ROOT / ".cache" / "tts" / "venv" / "bin" / "python"
    ok("VieNeu-TTS venv", venv.exists(), str(venv))
    for mod in ("chess", "numpy", "scipy", "soundfile", "anthropic", "openpyxl"):
        try:
            __import__(mod)
            ok(f"python:{mod}", True)
        except Exception as e:
            ok(f"python:{mod}", False, str(e))
    key = bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("CLAUDE_API_KEY"))
    ok("API key present (value not shown)", key, "env ANTHROPIC_API_KEY / CLAUDE_API_KEY")
    from commentary import claude_client as cc
    ok("API budget", True, f"spent ${cc.spent_usd():.4f} of ${cc.budget_usd():.2f}")
    du = shutil.disk_usage(ROOT)
    ok("disk free > 5 GB", du.free > 5e9, f"{du.free / 1e9:.1f} GB free")
    for n, c, d in checks:
        print(f"[{'OK ' if c else 'ERR'}] {n:32s} {d}")
    bad = [n for n, c, _ in checks if not c]
    print(json.dumps({"ok": not bad, "failed": bad}))
    return 1 if bad else 0


# ---------------------------------------------------------------- engine
def cmd_benchmark(a) -> int:
    sh([sys.executable, "-m", "benchmarks.engine_bench"] + (["--quick"] if a.quick else []))
    return 0


def cmd_match(a) -> int:
    from chess_engine import match
    from tournament import players
    w, b = players.get(a.white), players.get(a.black)
    gid = a.id or f"M-{a.white}-{a.black}-{a.mode}-{int(time.time())}"
    rec = match.play_game(gid, w, b, mode_name=a.mode)
    print(json.dumps({"game_id": gid, "result": rec["result"], "termination": rec["termination"], "plies": len(rec["moves"])}))
    return 0


def cmd_tournament(a) -> int:
    from tournament import manager, players
    ids = [p["id"] for p in players.all_players()][: a.players]
    if a.format == "swiss":
        res = manager.run_swiss(a.season, ids, a.rounds, mode=a.mode)
    elif a.format == "roundrobin":
        res = manager.run_round_robin(a.season, ids, mode=a.mode, double=a.double)
    else:
        st = json.loads((ROOT / "evidence" / "tournaments" / f"{a.from_season}.json").read_text())
        seeds = [r["id"] for r in st["table"]][: a.seeds]
        res = manager.knockout(a.season, seeds, mode=a.mode)
    print(json.dumps({k: v for k, v in res.items() if k != "games"}, ensure_ascii=False)[:2000])
    return 0


def cmd_analyze(a) -> int:
    args = [sys.executable, "-m", "chess_analysis.analyze", "--nodes", a.nodes, "--critical-nodes", a.critical_nodes]
    args += ["--game", a.game] if a.game else ["--pgn", a.pgn, "--index", a.index, "--id", a.id]
    sh(args)
    return 0


# ---------------------------------------------------------------- production pipeline
HIST_PGN = "chess_database/data/historical_games.pgn"
HIST_INDEX = {"HIST_IMMORTAL": 0, "HIST_OPERA": 1, "HIST_EVERGREEN": 2, "HIST_CENTURY": 3, "HIST_RETI_TARTAKOWER": 4,
              "HIST_LASKER_THOMAS": 5, "HIST_LEGALL": 6}


def source_record(game: str) -> dict | None:
    """The move record QA checks the episode against: the tournament game record, or for a historical game
    the mainline of its PGN in the library (independent of the analysis and the plan built from it)."""
    rec = ROOT / "evidence" / "games" / f"{game}.json"
    if rec.exists():
        return json.loads(rec.read_text())
    if game in HIST_INDEX:
        from quality_control.qa import pgn_record
        return pgn_record(ROOT / HIST_PGN, HIST_INDEX[game])
    return None


def analysis_path(game: str) -> Path:
    return ROOT / "evidence" / "analysis" / f"{game}.json"


def ensure_analysis(game: str, job: dict) -> None:
    if analysis_path(game).exists():
        log_stage(job, "analyze", "cached")
        return
    if game.startswith("HIST_"):
        sh([sys.executable, "-m", "chess_analysis.analyze", "--pgn", HIST_PGN, "--index", HIST_INDEX[game], "--id", game])
    else:
        sh([sys.executable, "-m", "chess_analysis.analyze", "--game", game])
    log_stage(job, "analyze", "done")


def run_pipeline(job: dict) -> dict:
    ep, game = job["ep"], job["game"]
    ep_dir = WORK / "episodes" / ep
    kind = job.get("kind", "long")
    from copyright_guard import preflight, verified_id
    target = OUT / f"{ep}.mp4"
    if target.exists():
        verified_id(target)  # Cached older/unsealed outputs cannot progress toward release.
    else:
        preflight(target)  # No engine/API expense before private configuration is ready.
    ensure_analysis(game, job)
    # 1) commentary + TTS + episode timeline
    if not (ep_dir / "episode.json").exists():
        from cinematic_engine.produce import produce
        info = produce(game, ep_id=ep, aspect=job.get("aspect", "16:9"), plies=tuple(job["plies"]) if job.get("plies") else None,
                       target_words=job.get("words", 2600), voice=job.get("voice", "Thiện Minh"), env=job.get("env", "colosseum"),
                       event=job.get("event", ""), title=job.get("title", ""), subtitle=job.get("subtitle", ""),
                       style_note=job.get("style", ""), hook=job.get("hook"), k_moments=job.get("moments", 8),
                       max_duration={"short": 58.0, "trailer": 59.0}.get(kind))
        log_stage(job, "produce", "done", **{k: info[k] for k in ("duration_s", "lines", "words", "source")})
    else:
        log_stage(job, "produce", "cached")
    # 2) audio mix + loudness master
    wav = ep_dir / "mix.wav"
    if not wav.exists():
        from audio import mixer
        stats = mixer.build(json.loads((ep_dir / "episode.json").read_text()), json.loads((ep_dir / "narration.json").read_text()), wav)
        log_stage(job, "mix", "done", **{k: stats[k] for k in ("integrated_lufs", "true_peak_dbtp", "lra")})
    else:
        log_stage(job, "mix", "cached")
    # 3) segment render (resumable) + mux
    OUT.mkdir(exist_ok=True)
    mp4 = OUT / f"{ep}.mp4"
    if not mp4.exists():
        from renderer.render import render
        rep = render(ep_dir / "episode.json", mp4, wav, workers=job.get("workers", 2), seg=job.get("seg", 240),
                     srt=ep_dir / "subtitles.srt")
        log_stage(job, "render", "done", wall_s=rep["wall_s"], s_per_frame=rep["s_per_frame_single"], board=rep["board_readable_pct"])
    else:
        log_stage(job, "render", "cached")
    log_stage(job, "copyright", "VERIFIED", video_id=verified_id(mp4))
    # 4) QA
    from quality_control.qa import run_qa
    q = run_qa(mp4, ep_dir / "episode.json", kind=kind, record=source_record(game),
               analysis_path=analysis_path(game), narration_path=ep_dir / "script.json", vision=job.get("vision", 0))
    log_stage(job, "qa", q["verdict"], failed=q["failed"], unchecked=q["unchecked"])
    # 5) YouTube metadata (never uploaded)
    y_p = ep_dir / "youtube.json"
    if not y_p.exists() or json.loads(y_p.read_text()).get("fallback_reason"):   # retry a template fallback
        from youtube_seo.seo import generate
        y = generate(ep_dir, kind)
        log_stage(job, "seo", "done", title=y["title"], source=y.get("source"))
    # 6) thumbnail still from the most decisive moment
    thumb = OUT / f"{ep}_thumb.jpg"
    if not thumb.exists():
        e = json.loads((ep_dir / "episode.json").read_text())
        dec = [p for p in e["plies"] if p.get("decisive") and p["t0"] >= 0] or [p for p in e["plies"] if p["t0"] >= 0]
        t = dec[-1]["t0"] + 0.62 * (dec[-1]["t1"] - dec[-1]["t0"])
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                        "-q:v", "2", str(thumb)], check=False)
    job["done"] = True
    log_stage(job, "complete", q["verdict"])
    try:
        from automation.master_matrix import build
        build()
    except Exception as ex:  # matrix is a report; never block production on it
        print("matrix update failed:", ex)
    return job


def cmd_autopilot(a) -> int:
    JOBS.mkdir(parents=True, exist_ok=True)
    jf = JOBS / f"{a.ep}.json"
    job = json.loads(jf.read_text()) if jf.exists() else {}
    job.update({k: v for k, v in {
        "ep": a.ep, "game": a.game, "kind": a.kind, "aspect": "9:16" if a.kind == "short" else a.aspect,
        "plies": [int(x) for x in a.plies.split(":")] if a.plies else None, "words": a.words, "voice": a.voice, "env": a.env,
        "event": a.event, "title": a.title, "subtitle": a.subtitle, "style": a.style, "hook": a.hook, "moments": a.moments,
        "workers": a.workers, "vision": a.vision}.items() if v is not None})
    job = run_pipeline(job)
    print(json.dumps({"ep": job["ep"], "stages": {k: v["status"] for k, v in job["stages"].items()}}, ensure_ascii=False))
    return 0 if job["stages"]["qa"]["status"] == "PASS" else 2


def cmd_short(a) -> int:
    a.kind = "short"
    a.aspect = "9:16"
    return cmd_autopilot(a)


def cmd_render(a) -> int:
    from renderer.render import render
    ep_dir = WORK / "episodes" / a.ep
    wav = ep_dir / "mix.wav"
    rep = render(ep_dir / "episode.json", OUT / f"{a.ep}.mp4", wav if wav.exists() else None, workers=a.workers, seg=a.seg,
                 srt=ep_dir / "subtitles.srt" if (ep_dir / "subtitles.srt").exists() else None)
    print(json.dumps(rep))
    return 0


def cmd_qa(a) -> int:
    from quality_control.qa import run_qa
    ep_dir = WORK / "episodes" / a.ep
    info = json.loads((ep_dir / "plan_info.json").read_text()) if (ep_dir / "plan_info.json").exists() else {}
    game = info.get("game_id", "")
    kind = "short" if info.get("aspect") == "9:16" else ("trailer" if a.ep.upper().startswith("TRAILER") else "long")
    q = run_qa(OUT / f"{a.ep}.mp4", ep_dir / "episode.json", kind=kind, record=source_record(game),
               analysis_path=analysis_path(game) if game else None, narration_path=ep_dir / "script.json", vision=a.vision)
    print(json.dumps({"verdict": q["verdict"], "failed": q["failed"], "unchecked": q["unchecked"]}))
    return 0 if q["verdict"] == "PASS" else 2


def cmd_resume(a) -> int:
    from chess_engine import match
    for gid in match.pending_games():
        print("resume game", gid)
        match.resume_game(gid)
    for jf in sorted(JOBS.glob("*.json")) if JOBS.exists() else []:
        job = json.loads(jf.read_text())
        if not job.get("done"):
            print("resume job", job["ep"])
            run_pipeline(job)
    return 0


def cmd_endgame(a) -> int:
    from chess_analysis import endgame
    print(json.dumps(endgame.annotate(a.analysis, deep_nodes=a.nodes, max_deep=a.max_deep, online=not a.offline)))
    return 0


def cmd_matrix(a) -> int:
    from automation.master_matrix import build
    print(json.dumps(build(), ensure_ascii=False))
    return 0


def cmd_report(a) -> int:
    from automation.reports import build
    print(json.dumps(build(), indent=1))
    return 0


def cmd_cost(a) -> int:
    from commentary import claude_client as cc
    print(json.dumps(cc.summary(), indent=1))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="studio.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("doctor").set_defaults(fn=cmd_doctor)
    p = sp.add_parser("benchmark"); p.add_argument("--quick", action="store_true"); p.set_defaults(fn=cmd_benchmark)
    p = sp.add_parser("match"); p.add_argument("--white", default="P01"); p.add_argument("--black", default="P05")
    p.add_argument("--mode", default="titan"); p.add_argument("--id"); p.set_defaults(fn=cmd_match)
    p = sp.add_parser("tournament"); p.add_argument("--format", default="swiss", choices=["swiss", "roundrobin", "knockout"])
    p.add_argument("--season", default="S1"); p.add_argument("--rounds", type=int, default=7); p.add_argument("--mode", default="fast")
    p.add_argument("--players", type=int, default=16); p.add_argument("--double", action="store_true")
    p.add_argument("--from-season", dest="from_season", default="S1"); p.add_argument("--seeds", type=int, default=8)
    p.set_defaults(fn=cmd_tournament)
    p = sp.add_parser("analyze"); p.add_argument("--game"); p.add_argument("--pgn"); p.add_argument("--index", default="0")
    p.add_argument("--id"); p.add_argument("--nodes", default="1500000"); p.add_argument("--critical-nodes", dest="critical_nodes", default="8000000")
    p.set_defaults(fn=cmd_analyze)
    for name, fn in (("autopilot", cmd_autopilot), ("short", cmd_short)):
        p = sp.add_parser(name)
        p.add_argument("--ep", required=True); p.add_argument("--game", required=True)
        p.add_argument("--kind", default="long", choices=["long", "short", "trailer"]); p.add_argument("--aspect", default="16:9")
        p.add_argument("--plies"); p.add_argument("--words", type=int); p.add_argument("--voice"); p.add_argument("--env")
        p.add_argument("--event"); p.add_argument("--title"); p.add_argument("--subtitle"); p.add_argument("--style"); p.add_argument("--hook")
        p.add_argument("--moments", type=int); p.add_argument("--workers", type=int, default=2); p.add_argument("--vision", type=int, default=0)
        p.set_defaults(fn=fn)
    p = sp.add_parser("render"); p.add_argument("--ep", required=True); p.add_argument("--workers", type=int, default=2)
    p.add_argument("--seg", type=int, default=240); p.set_defaults(fn=cmd_render)
    p = sp.add_parser("qa"); p.add_argument("--ep", required=True); p.add_argument("--vision", type=int, default=0); p.set_defaults(fn=cmd_qa)
    sp.add_parser("resume").set_defaults(fn=cmd_resume)
    p = sp.add_parser("endgame"); p.add_argument("--analysis", required=True); p.add_argument("--nodes", type=int, default=150_000_000)
    p.add_argument("--max-deep", type=int, default=4); p.add_argument("--offline", action="store_true"); p.set_defaults(fn=cmd_endgame)
    sp.add_parser("matrix").set_defaults(fn=cmd_matrix)
    sp.add_parser("cost").set_defaults(fn=cmd_cost)
    sp.add_parser("report").set_defaults(fn=cmd_report)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
