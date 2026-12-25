"""Geometry guard for the owner-reviewed three-column 3D sample."""
from cinematic_engine.broadcast import LAYOUT32


def test_layout32_mobile_geometry():
    L = LAYOUT32
    assert L['left_w'] + L['center_w'] + L['right_w'] == 1920
    assert L['left_w'] > 490 and L['right_w'] > 440 and L['center_w'] < 990
    x, y = L['board_xy']
    bs = L['board_px']
    gx, gy, gw, gh = L['graph']
    hx, hy, hw, hh = L['hole']
    safe_bottom = 1080 - L['sub_h']
    assert 0 < x - 4 < x + bs + 4 < L['left_w']
    assert 0 < gx < gx + gw < L['left_w']
    # Black strip, the full 8x8 board and White strip remain separate from the graph.
    assert gy + gh + 10 <= y - 50
    assert y + bs + 50 <= safe_bottom
    assert L['left_w'] < hx and hx + hw < L['left_w'] + L['center_w']
    assert 0 <= hy and hy + hh <= safe_bottom
    assert all(v % 2 == 0 for v in L['hole'])  # ffmpeg yuv420 overlay
    assert bs % 8 == 0 and bs >= 512
