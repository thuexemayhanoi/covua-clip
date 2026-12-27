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
