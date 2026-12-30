"""Loạt Phố Sáu Tư: dữ liệu 100 tập khớp danh mục tài sản, không lặp quá mức, không lộ tên giọng."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "pho-sau-tu" / "matrix"), str(ROOT / "tts")]
import giong  # noqa: E402
import lam_excel as L  # noqa: E402


def test_du_lieu():
    tap, ts = L.doc(), L.tai_san(); ma = {(x[1], x[3]): x[0] for x in ts}
    assert len(ma) == len(ts)
    assert L.kiem(tap, ts, ma) == []          # can() báo KeyError nếu tập nhắc món chưa có trong danh mục
    assert not giong.lo_ten([tap, ts])


def test_lich():
    tap, ts = L.doc(), L.tai_san(); ma = {(x[1], x[3]): x[0] for x in ts}; E = {e["so"]: e for e in tap}
    lich = [s for d in L.xep_dot(tap, ts, ma) for s in d]
    assert sorted(lich) == list(range(1, 101)) and lich[0] == 1 and lich[-1] == 100
    assert not [b for a, b in zip(lich, lich[1:]) if E[a]["mo"] == E[b]["mo"] or E[a]["nguoi"] == E[b]["nguoi"]]
