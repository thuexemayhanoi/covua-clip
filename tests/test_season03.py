from season03 import check


def test_season03_plan_is_legal_unique_and_in_length():
    assert check.check() == []


def test_duplicate_of_an_old_episode_is_caught(monkeypatch):
    real = check.old_episodes()
    g = check._j(check.GAMES)["games"][0]
    uci, _ = check._uci(check.ROOT / g["pgn_path"])
    monkeypatch.setattr(check, "old_episodes", lambda: real + [dict(real[0], ep="X", game="OTHER", uci=uci)])
    assert any("trùng nước đi" in e for e in check.check())


def test_game_from_an_old_match_is_caught(monkeypatch):
    real = check._j

    def fake(p):
        d = real(p)
        if p == check.SELECTION:
            r = d["replaced"][0]
            next(e for e in d["episodes"] if e["ep"] == r["ep"])["game"] = r["old_game"]
        return d
    monkeypatch.setattr(check, "_j", fake)
    assert any("cùng trận tranh ngôi" in e for e in check.check())
"""Season 03 (WCL051-WCL100): fact dossiers, the steel world of the commentary, the opening in front, the upload pack."""
import importlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setenv("COVUA_SEASON", "S03")
    import season01.run as R
    yield importlib.reload(R)
    monkeypatch.delenv("COVUA_SEASON")
    importlib.reload(R)


def test_every_episode_has_sourced_facts(run):
    assert [e["ep"] for e in run.episodes()] == [f"WCL{n:03d}" for n in range(51, 101)]
    for e in run.episodes():
        g = run.LEGENDS[e["game"]]
        assert len(g["facts"]) >= 3 and all(f["verified"] for f in g["facts"]), e["ep"]
        c = run.config(e["ep"])
        assert "LA MÃ" not in c["style"].upper()
        assert ("RIÊNG VÁN NÀY" in c["style"]) == c["format"].startswith("Người và máy")


def test_steel_world_bans_the_arena():
    from commentary import writer as W
    s = W.system_for("steel")
    assert "chiến binh La Mã" not in s and "KHÔNG viết" in s
    assert W.system_for(None) == W.SYSTEM
    ls = [{"text": "Khán đài đã kín người."}, {"text": "Hai hàng giáp đã đứng vào vị trí."}]
    assert [x["i"] for x in W.world_issues(ls, "steel")] == [0] and W.world_issues(ls, None) == []


def test_chapters_move_with_the_opening(run):
    assert run.shift_chapters([(0.0, "Mở đầu"), (42.0, "Khai cuộc")], 10) == [(0.0, "Mở đầu"), (52.0, "Khai cuộc")]


def test_upload_pack(run, tmp_path, monkeypatch):
    monkeypatch.setattr(run, "ROOT", tmp_path)
    (tmp_path / "a.srt").write_text("1\n"), (tmp_path / "a.jpg").write_bytes(b"x")
    s = {"main_title": "T", "titles": ["T", "U"], "description": "D", "primary_keyword": "k", "related_keywords": ["từ khóa %d" % i for i in range(90)],
         "hashtags": ["#a"], "pinned_comment": "p", "engagement_question": "q", "thumbnail_text": "X"}
    d = run.publish_pack("WCL051", {"file": "f.mp4", "sha256": "0"}, tmp_path / "a.srt", tmp_path / "a.jpg", s, [(0.0, "Mở đầu"), (52.0, "B")], 100.0)
    j = json.loads((d / "WCL051.json").read_text())
    assert sorted(p.name for p in d.iterdir()) == ["WCL051.jpg", "WCL051.json", "WCL051.srt"]
    assert sum(len(t) + 1 for t in j["tags"]) <= 500 and j["chapters"][0]["time"] == "0:00"
    assert j["title"] == "T" and j["description"] and j["keywords"] and j["hashtags"] and j["metadata"]["season"] == 3


def test_doubled_hon_is_read_once():
    from commentary import writer as W
    out = W.undouble([{"text": "Đen hơn hơn tám tốt."}, {"text": "Trắng hơn ba tốt, hơn nữa còn chủ động."}])
    assert [l["text"] for l in out] == ["Đen hơn tám tốt.", "Trắng hơn ba tốt, hơn nữa còn chủ động."]


def test_failed_episode_is_not_packaged(monkeypatch):
    """Season 03: every item 7/10 or more, or the episode waits as REVIEW and nothing is delivered."""
    from season01 import run as R
    if not R._S.get("opening"):
        monkeypatch.setitem(R._S, "opening", True)
    st, seen = {"stages": {}, "status": "NEW"}, []
    monkeypatch.setattr(R, "load_state", lambda ep: st)
    monkeypatch.setattr(R, "save_state", lambda s: None)
    monkeypatch.setattr(R, "stage", lambda s, name, ok, fn: (seen.append(name), {"verdict": "FAIL", "scores": {"combat": 6.5}, "failed": ["combat"]})[1])
    R.run_ep("WCL051", 1, False)
    assert "deliver" not in seen and st["status"] == "REVIEW" and "combat 6.5" in st["review_reason"]


def test_until_stops_after_the_named_stage(monkeypatch):
    """--until script makes the voice only: no render and no paid QA before the pilot has passed."""
    from season01 import run as R
    monkeypatch.setattr(R, "save_state", lambda s: None)
    for until, want in (("verify", ["verify"]), ("script", ["verify", "script"]), ("render", ["verify", "script", "render"]),
                        ("qa", ["verify", "script", "render", "qa"]), ("deliver", list(R.STAGES))):
        seen = []
        monkeypatch.setattr(R, "load_state", lambda ep: {"stages": {}, "status": "NEW"})
        monkeypatch.setattr(R, "stage", lambda s, name, ok, fn: (seen.append(name), {"verdict": "PASS"})[1])
        R.run_ep("WCL057", 1, False, until)
        assert seen == want


def test_reviewed_script_is_not_rewritten_by_the_audit(monkeypatch, tmp_path):
    from commentary import claude_client as cc
    from season01 import run as R
    monkeypatch.setattr(R, "WORK", tmp_path)
    sp = tmp_path / "episodes" / "WCL057" / "script.json"
    sp.parent.mkdir(parents=True)
    sp.write_text(json.dumps({"reviewed": True, "lines": [{"anchor": "ply", "ply": 1, "text": "Tốt e2 lên e4."}, {"anchor": "outro", "ply": 0, "text": "Hết."}]}))
    monkeypatch.setattr(cc, "ask_json", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no paid call expected")))
    R.audit_facts("WCL057", {"game": "NY1857_PAUMOR"})
    R.audit_outro("WCL057", {"game": "NY1857_PAUMOR"})
    assert [l["text"] for l in json.loads(sp.read_text())["lines"]] == ["Tốt e2 lên e4.", "Hết."]


def test_mate_count_is_what_is_left_after_the_move():
    from season01 import run as R
    an = json.loads((R.ROOT / "evidence" / "analysis" / "HIST_CENTURY.json").read_text())
    facts = R.ply_facts(an)
    assert "còn 4 nước nữa là chiếu hết (Đen thắng)" in facts[71]      # 36...Ng3+, then 37...Bb4+ to 41...Rc2#
    assert not any("còn 0" in f for f in facts)


def test_edited_line_reopens_the_voice_stage(monkeypatch, tmp_path):
    import os
    from season01 import run as R
    monkeypatch.setattr(R, "WORK", tmp_path)
    monkeypatch.setattr(R, "save_state", lambda s: None)
    sp = tmp_path / "episodes" / "WCL062" / "script.json"
    sp.parent.mkdir(parents=True)
    sp.write_text(json.dumps({"lines": [{"id": "L001", "text": "Một."}]}))
    done = {"done": True, "finished_utc": "2026-12-26T09:00:00Z"}
    st = {"ep": "WCL062", "stages": {"script": dict(done, lines_sha=R.lines_sha("WCL062")), "render": dict(done)}}
    assert not R.reopen_edited_script(st)
    sp.write_text(json.dumps({"lines": [{"id": "L001", "text": "Hai."}]}))
    assert R.reopen_edited_script(st) and st["stages"] == {}
    old = {"ep": "WCL062", "stages": {"script": dict(done)}}            # no hash yet: decided by the file time
    os.utime(sp, (1, 1))
    assert not R.reopen_edited_script(old)
    os.utime(sp)
    assert R.reopen_edited_script(old)


def test_old_layout_is_planned_again_only_before_the_render(monkeypatch):
    from season01 import run as R
    monkeypatch.setattr(R, "save_state", lambda s: None)
    monkeypatch.setattr(R, "_S", dict(R._S, opening=True))
    monkeypatch.setattr(R, "lines_sha", lambda ep: "x")
    def st(sig, **more):
        return {"ep": "WCL057", "stages": {"script": {"done": True, "finished_utc": "2026-12-26T09:00:00Z", "lines_sha": "x", "plan_sig": sig}, **more}}
    assert not R.reopen_edited_script(st(R.plan_sig("WCL051")))
    assert R.reopen_edited_script(st("old"))
    assert not R.reopen_edited_script(st("old", render={"done": True}))


def test_reuse_keeps_only_segments_without_captures():
    from cinematic_engine.reuse_segments import keep
    plan = {"fps": 30, "plies": [{"t0": 20.0, "t1": 24.0, "capture": {"id": "x"}}, {"t0": 40.0, "t1": 43.0}]}
    assert [keep(plan, i, 240) for i in range(6)] == [True, True, False, False, True, True]   # đoạn 8 giây; đoạn 3 còn 0,9 giây sau cú ăn


def test_full_figure_close_up_is_switched_on_for_one_episode_only(tmp_path):
    from cinematic_engine.reuse_segments import bat_vua
    p = tmp_path / "battle.json"; goc = {"fps": 30, "canCanh": {"w": 434, "h": 264, "cua": [[1, 2, 1]]}, "plies": []}
    p.write_text(json.dumps(goc))
    for _ in range(2):   # chạy lại không đổi thêm gì, kế hoạch cũ vẫn là bản chưa có cờ
        assert json.loads(bat_vua(p).read_text()) == goc
        assert json.loads(p.read_text()) == {**goc, "canCanh": {**goc["canCanh"], "vua": True}}
    p.write_text(json.dumps({"plies": []}))
    with pytest.raises(SystemExit): bat_vua(p)


def test_pin_label_only_for_a_real_pin_made_by_the_move():
    from cinematic_engine.broadcast import shown_pin
    pin = lambda **e: {"type": "pin", "evidence": e}
    assert shown_pin(pin(pinned_piece="Mã", relative=True)) and shown_pin(pin(pinned_piece="Tốt", to_king="g8"))
    assert not shown_pin(pin(pinned_piece="Tốt", relative=True)) and not shown_pin(pin(pinned_piece="Mã", self=True))
    assert shown_pin({"type": "fork"})


def test_reuse_segments_sets_the_old_film_aside(tmp_path):
    from cinematic_engine.reuse_segments import set_aside
    m, st, qa = tmp_path / "WCL999_MASTER_1080p.mp4", tmp_path / "st.json", tmp_path / "WCL999_v3.json"
    m.write_bytes(b"cu"); m.with_suffix(".stamp.json").write_text("{}"); qa.write_text('{"mean": 8}')
    st.write_text(json.dumps({"stages": {"script": {"done": True}, "render": {"done": True}, "qa": {"done": True}}}))
    r = set_aside("WCL999", m, st, qa)
    assert not m.exists() and not m.with_suffix(".stamp.json").exists() and (tmp_path / r["set_aside"][m.name]).read_bytes() == b"cu"
    assert list(json.loads(st.read_text())["stages"]) == ["script"] and (tmp_path / "WCL999_r1_v3.json").exists()
    st.write_text(json.dumps({"stages": {"deliver": {"done": True}}}))
    with pytest.raises(SystemExit): set_aside("WCL999", m, st, qa)


def test_thumbnail_shows_the_move_its_words_name():
    from season01 import run as S
    plies = [{"ply": i} for i in range(1, 50)]
    assert S.thumbnail_ply(plies, [16, 24, 39], "NƯỚC 20 QUYẾT ĐỊNH")["ply"] == 39
    assert S.thumbnail_ply(plies, [16, 24], "NƯỚC 18 QUYẾT ĐỊNH")["ply"] == 35     # no think moment there: White's move 18
    assert S.thumbnail_ply(plies, [16, 24, 39], "KASPAROV VS DEEP BLUE")["ply"] == 16
    assert S.thumbnail_ply(plies, [16, 24, 39], "THẦN ĐỒNG 13 TUỔI")["ply"] == 16
    assert S.thumbnail_ply(plies, [16, 24, 39], "CARLSEN BỎ LỠ CHIẾU HẾT", 35)["ply"] == 35     # the matrix names the move (QL09)


def test_thumbnail_keeps_a_number_with_its_word():
    """QL17 was delivered as "VÁN / 1 CHUNG / KẾT", QL06 as "THẮNG LẦN / 2 TRONG / NGÀY"."""
    from season01.run import thumb_cuts
    lines = lambda t: [" / ".join(" ".join(l) for l in ls) for ls in thumb_cuts(t)]
    assert "VÁN / 1 CHUNG / KẾT" not in lines("VÁN 1 CHUNG KẾT") and "VÁN 1 / CHUNG KẾT" in lines("VÁN 1 CHUNG KẾT")
    assert "THẮNG LẦN / 2 TRONG / NGÀY" not in lines("THẮNG LẦN 2 TRONG NGÀY")
    assert "NƯỚC / 17 QUYẾT / ĐỊNH" not in lines("NƯỚC 17 QUYẾT ĐỊNH")
    assert "RÉTI 33 / NƯỚC" not in lines("RÉTI 33 NƯỚC") and "103 / NƯỚC!" in lines("103 NƯỚC!")
    assert "RUY / LOPEZ BÓP / NGHẸT" not in lines("RUY LOPEZ BÓP NGHẸT") and "RUY LOPEZ / BÓP NGHẸT" in lines("RUY LOPEZ BÓP NGHẸT")
