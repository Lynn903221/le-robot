"""每支手臂一個 ArmTracker：追蹤迴圈與狀態機。

狀態：
  PAUSED     暫停：停在當下位置不動
  TRACKING   追蹤中：每幀把臉拉回 aim 位置
  LOST       臉不見：原地等 lost_hold_s 秒，臉回來就繼續追
  RETURNING  等太久：慢慢回到 home，途中看到臉就繼續追
另外「回家」指令會先回 home，到了之後變成 PAUSED。
"""
from __future__ import annotations

import threading
import time
from typing import Callable

from robot.robot_interface import ARM_JOINTS, RobotInterface
from tracking.controller_math import FilterState, TrackParams, clamp, compute_step

PAUSED, TRACKING, LOST, RETURNING = "PAUSED", "TRACKING", "LOST", "RETURNING"
STATE_LABELS = {PAUSED: "暫停", TRACKING: "追蹤中", LOST: "臉不見，原地等", RETURNING: "慢慢歸位"}


class ArmTracker:
    def __init__(self, name: str, robot: RobotInterface, camera, detector,
                 params: TrackParams, tracking_cfg: dict, home_pose: dict,
                 clock: Callable[[], float] = time.monotonic, log: Callable[[str], None] = print,
                 verbose: bool = False):
        self.name = name
        self.robot = robot
        self.camera = camera
        self.detector = detector
        self.params = params
        self.pan_joint = tracking_cfg["pan_joint"]
        self.tilt_joint = tracking_cfg["tilt_joint"]
        self.pan_limits = tracking_cfg["pan_limits"]
        self.tilt_limits = tracking_cfg["tilt_limits"]
        self.lost_hold_s = tracking_cfg["lost_hold_s"]
        self.return_step = tracking_cfg["return_step_deg"]
        self.period = 1.0 / tracking_cfg["rate_hz"]
        self.home = {j: float(home_pose[j]) for j in ARM_JOINTS}
        self.clock = clock
        self.log = log
        self.verbose = verbose

        self.state = PAUSED
        self._homing = False          # 「回家」指令：到 home 後轉成 PAUSED
        self._lost_since = 0.0
        self._filter = FilterState()
        self._cmd: dict[str, float] | None = None
        self._lock = threading.Lock()
        self._ticks = 0
        self.last_face = None

    # ---------- 指令（由 Controller 呼叫，可能來自別的執行緒） ----------
    def start(self) -> None:
        with self._lock:
            self._homing = False
            self._set_state(TRACKING)

    def pause(self) -> None:
        with self._lock:
            self._homing = False
            self._set_state(PAUSED)

    def go_home(self) -> None:
        with self._lock:
            self._homing = True

    def home_blocking(self, timeout_s: float = 20.0) -> None:
        """結束程式前呼叫：同步地慢慢回到 home（迴圈執行緒必須已停止）。"""
        self.go_home()
        end = self.clock() + timeout_s
        while self._homing and self.clock() < end:
            self.tick()
            time.sleep(self.period)

    # ---------- 迴圈 ----------
    def run(self, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            t0 = self.clock()
            self.tick()
            time.sleep(max(0.0, self.period - (self.clock() - t0)))

    def tick(self) -> None:
        """執行一幀。測試時可以直接呼叫。"""
        with self._lock:
            self._ticks += 1
            if self._cmd is None:
                self._cmd = self.robot.get_joints()

            if self._homing:
                if self._step_to_home():
                    self._homing = False
                    self._set_state(PAUSED)
                return
            if self.state == PAUSED:
                return

            face = self.detector.detect(self.camera.read())
            self.last_face = face
            now = self.clock()

            if face is not None:
                if self.state != TRACKING:
                    self._filter.reset()
                    self._set_state(TRACKING)
                self._track(face)
            elif self.state == TRACKING:
                self._lost_since = now
                self._set_state(LOST)
            elif self.state == LOST and now - self._lost_since >= self.lost_hold_s:
                self._set_state(RETURNING)
            elif self.state == RETURNING:
                self._step_to_home()

            if self.verbose and self._ticks % 15 == 0:
                f = f"臉({face.cx:.2f},{face.cy:.2f})" if face else "沒有臉"
                self.log(f"[{self.name}] {STATE_LABELS[self.state]} {f} "
                         f"pan={self._cmd[self.pan_joint]:.1f} tilt={self._cmd[self.tilt_joint]:.1f}")

    # ---------- 內部 ----------
    def _set_state(self, new: str) -> None:
        if new != self.state:
            self.log(f"[{self.name}] {STATE_LABELS[self.state]} → {STATE_LABELS[new]}")
            self.state = new

    def _track(self, face) -> None:
        d_pan, d_tilt = compute_step(face, self._filter, self.params)
        if d_pan == 0 and d_tilt == 0:
            return
        pan = clamp(self._cmd[self.pan_joint] + d_pan, *self.pan_limits)
        tilt = clamp(self._cmd[self.tilt_joint] + d_tilt, *self.tilt_limits)
        self._cmd[self.pan_joint], self._cmd[self.tilt_joint] = pan, tilt
        self.robot.send_joints({self.pan_joint: pan, self.tilt_joint: tilt})

    def _step_to_home(self) -> bool:
        """所有手臂關節往 home 移動一步，到達回傳 True。"""
        done = True
        for j, goal in self.home.items():
            diff = goal - self._cmd[j]
            if abs(diff) > self.return_step:
                self._cmd[j] += self.return_step if diff > 0 else -self.return_step
                done = False
            else:
                self._cmd[j] = goal
        self.robot.send_joints({j: self._cmd[j] for j in self.home})
        return done
