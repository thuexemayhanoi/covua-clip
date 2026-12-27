import numpy as np
import pytest


def test_only_the_wrong_line_changes_in_the_captions():
    from cinematic_engine.produce import caption_chunks
    from season03.sua_loi import swap_captions
    a, b = "Vua đen lui về e8. Đây là nước đi duy nhất giữ thế.", "Vua đen bước sang e8. Đây là nước đi duy nhất giữ thế."
    caps = caption_chunks("Câu trước.", 1.0, 1.5) + caption_chunks(a, 3.0, 3.0) + caption_chunks("Câu sau.", 7.0, 1.0)
    moi = swap_captions(caps, a, b, 3.0, 3.1)
    assert moi[0] == caps[0] and moi[-1] == caps[-1] and " ".join(c["text"] for c in moi[1:-1]) == b
    with pytest.raises(SystemExit): swap_captions(caps, "Câu khác.", b, 3.0, 3.0)


def test_sound_outside_the_fixed_line_stays_the_delivered_mix():
    from season03.sua_loi import splice
    sr = 1000; cu, moi = np.zeros((10 * sr, 2)), np.ones((10 * sr, 2))
    x = splice(cu, moi, sr, [(4.0, 6.0)])
    assert not x[:4 * sr].any() and not x[6 * sr + 1:].any() and (x[4100:5900] == 1).all()


def test_take_must_fit_the_old_slot_and_not_clip():
    from season03.sua_loi import choose
    ds = [(3.0, 1.0, "vo"), (3.9, 0.6, "dai"), (2.6, 0.7, "ngan"), (2.9, 0.7, "vua")]
    assert choose(ds, 3.5, 3.0)[2] == "vua"
    with pytest.raises(SystemExit): choose(ds, 2.0, 3.0)


def test_level_check_also_works_for_a_line_at_the_start_of_the_film():
    from season03.sua_loi import level_gap
    sr = 1000; a = np.random.default_rng(1).normal(0, 0.1, 20 * sr)
    assert level_gap(a, a, sr, [(0.7, 5.5), (12.0, 14.0)]) == 0
    assert level_gap(a, a / 2, sr, [(0.7, 5.5)]) == pytest.approx(6.02, abs=0.01)
    with pytest.raises(SystemExit): level_gap(a[:6 * sr], a[:6 * sr], sr, [(0.7, 5.5)])


def test_the_take_heard_correctly_wins_over_the_one_closest_in_length():
    from season03.sua_loi import choose
    ds = [(3.0, 0.6, "a"), (3.4, 0.6, "b"), (3.2, 0.6, "c"), (9.0, 0.6, "d")]
    assert choose(ds, 3.5, 3.0, {"a": 0.8, "b": 1.0, "c": 1.0, "d": 1.0})[2] == "c"


def test_a_film_over_the_send_limit_never_reuses_the_old_send_copy(tmp_path, monkeypatch):
    from season03 import sua_loi as L
    d = tmp_path / "WCL001"; d.mkdir(); film = d / "WCL001_FILM_1080p_v2.mp4"; film.write_bytes(b"moi" * 10)
    (d / "WCL001_SEND_1080p.mp4").write_bytes(b"cu")
    def nen(ep, mp4):
        out = L.S.DELIV / ep / f"{ep}_SEND_1080p.mp4"; assert not out.exists(); out.write_bytes(mp4.read_bytes()[:9]); return {"file": out.name}
    monkeypatch.setattr(L.S, "DELIV", tmp_path); monkeypatch.setattr(L.S, "send_copy", nen)
    monkeypatch.setattr(L.S, "SEND_MAX", 100); assert L.ban_gui("WCL001", 2, film) == film
    monkeypatch.setattr(L.S, "SEND_MAX", 10); ra = L.ban_gui("WCL001", 2, film)
    assert ra.name == "WCL001_SEND_1080p_v2.mp4" and ra.read_bytes() == b"moimoimoi" and L.S.DELIV == tmp_path
    assert (d / "WCL001_SEND_1080p.mp4").read_bytes() == b"cu"
