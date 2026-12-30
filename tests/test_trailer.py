"""Short trailer: tiêu đề mở đầu bằng tên danh thủ Việt Nam, kịch bản đúng ván, phụ đề không cắt lửng, chiếu hết phải chứng minh được."""
import json

import pytest

from cinematic_engine import trailer as T
from hub_quang_liem import shorts_seo as X
from quality_control import qa_short as QS
from quality_control import qa_trailer as Q

SPECS = sorted(X.SPECS.glob("QL*.json"))
load = lambda p: json.loads(p.read_text())


def test_thirty_titles_start_with_the_vietnamese_player():
    assert len(SPECS) == 30 and X.title_errors({p.stem: load(p)["seo"]["title"] for p in SPECS}) == []
    assert X.title_errors({"a": "Carlsen gặp Lê Quang Liêm"}) and X.title_errors({"a": "Lê Quang Liêm x", "b": "Lê Quang Liêm x"})


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_script_matches_the_game(p):
    sp = load(p)
    if not (T.ROOT / "work/episodes" / sp["code"] / "script.json").exists():
        pytest.skip("cần thư mục dựng của phim dài")
    assert T.errors(sp) == []


@pytest.mark.parametrize("p", SPECS, ids=lambda p: p.stem)
def test_captions_never_hang_on_a_loose_word(p):
    for x in load(p)["lines"]:
        cs = T.chunks(x["text"], 1.0, 4.0)
        assert " ".join(c["text"] for c in cs) == x["text"] and cs[0]["t0"] == 1.0 and abs(cs[-1]["t1"] - 5.0) < 0.01
        assert all(len(c["text"].split()) > 1 for c in cs)


def test_mate_claims_need_a_real_mate():
    an = {"plies": [{"san": s} for s in ("f3", "e5", "g4")]}
    assert T.proven({"after": 3, "moves": ["Qh4#"]}, an) and not T.proven({"after": 3, "moves": ["Qg5"]}, an) and not T.proven({"after": 3, "moves": ["Qh1"]}, an)


def test_judge_covers_the_same_categories_as_other_shorts():
    assert set(Q.CATEGORIES) == set(QS.CATEGORIES) and Q.SYSTEM != QS.SYSTEM


def test_voice_is_chosen_per_script_and_recordings_never_mix():
    assert all(T.giong_cua(load(p)) == "Thiện Minh" for p in SPECS)      # 30 Short đã giao giữ giọng cũ
    cau = "Xem trọn ván trong phim dài trên kênh nhé!"
    assert T.kho(cau) == T.kho(cau, "Hải Đăng") != T.kho(cau, "Thiện Minh")
    assert T.giong_cua({"code": "SH01"}) == "Hải Đăng"                         # kịch bản mới không cần ghi giọng


def test_young_voice_is_really_used(tmp_path, monkeypatch):
    from season03 import sua_loi as L
    goi, wav = [], tmp_path / "S1_0.wav"
    monkeypatch.setattr(T, "ROOT", tmp_path)
    monkeypatch.setattr(L, "takes", lambda ds, o, giong: goi.append((giong, o.name)) or {d["id"]: [(1.0, 0.5, wav)] for d in ds})
    monkeypatch.setattr(L, "hear", lambda ds, thu, o, chu: chu.update({wav: ds[0]["new"]}) or {wav: 1.0})
    sp = {"lines": [{"s": "hook", "text": "Bốn nước là hết ván!"}]}
    T.voices({**sp, "code": "QL01"}, tmp_path, set()); T.voices({**sp, "code": "SH01"}, tmp_path, set())
    assert goi == [("Thiện Minh", "thu"), ("Hải Đăng", "thu_Hải_Đăng")]
