"""Giọng của kênh và chốt chặn tên giọng trong kịch bản."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from commentary import writer
from tts import giong as G

ROOT = Path(__file__).resolve().parents[1]
KICH_BAN = ["hub_quang_liem/shorts", "season03/shorts", "season03/scripts", "evidence/season03/scripts", "evidence/hub_quang_liem/scripts", "hub_shorts", "seo"]


def test_new_work_uses_the_channel_voice_and_old_work_keeps_its_own(tmp_path):
    assert G.GIONG_KENH == "Hải Đăng"
    assert {G.giong_cho(c) for c in ("SH01", "DB1", "WCL101", "PST001")} == {"Hải Đăng"}
    assert {G.giong_cho(c) for c in ("QL01", "QL30", "WCL001", "WCL050")} == {"Thiện Minh"}
    m = tmp_path / "manifest.json"; m.write_text(json.dumps({"L001": {"voice": "Thiện Minh"}}))
    assert G.giong_cho("WCL101", m) == "Thiện Minh"          # tập đang thu dở không đổi giọng giữa chừng


@pytest.mark.parametrize("cau", ["Mình là Hải Đăng đây!", "GIỌNG ĐỌC: HẢI ĐĂNG", "#HảiĐăng", "Hải-Đăng kể chuyện", "giong Hai Dang", "Ha\u0309i \u0110a\u0306ng"])
def test_voice_name_is_caught(cau):
    assert G.lo_ten({"lines": [{"text": cau}]})
    assert "voice_name" in {x["kind"] for x in writer.validate([{"anchor": "outro", "text": cau}], {"plies": []})}


@pytest.mark.parametrize("cau", ["Cả hai đang tranh nhau cột mở.", "Hai dáng quân khác nhau.", "Đăng ký kênh nhé!", "Thai dangerous attack"])
def test_ordinary_words_pass(cau):
    assert not G.lo_ten({"title": cau})


def test_config_fields_may_hold_the_name_but_titles_may_not():
    assert not G.lo_ten({"giong": "Hải Đăng", "lines": [{"text": "Bốn nước là hết ván!"}]})
    assert G.lo_ten({"giong": "Hải Đăng", "titles": {"end": ["CÙNG HẢI ĐĂNG"]}}) == ["titles.end[0]: CÙNG HẢI ĐĂNG"]


def test_recorder_refuses_the_name(tmp_path):
    p = tmp_path / "lines.json"; p.write_text(json.dumps([{"id": "L001", "text": "Xin chào, mình là Hải Đăng."}]))
    r = subprocess.run([sys.executable, "tts/vieneu_tts.py", "--lines", str(p), "--out", str(tmp_path)], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode and "tên giọng" in r.stderr


def test_no_script_or_seo_in_the_repo_has_the_name():
    r = subprocess.run([sys.executable, "tts/giong.py", *[d for d in KICH_BAN if (ROOT / d).exists()]], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
