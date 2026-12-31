"""Loạt Phố Sáu Tư: dữ liệu 100 tập khớp danh mục tài sản, không lặp quá mức, không lộ tên giọng."""
import importlib.util
import json
import re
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



def test_lich_dang(tmp_path):
    """Chủ kênh chốt 31/12/2026: 2 phim mỗi ngày, 50 ngày, đăng trong khung 17-21h; hai phim cùng ngày khác nhóm chủ đề."""
    from openpyxl import load_workbook
    tap, ts = L.doc(), L.tai_san(); ma = {(x[1], x[3]): x[0] for x in ts}; E = {e["so"]: e for e in tap}
    assert L.MOI_NGAY * 50 == len(tap) and 17 <= L.GIO_DAU.hour <= L.GIO_CUOI.hour < 21
    lich = [s for d in L.xep_dot(tap, ts, ma) for s in d]
    assert not [x for x in zip(lich[::2], lich[1::2]) if E[x[0]]["nhom"] == E[x[1]]["nhom"]]
    L.ghi(str(tmp_path / "a.xlsx")); w = load_workbook(tmp_path / "a.xlsx")["Lịch đăng"]
    assert [w.cell(i, 7).value for i in range(2, 102)] == [f"PST{s:03d}" for s in lich] and w.max_row == 101


def test_tien_do(tmp_path, monkeypatch):
    """Tiến độ ghi ở tien-do.csv phải hiện trong Excel; bước lạ hay mã lạ thì báo lỗi."""
    import pytest
    from openpyxl import load_workbook
    assert set(L.tien_do().values()) <= set(L.BUOC)
    monkeypatch.setattr(L, "tien_do", lambda: {"PST012": "Đã dựng"}); L.ghi(str(tmp_path / "a.xlsx"))
    R = list(load_workbook(tmp_path / "a.xlsx")["100 tập"].values); k = R[0].index("Tiến độ")
    assert {r[0]: r[k] for r in R[1:] if r[k] != "Chưa viết"} == {"PST012": "Đã dựng"}
    monkeypatch.undo(); monkeypatch.setattr(L, "BUOC", ["x"]); (tmp_path / "tien-do.csv").write_text("ma,tien_do,ghi_chu\nPST001,Đã dựng,\n", encoding="utf-8")
    monkeypatch.setattr(L, "D", tmp_path)
    with pytest.raises(SystemExit): L.tien_do()

XUONG = ROOT / "pho-sau-tu" / "xuong"


def test_du_tai_san():
    """Mọi món trong danh mục đã có, trừ giọng nhân vật chờ chủ kênh duyệt và phần dựng song song; mọi món ghi đạt đều có tên trong đúng tệp mã."""
    ts = L.tai_san(); con = {x[3]: x[5] for x in ts if x[5] != "co"}
    assert con.pop("Chạy song song nhiều máy") == "mot"          # đã viết, chưa chạy thật trên GitHub
    assert len(con) == 8 and set(con.values()) == {"duyet"} and all(x[1] == "Giọng" for x in ts if x[3] in con)
    assert not set(L.QA) - {(x[1], x[3]) for x in ts}
    ma = {f.relative_to(XUONG).as_posix(): f.read_text(encoding="utf-8") for f in [*XUONG.glob("*.js"), *XUONG.glob("am/*.py")]}
    for q in L.QA.values():
        tep = [t for t in re.findall(r"[\w/]+\.(?:js|py)", q["tep"]) if t in ma]
        assert q["ket"] != "hỏng", q["ten"]
        if tep and q["ket"] == "đạt" and "kiem_tap.py" not in q["tep"]:
            assert any(f"{n}{q['ten']}{n}" in ma[t] for t in tep for n in "'\""), q["ten"]


def test_chia_khung():
    s = importlib.util.spec_from_file_location("chia", XUONG / "chia.py"); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
    for n in (1, 7, 378, 3840):
        for may in (1, 6, 8, 40, 99):
            d = [tuple(map(int, x.split("-"))) for x in C.chia(n, may)]
            assert [i for a, b in d for i in range(a, b + 1)] == list(range(n)) and len(d) <= 40


def test_am_thanh_tat_dinh():
    sys.path.insert(0, str(XUONG / "am")); import nhac as B; import tieng_dong as T  # noqa: E401
    assert {x["ten"] for x in L.QA.values() if x["loai"] == "Tiếng động"} == set(T.S)
    assert {x["ten"] for x in L.QA.values() if x["loai"] == "Nhạc"} == set(B.B_)
    for t in list(T.S)[::30]:
        a, b = T.lam(t), T.lam(t)
        assert (a == b).all() and abs(a).max() <= 1 and abs(a).max() > .01, t


def test_giong_mau():
    """Preset trùng tên người thật đã bị loại (LICENSE_REGISTER.md) thì mẫu giọng nhân vật cũng không được dùng."""
    J = json.loads((XUONG / "am" / "giong_mau.json").read_text(encoding="utf-8"))
    loai = re.findall(r'Preset "([^"]+)" bị loại', (ROOT / "LICENSE_REGISTER.md").read_text(encoding="utf-8")); assert loai
    assert not {x["voice"] for x in J["vai"]} & set(loai)
