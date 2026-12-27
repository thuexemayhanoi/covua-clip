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
    assert Q.mates_in_one(sp["fen"]) == [sp["answer"]]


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
    assert len(Q.mates_in_one("6k1/5ppp/8/8/8/8/8/QR4K1 w - - 0 1")) == 2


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
    sp = json.loads(SPECS[0].read_text()); sp.update(k)
    return sp


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_texts_only_name_the_mating_move(p):
    assert SH.text_errors(load(p)) == []


@pytest.mark.parametrize("line", ["Hậu trắng lên b7!", "Xe trắng lên d7!", "Đen đi, chiếu hết trong một nước.", "Vua trắng bị chiếu hết!", "Hậu đen lên d7!"])
def test_a_wrong_square_piece_or_side_is_refused(line):
    sp = _spec(); sp["voice"] = [dict(sp["voice"][0], text=line)]
    assert SH.text_errors(sp)


def test_facts_must_be_heard():
    assert SH.facts("Hậu trắng lên d7!") - SH.facts("Hậu trắng lên D7.") == set()
    assert SH.facts("Hậu trắng lên d7!") - SH.facts("Hậu trắng lên b7") == {"d7"}
    assert SH.facts("Vua đen bị chiếu hết!") - SH.facts("vua trắng bị chiếu hết") == {"đen"}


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
