from core.types import Face
from tracking.controller_math import FilterState, TrackParams, compute_step


def step(cx, cy, **kw):
    p = TrackParams(smoothing=0.0, **kw)
    return compute_step(Face(cx, cy, 0.2), FilterState(), p)


def test_centered_face_does_not_move():
    assert step(0.5, 0.5) == (0.0, 0.0)


def test_inside_deadzone_does_not_move():
    assert step(0.54, 0.46) == (0.0, 0.0)


def test_direction_follows_sign():
    d_pan, _ = step(0.8, 0.5)
    assert d_pan > 0
    d_pan_neg, _ = step(0.8, 0.5, pan_sign=-1)
    assert d_pan_neg == -d_pan


def test_step_is_limited():
    d_pan, d_tilt = step(1.0, 0.0, kp_deg=100, max_step_deg=2.0)
    assert d_pan == 2.0 and d_tilt == -2.0


def test_aim_point_shifts_target():
    # 目標在 y=0.4：臉在 0.4 時不動
    assert step(0.5, 0.4, aim_y=0.4) == (0.0, 0.0)


def test_smoothing_reduces_jump():
    p = TrackParams(smoothing=0.8, max_step_deg=100)
    st = FilterState()
    compute_step(Face(0.5, 0.5, 0.2), st, p)            # 先在中央
    smooth_pan, _ = compute_step(Face(0.9, 0.5, 0.2), st, p)
    raw_pan, _ = step(0.9, 0.5, max_step_deg=100)
    assert 0 <= smooth_pan < raw_pan
