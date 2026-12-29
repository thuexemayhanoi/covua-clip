"""V3 broadcast invariants that need no browser: master timeline sync rules, camera angle choice, QA gates."""
import json
from pathlib import Path

import chess
import numpy as np

from cinematic_engine import broadcast as B
from cinematic_engine import episode as E
from quality_control import qa_v3 as Q3

ROOT = Path(__file__).resolve().parents[1]
START = chess.STARTING_FEN
# 1.e4 e5 2.Bc4 Nc6 3.Qh5 Nf6 4.Qxf7# : quiet moves, a queen capture with mate
UCIS = ["e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7"]


def _setup():
    rec = {"start_fen": START, "moves": UCIS, "result": "1-0", "white": {"name": "A", "sub": ""}, "black": {"name": "B", "sub": ""}}
    ep = E.build(rec, {"aspect": "16:9", "env": "colosseum", "intro_s": 3.0, "outro_s": 3.0, "id": "T", "default_hold": 0.5})
    b = chess.Board()
    plies = []
    for i, u in enumerate(UCIS):
        mv = chess.Move.from_uci(u)
        san = b.san(mv)
        b.push(mv)
        plies.append({"ply": i + 1, "san": san, "side": "white" if i % 2 == 0 else "black", "white_cp_after": 30,
                      "white_mate_after": None, "depth": 20, "label": "best", "best_san": san, "motifs": [], "nodes": 1000})
    an = {"plies": plies, "engine": "sf", "settings": {}}
    return ep, an, B.move_events(ep, an, "T")


def test_timeline_has_every_move_and_required_fields():
    ep, an, ev = _setup()
    assert [e["ply"] for e in ev] == list(range(1, len(UCIS) + 1))
    need = {"game_id", "move_id", "ply", "san", "uci", "fen_before", "fen_after", "from_square", "to_square",
            "piece_id", "captured_piece_id", "move_type", "evaluation_before", "evaluation_after", "commentary",
            "animation_id", "start_time", "impact_time", "end_time"}
    assert need <= set(ev[0])
    assert ev[-1]["mate"] and ev[-1]["captured_piece_id"] and ev[-1]["move_type"] == "capture"


def test_2d_sync_rules():
    ep, an, ev = _setup()
    for e in ev:
        assert 0.3 - 1e-9 <= e["anim_t1"] - e["anim_t0"] <= 0.7 + 1e-9 or e["captured_piece_id"] is None
        if e["captured_piece_id"] or e["mate"]:
            assert e["anim_t1"] == e["impact_time"]           # victim leaves / mate shows on both boards on one frame
            assert e["highlight_t0"] == e["start_time"]       # 2D reacts as soon as the 3D attacker sets off
        else:
            assert e["anim_t0"] == round(e["start_time"], 3)  # 2D starts with the 3D walk
            assert e["anim_t1"] <= e["impact_time"] + 1e-9


def test_qa_gate_moves_catches_tampering():
    ep, an, ev = _setup()
    tl = {"events": ev}
    assert Q3.gate_moves(tl)["pass"]
    bad = [dict(e) for e in ev]
    bad[2]["san"] = "Bb5"
    assert not Q3.gate_moves({"events": bad})["pass"]


def test_occlusion_choice_avoids_blocker():
    # subject at the origin, a blocker straight in front of the default angle: the picker must turn away
    fw = (0.0, -1.0)
    cam0 = B._around((0.0, 0.0), fw, 0.0, 2.5)
    blocker = ((cam0[0] + 0.0) / 2, (cam0[1] + 0.0) / 2)
    a = B._pick_angle([(0.0, 0.0)], fw, 2.5, [0.0, 0.6, -0.6], [blocker], 0.0)
    assert a != 0.0


def test_layout_matches_v3_spec():
    g = Q3.gate_layout({"layout": B.LAYOUT})
    assert g["pass"], g
    assert g["columns_pct"] == [30.0, 45.0, 25.0]


def test_contrast_of_selected_theme():
    assert Q3.gate_contrast("emerald")["pass"]


def test_hold_captions_joins_sentence_pairs_and_bridges_pauses():
    from cinematic_engine.broadcast import hold_captions
    caps = [{"t0": 1.0, "t1": 2.0, "text": "Tượng ăn Tốt, chiếu."}, {"t0": 2.04, "t1": 3.0, "text": "Nước duy nhất giữ thế!"},
            {"t0": 3.8, "t1": 5.0, "text": "Mã về d7."}, {"t0": 9.0, "t1": 10.0, "text": "Xe d8 chiếu hết!"}]
    out = hold_captions(caps, 14.0)
    assert out[0]["text"] == "Tượng ăn Tốt, chiếu. Nước duy nhất giữ thế!" and out[0]["t0"] == 1.0
    assert abs(out[0]["t1"] - 3.76) < 1e-6           # held through the 0.8 s pause up to the next cue
    assert out[1]["t1"] == 5.0                        # a 4 s pause is not bridged
    assert out[-1]["t1"] == 13.8                      # the last cue stays to the end
    assert hold_captions([], 5.0) == []


# ------------------------------------------------------------------ V3 BASIC acceptance + real audio checks
def _cats(**scores):
    from quality_control.qa_v3 import CATEGORIES
    return {k: {"score": scores.get(k, 8.0), "gates": {"g": True}} for k, _ in CATEGORIES}


def test_basic_profile_minimums_and_mean():
    prof = Q3.profile("basic")
    assert Q3.minimum(prof, "characters_3d") == 6.0 and Q3.minimum(prof, "lighting") == 6.5
    assert Q3.minimum(prof, "board_2d") == 8.0 and Q3.minimum(prof, "subtitles") == 8.0
    assert Q3.minimum(prof, "commentary") == 7.0 and prof["mean_min"] == 7.5
    ok = Q3.verdict_for(_cats(characters_3d=6.0, combat=6.2, camera=6.1, lighting=6.5), prof, [])
    assert ok["verdict"] == "PASS"
    low3d = Q3.verdict_for(_cats(characters_3d=5.9), prof, [])
    assert low3d["verdict"] == "FAIL" and "characters_3d" in low3d["failed"]
    board = Q3.verdict_for(_cats(board_2d=7.9), prof, [])
    assert "board_2d" in board["failed"]
    mean = Q3.verdict_for(_cats(**{k: 7.0 for k, _ in Q3.CATEGORIES}), prof, [])
    assert mean["failed"] == ["board_2d", "subtitles", "mean"]


def test_basic_profile_never_relaxes_gates_or_unmeasured():
    prof = Q3.profile("basic")
    c = _cats()
    c["combat"]["gates"] = {"sync": False}
    assert "combat" in Q3.verdict_for(c, prof, [])["failed"]
    c = _cats()
    c["voice"]["score"] = None
    v = Q3.verdict_for(c, prof, [])
    assert v["verdict"] == "INCOMPLETE" and "voice" in v["unchecked"]
    assert Q3.verdict_for(_cats(), prof, ["container"])["verdict"] == "FAIL"
    assert Q3.verdict_for(_cats(), Q3.profile("broadcast"), [])["verdict"] == "FAIL"   # 8.0 < 8.5


def test_asr_normalisation():
    from quality_control import audio_v3 as A
    assert A.normalize("Hậu lên e6, chưa tối ưu.") == ["hậu", "lên", "e", "sáu", "chưa", "tối", "ưu"]
    assert A.accuracy("Xe thứ hai vào cột d.", "Xe thứ 2 vào cột đi") == 1.0
    assert A.accuracy("Paris 1858", "Paris 1.858") == 1.0
    assert A.accuracy("một hai ba bốn", "") == 0.0


def test_voice_and_sound_rubric():
    from quality_control import audio_v3 as A
    base = {"asr_accuracy_median": 0.9, "lines_below_half": [], "rate_outside": [], "voice_to_bed_db_median": 12, "clipped_lines": []}
    assert A.score_voice(base)[0] == 10
    assert A.score_voice(dict(base, asr_accuracy_median=0.7))[0] == 8
    assert A.score_voice(dict(base, asr_skipped="no asr"))[0] is None
    snd = {"sfx": [{"ply": 3, "found": True}], "music_audible_pct": 100, "ducking_db": 10, "silence_gaps": [], "loudness": {"lra": 8}}
    assert A.score_sound(snd)[0] == 10
    assert A.score_sound(dict(snd, sfx=[{"ply": 3, "found": False}]))[0] == 9.25


def test_sfx_sync_detects_a_clash_offset():
    import numpy as np
    from quality_control import audio_v3 as A
    sr = A.SR
    x = (np.random.default_rng(0).standard_normal(sr * 3) * 0.001).astype(np.float32)
    k = int(1.5 * sr) - int(0.05 * sr)                       # clash 50 ms before the visual impact at 1.5 s
    x[k:k + 2400] += (np.random.default_rng(1).standard_normal(2400) * 0.5 * np.exp(-np.arange(2400) / 600)).astype(np.float32)
    r = A.sfx_sync(x, [{"ply": 1, "t": 1.5}])[0]
    assert r["found"] and -60 <= r["offset_ms"] <= -40 and not r["in_sync"]


def test_record_gate_matches_sources():
    an = json.loads((ROOT / "evidence/analysis/HIST_OPERA.json").read_text())
    src = Q3._source_moves("HIST_OPERA", an)
    assert src["kind"] == "historical" and src["sha_matches"] and src["pass"]
    events = [{"ply": i + 1, "uci": u} for i, u in enumerate(an["moves"])]
    assert Q3.gate_record("HIST_OPERA", an, {"events": events})["full_game"]
    events[3] = dict(events[3], uci="a2a3")
    assert not Q3.gate_record("HIST_OPERA", an, {"events": events})["pass"]
    g = json.loads((ROOT / "evidence/analysis/S1R03G03.json").read_text())
    s2 = Q3._source_moves("S1R03G03", g)
    assert s2["kind"] == "engine_game" and s2["pass"] and s2["ending_consistent"]


def test_mixer_capture_sfx_follows_master_timeline():
    import numpy as np
    from audio import mixer
    ep = json.loads((ROOT / "work/episodes/V3S01/episode.json").read_text()) if (ROOT / "work/episodes/V3S01/episode.json").exists() else None
    if ep is None:
        return
    p = next(p for p in ep["plies"] if p["capture"] and p["t0"] >= 0)
    a = mixer.sfx_stem(ep)
    b = mixer.sfx_stem(ep, {p["ply"]: p["t0"] + 0.5 * (p["t1"] - p["t0"]) + 0.2})
    assert not np.allclose(a, b)
    assert np.allclose(mixer.sfx_stem(ep, {}), a)            # no timeline: V1/V2 placement unchanged


def test_battle_tune_per_arena_keeps_opera_and_tames_daylight():
    assert B.battle_tune("opera_house")["envIntensity"] == 0.9 and "opera_house" not in B.BATTLE_ENV_TUNE
    assert B.battle_tune("night_hall")["envIntensity"] == 0.9
    assert B.battle_tune("colosseum")["envIntensity"] < 0.5 and B.BATTLE_ENV_TUNE["colosseum"]["exposure"] < 0.82


def test_v31_ui_version_keeps_v3_for_rollback_and_checks_theme():
    ui = {"theme": "emerald", "layout": B.LAYOUT, "events": []}
    v31 = B.with_ui_version(ui, "3.1", "v31_sage")
    assert v31["ui_version"] == "3.1" and v31["theme"] == "v31_sage" and v31["layout"]["board_px"] == 840
    assert ui["theme"] == "emerald" and ui["layout"]["board_px"] == B.LAYOUT["board_px"]   # the V3 plan is untouched
    try:
        B.with_ui_version(ui, "3.1", "emerald")
        assert False, "a V3 theme must be refused for V3.1"
    except ValueError:
        pass


def test_v31_palettes_contrast_gate_reads_the_drawn_colours():
    t31 = json.loads((Path(__file__).resolve().parents[1] / "web" / "broadcast" / "themes31.json").read_text())
    assert set(t31["palettes"]) == set(B.V31_THEMES)
    for theme in B.V31_THEMES:
        g = Q3.gate_contrast(theme)
        assert g["pass"] and min(g["worst_piece_vs_square"].values()) >= 3.0, g


def test_readability_lineup_squares_have_the_colour_they_claim():
    from quality_control import board_readability as R
    assert R.is_light("a8") and not R.is_light("a1") and R.is_light("h1")
    board = chess.Board(R.LINEUP_FEN)
    for (side, sqc), squares in R.LINEUP_SQUARES.items():
        assert len(squares) == 6
        assert all(R.is_light(q) == (sqc == "light") for q in squares)
        pieces = [board.piece_at(chess.parse_square(q)) for q in squares]
        assert "".join(p.symbol().upper() for p in pieces) == "KQRBNP"
        assert all(p.color == (side == "white") for p in pieces)


def test_qa_records_an_unmarked_file_without_changing_the_verdict(tmp_path):
    from quality_control import qa_v3 as Q3
    mp4 = tmp_path / "draft.mp4"
    mp4.write_bytes(b"\0" * 16)
    st = Q3.copyright_status(mp4)
    assert st["marked"] is False and "unmarked" in st["note"]
    # a sidecar that does not match the file is reported, never raised
    mp4.with_suffix(".copyright.json").write_text('{"watermark": "CVW1", "sha256": "x", "video_id": "CV-00000001"}')
    st = Q3.copyright_status(mp4)
    assert st["marked"] is False and st["note"]


def test_sample_qa_needs_its_own_report_and_drafts_are_never_overwritten(tmp_path):
    import pytest
    from quality_control import qa_v3 as Q3
    from cinematic_engine import v3_render as R
    # a window QA without a tag would overwrite the episode's own report: refused before anything is read
    with pytest.raises(SystemExit):
        Q3.run("NO_SUCH_EP", tmp_path / "x.mp4", "NO_GAME", vision=False, window=(10.0, 40.0))
    out = tmp_path / "draft.mp4"
    out.write_bytes(b"old")
    with pytest.raises(FileExistsError):
        R.composite(tmp_path / "ui.mp4", tmp_path / "b.mp4", [0, 0, 2, 2], None, None, out, 1.0, draft=True)
    assert out.read_bytes() == b"old"


def test_paced_decisive_boom_lands_after_the_clash_and_v3_mix_is_unchanged():
    import numpy as np
    from audio import mixer as M
    ply = {"ply": 3, "t0": 1.0, "t1": 3.0, "moves": [{"id": "wB1"}], "capture": True, "decisive": True, "color": "w",
           "kind": "normal"}
    base = {"duration": 5.0, "pieces": [{"id": "wB1", "type": "b"}], "plies": [ply], "shots": []}
    t_imp = 2.0
    v3 = M.sfx_stem(base, {3: t_imp})
    lead, gain = M.WHOOSH_LEAD_S, M.WHOOSH_GAIN
    M.WHOOSH_LEAD_S, M.WHOOSH_GAIN = 0.45, 0.55     # the boom alone: the paced whoosh is tested below
    try:
        paced = M.sfx_stem(dict(base, pacing={"think": [{"ply": 3}]}), {3: t_imp})
    finally:
        M.WHOOSH_LEAD_S, M.WHOOSH_GAIN = lead, gain
    s = int(t_imp * M.SR)
    lag = int(M.BOOM_LAG_S * M.SR)
    # identical up to the clash; in the first BOOM_LAG_S after it only the old placement has the boom (the paced
    # stem there is the old one minus the boom), and from then on the paced stem carries it
    assert np.array_equal(v3[:s], paced[:s])
    assert not np.array_equal(v3[s:s + lag], paced[s:s + lag])
    boom = M.S.impact_boom(seed=0) * 0.9
    np.testing.assert_allclose(v3[s:s + lag] - boom[:lag], paced[s:s + lag], atol=1e-5)
    # an episode without think moments (V1/V2/V3) gets exactly the old placement
    assert np.array_equal(v3, M.sfx_stem(dict(base, pacing={"think": []}), {3: t_imp}))


def test_paced_whoosh_ends_before_the_clash():
    import numpy as np
    from audio import mixer as M
    ply = {"ply": 3, "t0": 1.0, "t1": 3.0, "moves": [{"id": "wB1"}], "capture": True, "decisive": False, "color": "w",
           "kind": "normal"}
    base = {"duration": 5.0, "pieces": [{"id": "wB1", "type": "b"}], "plies": [ply], "shots": [],
            "pacing": {"think": [{"ply": 3}]}}
    stem = M.sfx_stem(base, {3: 2.0})
    no_whoosh = M.sfx_stem(dict(base, plies=[]), {})
    w = M.S.whoosh(0.5, seed=0, up=True)
    end = 2.0 - M.WHOOSH_LEAD_S + len(w) / M.SR
    assert end <= 2.0 - 0.05          # a clean gap before the clash attack
    assert M.WHOOSH_GAIN < 0.8         # under the clash (placed at 0.8)


def test_left_panel_shows_the_whole_board_by_default(monkeypatch):
    monkeypatch.delenv("COVUA_LEFT3D", raising=False)
    ep, an, ev = _setup()
    ep["calm_stride"] = 2
    for env in ("opera_house", "colosseum", "night_hall"):
        b = B.battle_plan(ep, ev, env)
        assert b["boardView"] is True and b["env"] == env and (b["width"], b["height"]) == (528, 902)
        assert [(s["shot"], s["t0"], s["t1"]) for s in b["shots"]] == [("bt_board", 0, ep["duration"])]
        assert not b.get("ghostOccluders") and Q3.gate_camera(b)["pass"]
    # repeated frames only while nothing moves: never during a move, a blow or the fall of a mated king
    assert b["calmStride"] == 2 and b["calm"]
    for a, z in b["calm"]:
        assert z - a > 0.4
        for p in ep["plies"]:
            busy = p["t1"] + (1.3 if p.get("mate") else 0.55)
            assert z <= p["t0"] or a >= busy, (a, z, p["san"])


def test_left_panel_close_shots_stay_available_for_old_videos(monkeypatch):
    ep, an, ev = _setup()
    old = B.battle_plan(ep, ev, view="can")
    assert "boardView" not in old and old["ghostOccluders"] and old["shots"] == B.battle_shots(ep, ev)
    monkeypatch.setenv("COVUA_LEFT3D", "can")
    assert B.battle_plan(ep, ev) == old
    monkeypatch.setenv("COVUA_LEFT3D", "gan")
    try:
        B.battle_plan(ep, ev)
    except ValueError as e:
        assert "COVUA_LEFT3D" in str(e)
    else:
        raise AssertionError("a typo must not silently pick a view")


def test_v32_puts_the_steel_board_in_the_middle(monkeypatch):
    monkeypatch.delenv("COVUA_LEFT3D", raising=False)
    ep, an, ev = _setup()
    ui = B.with_ui_version(B.ui_plan(ep, ev, an, {"white": {"name": "A"}, "black": {"name": "B"}}, "v31_jade"), "3.2", "v31_jade")
    L = ui["layout"]
    g = Q3.gate_layout(ui)
    assert g["pass"], g
    assert L["left_w"] <= L["hole"][0] and L["hole"][0] + L["hole"][2] <= L["left_w"] + L["center_w"]
    x, y, n = *L["board_xy"], L["board_px"]
    assert x >= 0 and x + n <= L["left_w"] and abs((y + n / 2) - (1080 - L["sub_h"]) / 2) <= 1     # centred on the left
    assert not Q3.gate_layout({"layout": dict(L, hole=[500, 14, 852, 922])})["pass"]                # over the 2D board
    b = B.battle_plan(ep, ev, "colosseum", ui_version="3.2")
    assert b["boardView"]["set"] == "steel" and [b["width"], b["height"]] == L["hole"][2:] and "exposure" not in b
    assert Q3.gate_camera(b)["pass"]
    monkeypatch.setenv("COVUA_LEFT3D", "can")               # the old close shots never reach the steel board
    assert B.battle_plan(ep, ev, "colosseum", ui_version="3.2")["boardView"]["set"] == "steel"


def test_v32_mix_uses_the_steel_sounds_on_the_blow():
    from audio import mixer as M, steel
    from quality_control import audio_v3 as A
    ep, an, ev = _setup()
    old = M.stems(ep, [])["sfx"]
    st = M.stems(dict(ep, piece_set="steel"), [], impact_at={e["ply"]: e["impact_time"] for e in ev if e["captured_piece_id"]})
    assert np.isfinite(st["sfx"]).all() and not np.allclose(old, st["sfx"])
    for p in ep["plies"]:
        if p["capture"]:
            assert abs(steel.impact_time(p, B.ATTACK_IMPACT[p["piece"]]) - B.impact_time(p)) < 0.002
    hits = [{"t": e["impact_time"]} for e in ev if e["captured_piece_id"]]
    assert hits and all(r["in_sync"] for r in A.sfx_sync(st["sfx"], hits)), A.sfx_sync(st["sfx"], hits)
    # every piece as the attacker, under a full mix: the animal cries must not cover the steel
    from cinematic_engine import steel_sample as T
    an = json.loads((ROOT / "evidence" / "analysis" / "HIST_OPERA.json").read_text())
    op = T.episode(an)
    sync = A.sfx_sync(M.stems(dict(op, piece_set="steel"), [])["sfx"], [{"san": p["san"], "t": B.impact_time(p)} for p in op["plies"] if p["capture"]])
    assert len(sync) == 12 and all(r["in_sync"] for r in sync), [r for r in sync if not r["in_sync"]]
    promo = {"t0": 1.0, "t1": 5.0, "piece": "p", "capture": {"id": "x"}, "promotion": {"piece": "q"}}
    assert abs(steel.impact_time(promo, 0.5) - B.impact_time(promo)) < 0.002


def test_build_marks_the_episode_for_the_steel_sounds(tmp_path):
    import json
    ep = json.loads((ROOT / "evidence" / "analysis" / "HIST_OPERA.json").read_text())
    from cinematic_engine import steel_sample as T
    (tmp_path / "episode.json").write_text(json.dumps(T.episode(ep)))
    meta = {"white": {"name": "Paul Morphy"}, "black": {"name": "Karl & Isouard"}, "event": "Opera"}
    read = lambda n: json.loads((tmp_path / n).read_text())
    B.build(tmp_path, "HIST_OPERA", meta, theme="v31_jade", ui_version="3.2")
    assert read("episode.json")["piece_set"] == "steel" and read("v3/ui.json")["ui_version"] == "3.2"
    can, bp = read("v3/ui.json")["can_canh"], read("v3/battle.json")
    caps = [p for p in bp["plies"] if p.get("capture")]
    assert caps and len(can["cua"]) == len(caps) and can["cua"] == [c[:2] for c in bp["canCanh"]["cua"]]
    assert all(a <= p["t0"] and b >= p["t1"] for (a, b), p in zip(can["cua"], caps))   # the whole capture is shown
    assert [bp["canCanh"]["w"], bp["canCanh"]["h"]] == can["rect"][2:]
    assert read("v3/battle.json")["boardView"]["set"] == "steel"
    B.build(tmp_path, "HIST_OPERA", meta, theme="v31_sage", ui_version="3.1")
    assert "piece_set" not in read("episode.json") and read("v3/battle.json")["boardView"] is True


def test_opening_sound_hits_on_the_picture():
    """The 10 s opening: audio/picture marks are the same numbers, and every blow stands out of the score."""
    import re

    from cinematic_engine import intro as I
    js = re.search(r"export const NHAC = \{(.*?)\};", (ROOT / "web/intro/intro.js").read_text(), re.S).group(1)
    num = lambda k: [float(x) for x in re.search(rf"{k}: \[?([\d., ]+)", js).group(1).strip(" ,").split(",")]
    assert num("cat") == I.MARKS["cuts"] and num("chu") == I.MARKS["title"]
    assert [num(k)[0] for k in ("thuong", "guom", "vua")] == [I.MARKS[k] for k in ("knights", "queens", "kings")]
    x = I.soundtrack()
    assert len(x) == int((I.SECONDS + I.TAIL) * I.S.SR) and np.abs(x).max() <= 0.9001
    e = np.convolve(np.diff(x) ** 2, np.ones(480) / 480, "same")
    for k in ("knights", "queens", "queens2", "kings"):
        a = lambda d: int((I.MARKS[k] + d) * I.S.SR)
        assert 10 * np.log10(e[a(0.005):a(0.06)].max() / e[a(-0.08):a(-0.015)].mean()) > 6, k


def test_render_key_follows_the_code_of_its_own_page(tmp_path, monkeypatch):
    """A changed page must never be served from old segments; the opening is drawn by web/intro and web/arena."""
    from cinematic_engine import v3_render as R
    monkeypatch.setattr(R, "ROOT", tmp_path)
    for d in ("arena", "intro", "broadcast"):
        (tmp_path / "web" / d).mkdir(parents=True)
        (tmp_path / "web" / d / "a.js").write_text("1")
    plan = tmp_path / "p.json"
    plan.write_text("{}")
    keys = lambda: {p: R._render_key(plan, p, 1, 14, "faster") for p in ("arena", "intro", "broadcast")}
    for d, changed in (("intro", {"intro"}), ("arena", {"arena", "intro"}), ("broadcast", {"broadcast"})):
        k = keys()
        (tmp_path / "web" / d / "a.js").write_text(d)
        assert {p for p, v in keys().items() if v != k[p]} == changed


def test_opening_is_attached_in_front_and_subtitles_move(tmp_path):
    import subprocess

    import pytest

    from cinematic_engine import intro as I
    from quality_control import qa as Q
    assert I.shift_srt("1\n00:59:55,250 --> 01:00:01,000\nXin chào 10:20\n") == "1\n01:00:05,250 --> 01:00:11,000\nXin chào 10:20\n"
    for n, sec, hz in (("o", 1, 300), ("e", 2, 600)):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=red:s=320x180:r=30:d={sec}", "-f", "lavfi", "-i", f"sine={hz}:d={sec}:r=48000",
                        "-pix_fmt", "yuv420p", "-shortest", str(tmp_path / f"{n}.mp4")], check=True)
    (tmp_path / "e.srt").write_text("1\n00:00:00,500 --> 00:00:01,500\nChiếu!\n")
    before = (tmp_path / "e.mp4").read_bytes()
    r = I.attach(tmp_path / "o.mp4", tmp_path / "e.mp4", tmp_path / "x.mp4", tmp_path / "e.srt")
    p = Q.probe(tmp_path / "x.mp4")
    assert {s["codec_type"] for s in p["streams"]} == {"video", "audio", "subtitle"} and (tmp_path / "e.mp4").read_bytes() == before
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert abs(float(v["duration"]) - 3) < 0.05 and "00:00:10,500" in Path(r["subtitles"]).read_text()
    with pytest.raises(FileExistsError):
        I.attach(tmp_path / "o.mp4", tmp_path / "e.mp4", tmp_path / "x.mp4")


def test_size_limited_film_gives_the_opening_its_own_share_of_data(tmp_path):
    """QL08: under one flat rate the ten moving seconds of the opening turned to blocks."""
    import subprocess

    from cinematic_engine import intro as I
    for n, src in (("o", "testsrc2=s=640x360:r=30:d=10,noise=alls=30:allf=t"), ("e", "color=c=gray:s=640x360:r=30:d=30,noise=alls=12:allf=t")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", src, "-f", "lavfi", "-i", "sine=300:d=30:r=48000", "-preset", "ultrafast", "-crf", "12",
                        "-pix_fmt", "yuv420p", "-shortest", str(tmp_path / f"{n}.mp4")], check=True)
    limit = 3_000_000
    assert (tmp_path / "e.mp4").stat().st_size * 1.25 > limit
    I.attach(tmp_path / "o.mp4", tmp_path / "e.mp4", tmp_path / "x.mp4", max_bytes=limit)
    rows = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts_time,size", "-of", "csv=p=0", str(tmp_path / "x.mp4")],
                          check=True, capture_output=True, text=True).stdout.split()
    size = [[int(r.split(",")[1]) for r in rows if (float(r.split(",")[0]) < I.SECONDS) == first] for first in (True, False)]
    assert sum(size[0]) / len(size[0]) > 2 * sum(size[1]) / len(size[1])


def test_composite_puts_the_close_up_in_its_box_only_while_a_capture_plays(tmp_path):
    """Battle layer = 3D panel (blue) with the close-up strip (red) under it; the strip may show only in its box and window."""
    import subprocess
    from cinematic_engine import v3_render as R
    ff = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    subprocess.run(ff + ["-f", "lavfi", "-i", "color=black:s=640x360:r=30:d=2", str(tmp_path / "ui.mp4")], check=True)
    subprocess.run(ff + ["-f", "lavfi", "-i", "color=blue:s=200x200:r=30:d=2", "-vf", "pad=200:260:0:0:red", str(tmp_path / "b.mp4")], check=True)
    R.composite(tmp_path / "ui.mp4", tmp_path / "b.mp4", [100, 20, 200, 200], None, None, tmp_path / "o.mp4", 2.0,
                draft=True, can={"rect": [400, 200, 100, 60], "cua": [[0.5, 1.0]]})
    def px(t, x, y):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(tmp_path / "o.mp4"), "-frames:v", "1", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-"], check=True, capture_output=True).stdout
        i = (y * 640 + x) * 3
        return tuple(raw[i:i + 3])
    assert px(0.7, 450, 230)[0] > 150 and px(0.7, 200, 120)[2] > 150      # the strip in its box, the panel in its own
    assert px(0.2, 450, 230)[0] < 40 and px(1.5, 450, 230)[0] < 40        # nothing outside the window
    assert px(0.7, 200, 240)[0] < 40                                      # and never under the panel


def test_every_steel_capture_stands_out_from_its_own_approach():
    """WCL063: the king's clash rose only 5.7 dB over the scrape of its own sword being drawn (QA needs 6 in the full mix)."""
    import numpy as np
    from audio import steel
    from quality_control import audio_v3 as A
    for k in "pnbrqk":
        plies = [{"ply": i + 1, "t0": 2 + 4 * i, "t1": 3.9 + 4 * i, "capture": {"id": "B"}, "promotion": None, "mate": False,
                  "moves": [{"id": "A", "from": "d4", "to": "e6" if k == "n" else "e5"}]} for i in range(8)]
        x = steel.sfx({"duration": 36, "pieces": [{"id": "A", "type": k}, {"id": "B", "type": "r"}], "plies": plies})
        x = x / max(1.0, np.abs(x).max()) + np.random.default_rng(1).standard_normal(len(x)) * 0.004
        rows = A.sfx_sync(x.astype("float32"), [{"t": steel.impact_time(p, steel.ATTACK_IMPACT[k])} for p in plies], steel.SR)
        assert min(r["rise_db"] for r in rows) >= 9 and all(r["in_sync"] for r in rows), (k, rows)


def test_clipping_is_counted_on_the_channels_of_the_film_not_on_a_mono_fold(tmp_path):
    """WCL085: two channels at 0.69 and 0.745 fold to 1.017 in ffmpeg's float mono; the film itself has no clipped sample."""
    import numpy as np
    import soundfile as sf
    from quality_control import audio_v3 as A
    t = np.arange(A.SR) / A.SR
    for peak, clean in ((0.75, True), (1.0, False)):
        x = peak * np.sin(2 * np.pi * 440 * t)
        sf.write(tmp_path / "x.wav", np.stack([x, x], 1), A.SR, subtype="FLOAT")
        assert (A.clipped_samples(tmp_path / "x.wav") == 0) == clean
    assert np.abs(A.decode(tmp_path / "x.wav")).max() > 1.2               # the fold that gave the false alarm


def test_the_queens_first_slash_is_the_steepest_sound_of_her_capture():
    """WCL085 move 34…Qxc5: her own draw ran into the first clash, and the second slash was measured as the blow (+128 ms)."""
    import numpy as np
    from audio import steel
    from quality_control import audio_v3 as A
    plies = [{"ply": i + 1, "t0": 2 + 4 * i, "t1": 3.9 + 4 * i, "capture": {"id": "B"},
              "moves": [{"id": "A", "from": "d4", "to": "e5"}]} for i in range(8)]
    x = steel.sfx({"duration": 36, "pieces": [{"id": "A", "type": "q"}, {"id": "B", "type": "r"}], "plies": plies})
    x = x / max(1.0, np.abs(x).max()) + np.random.default_rng(1).standard_normal(len(x)) * 0.004
    d = np.diff(A._db(A.rms_frames(A.band(x.astype("float32"), 3000, 9000, steel.SR), 240, 480)))
    for p in plies:
        i = round(steel.impact_time(p, steel.ATTACK_IMPACT["q"]) / 0.005)
        assert d[i - 8:i + 8].max() - d[i + 12:i + 30].max() >= 5, p["ply"]          # 2.1 at worst before


def test_the_elephant_roar_leaves_the_steel_band_to_the_clash():
    """WCL079 move 28…Bxg4: the brass of the trumpet covered the clash (5.0 dB of rise in the mix, QA needs 6)."""
    import numpy as np
    from audio import steel
    from quality_control import audio_v3 as A
    ply = {"ply": 56, "t0": 3.0, "t1": 5.4, "capture": {"id": "B"}, "moves": [{"id": "A", "from": "c8", "to": "g4"}]}
    x = steel.sfx({"duration": 9, "pieces": [{"id": "A", "type": "b"}, {"id": "B", "type": "n"}],
                   "plies": [{"t0": -1, "t1": -1, "moves": []}] * 55 + [ply]}, {56: 4.5})
    row = A.sfx_sync(x.astype("float32"), [{"t": 4.5}], steel.SR)[0]
    assert row["in_sync"] and row["rise_db"] >= 10                        # 8.0 before
    cry, rms = steel.trumpet(5), lambda y: 20 * np.log10(np.sqrt((y ** 2).mean()))
    assert abs(rms(steel._roar(cry)) - rms(cry)) < 1                      # still as loud a roar


def test_a_variation_that_was_really_played_is_not_labelled_as_not_the_game():
    """WCL062: the panel said "not the real game" over moves 12-13 exactly as they were played."""
    from cinematic_engine import broadcast as B
    b = chess.Board(); b.push_uci("e2e4")
    ev = [{"ply": 1, "impact_time": 1.0, "end_time": 9.0, "fen_after": b.fen()}]
    def blocks(pv):
        an = {"plies": [{"ply": 1, "uci": "e2e4", "best_uci": "e2e4", "label": "best", "played_pv": pv}, {"ply": 2, "uci": "e7e5"}, {"ply": 3, "uci": "g1f3"}]}
        return B.analysis_overlays({}, ev, an, [1])
    assert blocks(["e2e4", "e7e5", "g1f3"]) == ([], [])
    assert [x["text"] for x in blocks(["e2e4", "e7e5", "f2f4"])[1]] == ["e5 f4"]
