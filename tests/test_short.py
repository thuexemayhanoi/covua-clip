"""Short dọc: kịch bản hợp lệ, câu đố chỉ có một lời giải, chữ nằm ngoài giao diện YouTube, và luật chấm không tự nới."""
import json
from pathlib import Path

import pytest
from PIL import Image

from cinematic_engine import short as SH
from quality_control import qa_short as Q

SPECS = sorted((SH.ROOT / "season03" / "shorts").glob("*.json"))
load = lambda p: json.loads(p.read_text())


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_puzzle_has_exactly_one_answer(p):
    sp = load(p)
    assert [v for v in SH.answers(sp["fen"]).values()] == [[sp["answer"]]] and SH.hidden_action(sp) == []


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_sections_and_voice_fill_the_clip_without_overlap(p):
    sp = load(p); c = list(SH.cuts(sp).values())
    assert c[0][0] == 0 and c[-1][1] == round(sp["seconds"] * SH.FPS) and all(a < b for a, b in c)
    assert all(x[1] == y[0] for x, y in zip(c, c[1:]))
    v = sp["voice"]
    assert all(x["t"] + x["slot"] <= y["t"] + 0.2 for x, y in zip(v, v[1:])) and v[-1]["t"] + v[-1]["slot"] <= sp["seconds"]
    a, b = (q / SH.FPS for q in SH.cuts(sp)["clash"])      # intro chỉ có tiếng động
    assert all(x["t"] + x["slot"] <= a or x["t"] >= b for x in v)


def test_low_captions_stay_left_of_the_button_column():
    im = Image.new("RGBA", (SH.W, SH.H))
    box = SH.pill(im, "Một câu phụ đề rất dài để thử xem khung có tự thu lại không", 1400)
    assert box[2] <= SH.SAFE["right"]
    assert Q.unsafe([{"where": "x", "text": "t", "box": box}]) == []


@pytest.mark.parametrize("box", [[100, 60, 900, 180], [100, 1500, 700, 1600], [300, 1350, 1000, 1450], [-5, 400, 500, 500]])
def test_text_under_the_youtube_interface_is_reported(box):
    assert Q.unsafe([{"where": "x", "text": "t", "box": box}])


def test_two_mates_are_reported():
    assert len(SH.answers("6k1/5ppp/8/8/8/8/8/QR4K1 w - - 0 1")) == 2


def test_two_promotions_on_one_square_are_one_answer():
    assert [sorted(v) for v in SH.answers("6k1/P4ppp/8/8/8/8/8/6K1 w - - 0 1").values()] == [["a8=Q#", "a8=R#"]]


def test_verdict_needs_every_gate_and_every_score():
    ok, s = {"a": {"pass": True}}, {k: {"score": 7.0} for k in Q.CATEGORIES}
    assert Q.verdict(ok, s) == ("PASS", [])
    assert Q.verdict(ok, None)[0] == "INCOMPLETE"
    assert Q.verdict({"a": {"pass": None}}, s)[0] == "INCOMPLETE"
    assert Q.verdict({"a": {"pass": False}}, s) == ("FAIL", ["a"])
    assert Q.verdict(ok, s | {"hook": {"score": 6.99}}) == ("FAIL", ["hook"])


def test_session_scores_are_only_ever_lowered():
    assert all(Q.score(k, 8.0) <= 8.0 for k in Q.CATEGORIES) and Q.score("mobile", 8.0) == 7.1 and Q.score("hook", 8.0) == 7.5


def test_the_session_judge_is_recognised_and_corrected():
    from commentary.claude_client import SESSION_MODEL
    raw = {"scores": {k: {"score": 7.5, "issues": []} for k in Q.CATEGORIES}}
    ss = Q.final_scores(raw | {"model": SESSION_MODEL})
    assert ss["mobile"] == {"score": 6.6, "raw": 7.5, "issues": []} and ss["hook"]["score"] == 7.0
    assert all(v["score"] == 7.5 for v in Q.final_scores(raw | {"model": "api"}).values())
    assert Q.final_scores({"skipped": "x"}) is None


def _spec(**k):
    sp = load(SH.ROOT / "season03" / "shorts" / "WCL099.json"); sp.update(k)
    return sp


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_texts_only_name_the_mating_move_and_sourced_numbers(p):
    assert SH.text_errors(load(p)) == [] and SH.source_errors(load(p)) == []


@pytest.mark.parametrize("line", ["Hậu trắng lên b7!", "Xe trắng lên d7!", "Đen đi, chiếu hết trong một nước.", "Vua trắng bị chiếu hết!", "Hậu đen lên d7!",
                                  "Hậu trắng lên f5!", "Đáp án: Hậu f5!", "Đen thắng!", "Đen chiếu hết trong một nước.", "Vua trắng ngã xuống!", "Vua trắng đã bị chiếu hết!", "Trắng thua.",
                                  "Đen đã thắng!", "Đen vừa chiếu hết!", "Trắng đã thua!", "Đen hạ gục trắng!", "Đáp án: vua d7", "Trắng đi tốt d7!", "Chiếu hết trong năm nước!", "Chiếu hết trong hai nước!"])
def test_a_wrong_square_piece_or_side_is_refused(line):
    sp = _spec(); sp["voice"] = [dict(sp["voice"][0], text=line)]
    assert SH.text_errors(sp)


def _only(fen, answer, line):
    return SH.text_errors(_spec(fen=fen, answer=answer, voice=[{"id": "S", "t": 0, "slot": 1, "text": line}], **{k: {"title": [], "hook": ""} for k in ("puzzle", "move", "close", "end")}))


def test_black_may_give_mate():
    fen, a = "6k1/8/8/8/8/8/r4PPP/1r4K1 b - - 0 1", None
    a = next(iter(SH.answers("1r4k1/8/8/8/8/8/5PPP/6K1 b - - 0 1").values()))[0]
    fen = "1r4k1/8/8/8/8/8/5PPP/6K1 b - - 0 1"
    assert a == "Rb1#" and not _only(fen, a, "Đen đi, xe đen xuống b1, vua trắng bị chiếu hết!") and not _only(fen, a, "Đen thắng!")
    assert _only(fen, a, "Trắng thắng!") and _only(fen, a, "Vua đen bị chiếu hết!") and _only(fen, a, "Trắng đi")


def test_promotion_and_capture_may_be_told():
    p = "6k1/P4ppp/8/8/8/8/8/6K1 w - - 0 1"
    assert not _only(p, "a8=Q#", "Tốt trắng phong hậu ở a8, chiếu hết!") and _only(p, "a8=Q#", "Tốt trắng phong mã")
    c = "6k1/5p1p/7Q/8/8/3B4/8/6K1 w - - 0 1"
    assert "Qxh7#" not in sum(SH.answers(c).values(), []) or not _only(c, "Qxh7#", "Hậu trắng ăn tốt đen ở h7!")
    c = "5rk1/5ppp/8/7Q/8/3B4/8/6K1 w - - 0 1"
    assert SH.answers(c) and not _only(c, "Qxh7#", "Hậu trắng ăn tốt đen ở h7, chiếu hết!")
    assert not _only(c, "Qxh7#", "Nước đi tốt nhất là gì?")


def test_facts_must_be_heard():
    assert SH.lost_facts("Hậu trắng lên d7!", "Hậu trắng lên D 7.") == [] == SH.lost_facts("Xe trắng về c1", "xe trắng về xê một")
    assert SH.lost_facts("Hậu trắng lên d7!", "Hậu trắng lên b7") == ["d7"]
    assert SH.lost_facts("Vua đen bị chiếu hết!", "vua trắng bị chiếu hết") == ["đen"]
    assert SH.lost_facts("mới mười ba tuổi", "mới 13 tuổi") == [] and SH.lost_facts("mới mười ba tuổi", "mới mười bảy tuổi") == ["13"]


def test_numbers_are_read_from_words():
    assert SH.numbers("hai mươi lăm nước, năm 2004, ô d7, mười ba tuổi") == {25, 2004, 13}
    assert SH.numbers("mười năm sau, hai mươi năm sau") == {10, 20} and SH.numbers("mười lăm nước, năm nước, tư thế") == {15, 5}
    assert SH.numbers("hai trăm ván, một trăm linh ba nước, một trăm hai mươi tư ô") == {200, 103, 124}


@pytest.mark.parametrize("line", ["Một nước đi ấn tượng!", "Carlsen đã chơi tốt!", "Vua đen đi đâu cũng bị bắt!", "Tư thế của vua đen thật buồn!",
                                  "Năm 2004 Carlsen mới mười ba tuổi.", "Hậu trắng từ f5 lên d7!", "Carlsen thắng ra sao?", "Trắng đã thắng!"])
def test_true_lines_are_not_refused(line):
    sp = _spec(); sp["voice"] = [dict(sp["voice"][1], text=line)]
    assert SH.text_errors(sp) == [] == SH.source_errors(sp)


@pytest.mark.parametrize("line", ["Ernst thắng ra sao?", "Carlsen đã thua!"])
def test_the_winner_is_named_right(line):
    sp = _spec(); sp["end"] = dict(sp["end"], hook=line)
    assert SH.source_errors(sp)


def test_an_unsourced_number_is_refused():
    sp = _spec(); sp["voice"] = [dict(sp["voice"][3], text="Khi đó Magnus Carlsen mới mười hai tuổi.")]
    assert SH.source_errors(sp)


def test_voice_must_fit_its_section():
    cut = SH.cuts(_spec()); v = {"id": "S", "seconds": 1.0}
    SH.check_voice([dict(v, t=0.1), dict(v, t=1.1), dict(v, t=13.9)], cut)
    for ds in ([dict(v, t=3.3)], [dict(v, t=2.9)], [dict(v, t=14.6)], [dict(v, t=0.1), dict(v, t=0.9)]):
        with pytest.raises(ValueError):
            SH.check_voice(ds, cut)


def test_action_under_the_buttons_is_reported():
    assert SH.hidden_action({"fen": "7k/8/8/8/8/6n1/r5PP/7K b - - 0 1", "answer": "Ra1#"}) == ["h1"]


def test_a_bad_spec_stops_before_any_work():
    for why, bad in (("đúng một lời giải", {"answer": "Qf4"}), ("move: cần đúng 1 dòng", {"move": dict(_spec()["move"], title=["A", "B"])}),
                     ("close: thiếu camera", {"close": {k: v for k, v in _spec()["close"].items() if k != "camera"}})):
        with pytest.raises(ValueError, match=why):
            SH.preflight(_spec(**bad))


def test_captions_never_overlap_on_screen():
    vo = [{"text": "Trắng đi, chiếu hết trong một nước. Bạn thấy không?", "t": 0.12, "seconds": 2.56}, {"text": "Hậu trắng lên d7!", "t": 5.0, "seconds": 1.36}]
    c = SH.captions(vo, SH.cuts(_spec()))
    assert len(c) == 3 and all(x["t1"] <= y["t0"] for x, y in zip(c, c[1:])) and c[-1]["t1"] > 6.3


def _battle(sp):
    return {"plies": [{"t0": 901.3, "t1": 902.3, "fen_before": "x", "san": "Rf6"}, {"t0": 909.803, "t1": 912.803, "fen_before": sp["fen"], "san": sp["answer"]}]}


def test_the_puzzle_must_be_shot_while_the_board_is_still():
    sp = _spec(); assert SH.mating_ply(sp, _battle(sp))["san"] == sp["answer"]
    for k, a in (("puzzle", 867.0), ("puzzle", 908.0), ("end", 901.5)):
        with pytest.raises(ValueError):
            SH.mating_ply(dict(sp, **{k: dict(sp[k], **{"from": a})}), _battle(sp))
    with pytest.raises(ValueError):
        SH.mating_ply(dict(sp, move=dict(sp["move"], **{"from": 700.0})), _battle(sp))


def test_stroke_counts_as_part_of_the_letters():
    im = Image.new("RGBA", (SH.W, SH.H)); a = SH.text(im, "ĐÁP ÁN", 274, 122)
    assert abs(a[1] - im.getbbox()[1]) <= 2 and abs(a[3] - im.getbbox()[3]) <= 2


def test_scores_outside_the_scale_are_refused():
    with pytest.raises(ValueError):
        Q.final_scores({"model": "api", "scores": {k: {"score": 95, "issues": []} for k in Q.CATEGORIES}})


def test_the_short_judge_is_the_same_model_as_for_long_films():
    from commentary.claude_client import MODEL_FOR
    assert MODEL_FOR["vision_qa_short"] == MODEL_FOR["vision_qa_v3"]


def test_slices_of_other_frames_are_not_reused(tmp_path, monkeypatch):
    from cinematic_engine import v3_render as R
    keys = []
    monkeypatch.setattr(R, "_segment", lambda plan, page, d, i, a, b, crf, preset, key: keys.append(key))
    monkeypatch.setattr(R.subprocess, "run", lambda *a, **k: None)
    plan = tmp_path / "p.json"; plan.write_text("{}")
    for a in (0, 5):
        R.layer_slices(plan, "arena", tmp_path / "s", a, a + 10, 1)
    assert len(set(keys)) == 2


def test_a_caption_ends_at_the_cut_and_speech_may_not_cross_it():
    cut = SH.cuts(_spec()); het = cut["close"][1] / SH.FPS
    v = {"text": "Vua đen bị chiếu hết!", "seconds": 1.4}
    assert SH.captions([dict(v, t=het - 1.45)], cut)[-1]["t1"] == round(het, 3)
    for t in (het - 1.0, cut["clash"][0] / SH.FPS + 0.1):
        with pytest.raises(ValueError):
            SH.captions([dict(v, t=t)], cut)


@pytest.fixture
def film(tmp_path, monkeypatch):
    """Một bản dựng giả: đủ tệp để thử sổ sách của QA mà không dựng phim."""
    import hashlib
    monkeypatch.setattr(Q, "ROOT", tmp_path); (tmp_path / "evidence" / "qa").mkdir(parents=True)
    v, w = tmp_path / "A.mp4", tmp_path / "A"; w.mkdir(); v.write_bytes(b"film")
    (w / "spec.json").write_text(json.dumps(_spec())); (w / "film.json").write_text(json.dumps({"sha256": hashlib.sha256(b"film").hexdigest()}))
    ok = {"scores": {k: {"score": 8, "issues": []} for k in Q.CATEGORIES}, "model": "api"}
    monkeypatch.setattr(Q, "judge", lambda *a: ok)
    monkeypatch.setattr(Q, "gates", lambda *a: {"speech": {"pass": True}})
    return v


def test_one_judging_per_film_even_under_another_name(film):
    assert Q.run(_spec(), film)["verdict"] == "PASS"
    with pytest.raises(SystemExit):
        Q.run(_spec(), film)
    b = film.with_name("B.mp4"); b.write_bytes(film.read_bytes()); film.with_suffix("").rename(b.with_suffix(""))
    with pytest.raises(SystemExit):
        Q.run(_spec(), b)


def test_a_missing_measurement_does_not_use_up_the_judging(film, monkeypatch):
    monkeypatch.setattr(Q, "gates", lambda *a: {"speech": {"pass": None}})
    assert Q.run(_spec(), film)["verdict"] == "INCOMPLETE"
    monkeypatch.setattr(Q, "gates", lambda *a: {"speech": {"pass": True}})
    assert Q.run(_spec(), film)["verdict"] == "PASS"


def test_another_film_or_an_edited_spec_is_refused(film):
    with pytest.raises(SystemExit):
        Q.run(_spec(seconds=14.0), film)
    film.write_bytes(b"other")
    with pytest.raises(SystemExit):
        Q.run(_spec(), film)


def test_a_marked_copy_keeps_the_scores_of_its_source(film, monkeypatch):
    w = film.with_suffix(""); c = film.with_name("A_CVW1.mp4"); c.write_bytes(b"film+mark")
    monkeypatch.setattr(Q, "same_picture", lambda a, b: True)
    assert Q.run(_spec(), c, work=w)["verdict"] == "INCOMPLETE"                   # bản gốc chưa chấm
    goc = Q.run(_spec(), film); p = film.parent / "evidence" / "qa" / "A_short.json"; cu = p.read_text()
    r = Q.run(_spec(), c, work=w)
    assert r["verdict"] == "PASS" and r["scores"] == goc["scores"] and r["judge"]["from"] == "A_short.json"
    with pytest.raises(SystemExit):
        Q.run(_spec(), film, work=w)                                             # chỉ rõ thư mục cũng không được chấm lại bản gốc
    assert p.read_text() == cu
    monkeypatch.setattr(Q, "same_picture", lambda a, b: False)
    with pytest.raises(SystemExit):
        Q.run(_spec(), c, work=w)
