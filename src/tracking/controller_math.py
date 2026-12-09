"""追蹤的數學部分：由臉的偏移算出底座與手腕要轉幾度。不碰硬體，方便單獨測試與調參。

每一幀：
  偏移 = 臉中心 - 目標位置 aim
  平滑：和上一幀的偏移加權平均
  死區：偏移小於 deadzone 就不動（超過的部分才算）
  比例控制：角度 = 偏移 × kp_deg × 方向
  限速：每幀不超過 max_step_deg
"""
from __future__ import annotations

from dataclasses import dataclass

from core.types import Face


@dataclass
class TrackParams:
    aim_x: float = 0.5
    aim_y: float = 0.5
    deadzone: float = 0.06
    kp_deg: float = 20.0
    smoothing: float = 0.5
    max_step_deg: float = 2.0
    pan_sign: float = 1.0
    tilt_sign: float = 1.0

    @classmethod
    def from_config(cls, tracking: dict, arm: dict) -> "TrackParams":
        aim = arm.get("aim", [0.5, 0.5])
        return cls(
            aim_x=aim[0], aim_y=aim[1],
            deadzone=tracking["deadzone"], kp_deg=tracking["kp_deg"],
            smoothing=tracking["smoothing"], max_step_deg=tracking["max_step_deg"],
            pan_sign=arm.get("pan_sign", 1), tilt_sign=arm.get("tilt_sign", 1),
        )


@dataclass
class FilterState:
    ex: float = 0.0
    ey: float = 0.0
    has_value: bool = False

    def reset(self) -> None:
        self.ex = self.ey = 0.0
        self.has_value = False


def clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def _apply_deadzone(e: float, dz: float) -> float:
    if abs(e) <= dz:
        return 0.0
    return e - dz if e > 0 else e + dz


def compute_step(face: Face, state: FilterState, p: TrackParams) -> tuple[float, float]:
    """回傳 (底座要轉的角度, 手腕要轉的角度)，單位：度。會更新 state。"""
    ex = face.cx - p.aim_x
    ey = face.cy - p.aim_y
    if state.has_value:
        ex = p.smoothing * state.ex + (1 - p.smoothing) * ex
        ey = p.smoothing * state.ey + (1 - p.smoothing) * ey
    state.ex, state.ey, state.has_value = ex, ey, True

    d_pan = p.pan_sign * p.kp_deg * _apply_deadzone(ex, p.deadzone)
    d_tilt = p.tilt_sign * p.kp_deg * _apply_deadzone(ey, p.deadzone)
    m = p.max_step_deg
    return clamp(d_pan, -m, m), clamp(d_tilt, -m, m)
