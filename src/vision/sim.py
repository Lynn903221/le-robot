"""模擬場景：不需要鏡頭也不需要手臂，就能測試整個追蹤迴圈。

一張「虛擬的臉」在手臂前方移動，它在畫面中的位置由「臉的方向」減去「手臂目前朝向」決定。
手臂轉向臉，臉在畫面中就會回到中央，跟真實情況一樣。
同時扮演 Camera（read）與 FaceDetector（detect）。
"""
from __future__ import annotations

import math
import time
from typing import Callable

from core.types import Face


class SimFaceScene:
    def __init__(self, robot, pan_joint: str, tilt_joint: str, fov_deg: float = 60.0,
                 path: Callable[[float], tuple[float, float] | None] | None = None,
                 clock: Callable[[], float] = time.monotonic):
        self.robot = robot
        self.pan_joint = pan_joint
        self.tilt_joint = tilt_joint
        self.fov = fov_deg
        self.clock = clock
        self._t0 = clock()
        self.path = path or self.default_path

    @staticmethod
    def default_path(t: float):
        """預設：臉左右慢慢擺動，每 20 秒消失 3 秒（測試「臉不見」）。"""
        if 14 <= t % 20 < 17:
            return None
        yaw = 30 * math.sin(2 * math.pi * t / 10)
        pitch = 10 * math.sin(2 * math.pi * t / 7)
        return yaw, pitch

    # Camera 介面
    def open(self) -> None: ...
    def close(self) -> None: ...

    def read(self):
        return "sim-frame"

    # FaceDetector 介面
    def detect(self, frame) -> Face | None:
        target = self.path(self.clock() - self._t0)
        if target is None:
            return None
        yaw, pitch = target
        j = self.robot.get_joints()
        cx = 0.5 + (yaw - j[self.pan_joint]) / self.fov
        cy = 0.5 + (pitch - j[self.tilt_joint]) / self.fov
        if not (0 <= cx <= 1 and 0 <= cy <= 1):
            return None          # 臉跑出畫面
        return Face(cx=cx, cy=cy, size=0.2)
