"""V3.1 adaptive pacing: think moments from the analysis, timing rules, spoiler rules, QA gate."""
import json
from pathlib import Path

import pytest

from cinematic_engine import broadcast as B
from cinematic_engine import pacing as PACE
from cinematic_engine import produce as P
from commentary import writer as W

ROOT = Path(__file__).resolve().parents[1]
OPERA = json.loads((ROOT / "evidence" / "analysis" / "HIST_OPERA.json").read_text())
BY = {p["ply"]: p for p in OPERA["plies"]}
RECORD = {"start_fen": OPERA["start_fen"], "moves": OPERA["moves"], "result": "1-0",
          "white": {"name": "Paul Morphy"}, "black": {"name": "Karl & Isouard"}}
ASK = "Nếu là các bạn, trong tình huống này các bạn sẽ đi quân nào?"


def synthetic(think, plies=(1, 33)):
    """Lines of realistic lengths (TTS speaks about 3.75 words/s): intro, most plies, ask/reveal for think moves."""
    lines = [{"id": "I1", "anchor": "intro", "ply": 0, "text": "mở " * 30}]
    for n in range(plies[0], plies[1] + 1):
        if n in think:
            lines += [{"id": f"A{n}", "anchor": "ask", "ply": n, "text": ASK},
                      {"id": f"R{n}", "anchor": "reveal", "ply": n, "text": "Và đây là đòn thí quân táo bạo!"}]
        if n % 3:
            lines += [{"id": f"P{n}_{j}", "anchor": "ply", "ply": n, "text": "bình " * (12 + n % 5)}
                      for j in range(1 + 3 * (n in think))]
    lines.append({"id": "O1", "anchor": "outro", "ply": 0, "text": "kết " * 25})
    for l in lines:
        l["wav"] = f"/x/{l['id']}.wav"
    return lines, {l["id"]: round(len(l["text"].split()) / 3.75, 3) for l in lines}


def test_think_moments_come_from_the_engine_facts():
    # 19 Nxb5 (sacrifice, only move), 25 Rxd7 (sacrifice + deflection), 31 Qb8+ (mate in 2 starts). 33 Rd8# only
    # finishes the mate already announced by 31, and 21 is too close to 19 (6 plies apart at least).
    assert PACE.select_think(OPERA, 1, 33) == [19, 25, 31]
    sc = PACE.scores(OPERA, 1, 33)
    assert sc[33]["combo_continues"] and sc[19]["only_move"] and sc[31]["forced_mate"] == 2
    assert PACE.select_think(OPERA, 19, 33)[0] > 19          # never the first move of an excerpt
    assert PACE.target_seconds(33, 3) == 639.0 and PACE.target_seconds(103, 4) == 1244.0
    assert PACE.target_seconds(10, 0) == 600.0 and PACE.target_seconds(400, 4) == 1500.0


def test_paced_plan_keeps_every_rule_on_the_opera_game():
    think = [19, 25, 31]
    lines, dur = synthetic(think)
    ep, pl = P.plan_episode_paced(RECORD, OPERA, lines, dur, plies=(1, 33), think=think, ep_id="T")
    pace = ep["pacing"]
    pp = {int(k): v for k, v in pace["plies"].items()}
    th = {t["ply"]: t for t in pace["think"]}
    assert sorted(th) == think
    bound = {n: th[n]["ask_t0"] if n in th else pp[n]["t0"] for n in pp}
    for n in range(1, 33):
        x = pp[n]
        assert pp[n + 1]["t0"] - (x["t0"] + x["D"]) >= 0.4 - 1e-6           # the board rests after every move
        if x["narr_t1"] is not None:
            gap = bound[n + 1] - x["narr_t1"]
            assert 1.0 - 1e-3 <= gap <= 3.0 + 1e-3, (n, gap)                 # 1-3 s pause, never a carry-over
        else:
            assert 1.3 - 1e-3 <= bound[n + 1] - max(x["t0"] + x["D"], x["land_t"]) <= 2.6 + 1e-3
    lid = {l["id"]: l for l in lines}
    for q in pl:
        l = lid[q["id"]]
        if l["anchor"] == "ply":
            assert q["t"] >= pp[l["ply"]]["land_t"] + 0.8 - 1e-3                # commentary after the piece lands
        if l["anchor"] == "reveal":
            t = th[l["ply"]]
            assert t["silent_t1"] - 1e-3 <= q["t"] <= pp[l["ply"]]["t0"] + 1.0    # after the silence, with the move
            assert q["t"] + dur[q["id"]] <= pp[l["ply"]]["land_t"] - 0.1 + 1e-3  # heard whole before the piece lands
    spans = sorted((q["t"], q["t"] + dur[q["id"]]) for q in pl)
    assert all(b[0] >= a[1] - 1e-6 for a, b in zip(spans, spans[1:]))         # one voice at a time
    for m, t in th.items():
        assert 3.0 <= t["silent_t1"] - t["silent_t0"] <= 5.0                   # 3-5 s of silence before the move
        assert t["silent_t1"] <= t["t0"] <= t["silent_t1"] + 1.5               # then the reveal, then the move
        assert not any(a < t["silent_t1"] - 1e-3 and b > t["silent_t0"] + 1e-3 for a, b in spans)
        mid = (t["silent_t0"] + t["silent_t1"]) / 2
        cue = [c for c in ep["hud"]["captions"] if c["t0"] <= mid <= c["t1"]]
        assert cue and cue[0]["text"] in ASK                                    # the question stays on screen
    assert ep["plies"][-1]["t1"] + 6.0 <= ep["duration"]                       # mate holds, then the outro


def test_short_profile_tells_one_situation_in_under_a_minute():
    lo, hi, m = PACE.short_window(OPERA)
    assert (lo, hi, m) == (27, 33, 31)                     # Qb8+ Nxb8 Rd8#, with four plies of set-up
    lines, dur = synthetic([m], (lo, hi))
    lines = [l for l in lines if l["anchor"] != "ply" or l["ply"] in (m, hi)]
    plan = lambda ls: P.plan_episode_paced(RECORD, OPERA, ls, dur, plies=(lo, hi), think=[m], aspect="9:16",
                                           profile="short", ep_id="S")
    assert plan(lines)[0]["duration"] > 58.0               # too long as written: secondary lines are dropped
    kept, dropped = P.fit_duration(lines, dur, 58.0, lambda ls: plan(ls)[0]["duration"])
    assert dropped and {"ask", "reveal"} <= {l["anchor"] for l in kept}
    ep, _ = plan(kept)
    t = ep["pacing"]["think"][0]
    assert t["silent_t1"] - t["silent_t0"] == pytest.approx(3.0, abs=1e-3)
    assert ep["duration"] <= 58.0
    assert any(pn["title"] == "BẠN SẼ ĐI NƯỚC NÀO?" for pn in ep["hud"]["panels"])


def test_spoiler_rules_and_honest_templates():
    lines = [{"anchor": "intro", "ply": 0, "text": "Morphy sẽ thí Hậu ở cuối ván."},
             {"anchor": "ply", "ply": 18, "text": "Đen đẩy Tốt lên b5. Mã sẽ ăn ở b5 ngay sau đây."},
             {"anchor": "ply", "ply": 18, "text": "Đen đẩy Tốt lên b5 để đuổi Tượng."},
             {"anchor": "ask", "ply": 19, "text": "Trắng có đòn thí Mã ở b5 không?"},
             {"anchor": "ask", "ply": 19, "text": ASK},
             {"anchor": "ply", "ply": 24, "text": "Một đòn chệch hướng đang chờ."},
             {"anchor": "ask", "ply": 31, "text": "Trắng có thể chiếu hết sau 2 nước. Bạn tìm ra không?"}]
    bad = {(x["i"], x["kind"]) for x in W.spoiler_issues(lines, OPERA, [19, 25, 31])}
    assert {(0, "intro_names_think_sacrifice"), (1, "names_think_move_early"), (3, "ask_names_square"),
            (3, "ask_names_piece"), (3, "ask_names_tactic"), (5, "names_think_tactic_early")} <= bad
    assert not {i for i, _ in bad} & {2, 4, 6}             # describing b5 itself, the plain question, a mate puzzle
    # Morphy was already better before 18...b5, so 19 is not called a reversal; 31 announces the mate it starts
    assert "đảo chiều" not in W.reveal_template(BY[19], BY[18], BY[17])["text"]
    assert "chiếu hết" in W.reveal_template(BY[31], BY[30], BY[29])["text"]
    assert W.ask_template(BY[31])["text"].startswith("Trắng có thể chiếu hết sau 2 nước")
    for m in (19, 25, 31):
        assert not W.spoiler_issues([W.ask_template(BY[m])], OPERA, [m])
    assert W.SCHEMA["properties"]["lines"]["items"]["properties"]["anchor"]["enum"] == ["intro", "ply", "outro"]


def test_no_engine_line_shows_a_think_move_before_it_is_played():
    events = [{"ply": 18, "impact_time": 100.0}, {"ply": 19, "impact_time": 120.0}]
    pv18 = {"t0": 100.6, "t1": 109.0, "from": BY[18]["played_pv"][1][:2], "to": BY[18]["played_pv"][1][2:4], "kind": "line"}
    other = {"t0": 100.6, "t1": 112.0, "from": "a1", "to": "a2", "kind": "best"}
    think = [{"ply": 19, "ask_t0": 108.0, "t0": 116.0}]
    assert BY[19]["uci"] in BY[18]["played_pv"][1:5]
    arrows, blocks = B.without_spoilers([pv18, other], [dict(pv18, text="x")], events, OPERA, think)
    assert blocks == [] and len(arrows) == 1 and arrows[0]["kind"] == "best" and arrows[0]["t1"] == 107.8


def _write_episode(tmp, ep, lines, dur, pl):
    d = tmp / "episodes" / "T"
    (d / "tts").mkdir(parents=True)
    (d / "episode.json").write_text(json.dumps(ep))
    (d / "script.json").write_text(json.dumps({"lines": lines}))
    (d / "narration.json").write_text(json.dumps(pl))
    (d / "tts" / "manifest.json").write_text(json.dumps({k: {"file": f"{k}.wav", "seconds": v, "words": 10, "rate_wps": 3.7}
                                                         for k, v in dur.items()}))


def test_pacing_gate_measures_the_plan(tmp_path, monkeypatch):
    from quality_control import qa_v3 as Q
    monkeypatch.setattr(Q, "WORK", tmp_path)
    think = [19, 25, 31]
    lines, dur = synthetic(think)
    ep, pl = P.plan_episode_paced(RECORD, OPERA, lines, dur, plies=(1, 33), think=think, ep_id="T")
    _write_episode(tmp_path, ep, lines, dur, pl)
    g = Q.gate_pacing("T")
    assert g["pass"] is True and g["think_moments"] == 3 and not g["carry_over"], g["failed_checks"]
    # a line that runs into the next move is caught
    late = [dict(q, t=q["t"] + 2.5) if q["id"] == "P20_0" else q for q in pl]
    (tmp_path / "episodes" / "T" / "narration.json").write_text(json.dumps(late))
    g = Q.gate_pacing("T")
    assert g["pass"] is False and "carry_over" in g["failed_checks"]
    # a question/answer label on a move that is not a think moment is told, and measured, as an ordinary line of that move
    n = next(q for q in pl if q["id"].startswith("P20_"))
    relabel = [dict(l, anchor="reveal") if (l.get("id") or f"L{i + 1:03d}") == n["id"] else l for i, l in enumerate(lines)]
    _write = tmp_path / "episodes" / "T"
    (_write / "script.json").write_text(json.dumps({"lines": relabel}))
    (_write / "narration.json").write_text(json.dumps(pl))
    assert Q.gate_pacing("T")["pass"] is True
    early = [dict(q, t=ep["pacing"]["plies"]["20"]["t0"] if "20" in ep["pacing"]["plies"] else ep["pacing"]["plies"][20]["t0"]) if q["id"] == n["id"] else q for q in pl]
    (_write / "narration.json").write_text(json.dumps(early))
    assert "before_landing" in Q.gate_pacing("T")["failed_checks"]


def test_bed_stays_low_in_the_think_silence_and_unchanged_elsewhere():
    from audio import mixer as M
    assert M.think_gain({"duration": 10}, 10 * M.SR) is None                    # V1/V2/V3: no change at all
    ep = {"pacing": {"think": [{"silent_t0": 2.0, "t0": 6.0}]}}
    g = M.think_gain(ep, 10 * M.SR)
    at = lambda t: float(g[int(t * M.SR)])
    assert at(1.0) == 1.0 and at(9.0) == 1.0
    assert at(4.0) == pytest.approx(10 ** (M.THINK_BED_DB / 20), rel=1e-4)
    assert 10 ** (M.THINK_BED_DB / 20) < at(1.8) < 1.0                          # ramped, no click



def test_paced_captions_get_reading_time_from_the_pause_after_them():
    from cinematic_engine import broadcast as B
    # one spoken line of 87 characters in 4.0 s (21.7 chars/s), a 2 s pause, then the next line
    caps = [{"t0": 10.0, "t1": 12.19, "text": "Nhưng nhìn kìa, Vua Đen vẫn đứng giữa đấu trường,"},
            {"t0": 12.23, "t1": 14.0, "text": "các quân cánh Vua chưa rời doanh trại."},
            {"t0": 16.0, "t1": 18.0, "text": "Câu sau."}]
    v3 = B.hold_captions(caps, 30.0)
    assert v3[0]["t1"] == 12.19                                               # V3: unchanged
    out = B.hold_captions(caps, 30.0, max_cps=20.5)
    assert all(len(c["text"]) / (c["t1"] - c["t0"]) <= 21.0 for c in out)
    assert out[0]["t0"] == 10.0 and out[1]["t1"] <= 16.0 - 0.3 + 1e-6 and out[2]["t0"] == 16.0


def test_a_fast_cue_borrows_time_from_the_slower_cue_beside_it():
    """QL10: 28 characters in 1.324 s (21.1 a second, limit 21) with cues on both sides and no pause."""
    from cinematic_engine.broadcast import ease_fast
    caps = [{"t0": 0.0, "t1": 2.28, "text": "x" * 44}, {"t0": 2.32, "t1": 3.644, "text": "y" * 28}, {"t0": 3.684, "t1": 5.6, "text": "z" * 34}]
    out = ease_fast(caps, 20.5)
    assert all(len(c["text"]) / (c["t1"] - c["t0"]) <= 20.5 for c in out) and caps[1]["t1"] == 3.644
    assert out[0] == caps[0] and out[1]["t0"] == 2.32 and abs(out[2]["t0"] - out[1]["t1"] - 0.04) < 1e-6 and out[2]["t0"] - 3.684 < 0.1
    alone = [{"t0": 0.0, "t1": 1.0, "text": "x" * 30}, {"t0": 2.0, "t1": 3.0, "text": "y"}]       # a pause beside it: nothing to borrow
    assert ease_fast(alone, 20.5) == alone
