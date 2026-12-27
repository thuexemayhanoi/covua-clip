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
