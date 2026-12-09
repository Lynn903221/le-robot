"""技能層：把基本動作組合成完整任務。A、B 兩人的交界就是這裡的 fetch()。

取物狀態機：
  待機 → 到格子上方 → 下降並夾緊 → 夾到東西？
      是 → 抬起 → 送到遞交點 → 等待被拿走 → 張開夾爪並歸位 → 待機
      否 → 張開、抬起、歸位，回報夾取失敗
任何時候呼叫 stop()，動作會停在當下姿勢。
"""
from __future__ import annotations

import threading
import time

from core.types import Result
from robot.robot_interface import ARM_JOINTS, GRIPPER, RobotInterface


class StopRequested(Exception):
    pass


class Skills:
    def __init__(self, robot: RobotInterface, cfg: dict, poses: dict):
        self.robot = robot
        self.slots = cfg["slots"]
        self.motion = cfg["motion"]
        self.grip = cfg["gripper"]
        self.handover = cfg["handover"]
        self.poses = poses
        self._stop = threading.Event()
        self._cmd: dict[str, float] | None = None  # 最後送出的目標位置

    # ---------- 對外技能 ----------
    def fetch(self, slot_id: int) -> Result:
        name = self.slots[slot_id]["name"]
        above, grab = f"slot_{slot_id}_above", f"slot_{slot_id}_grab"
        self._stop.clear()
        try:
            self._check_poses("home", "handover", above, grab)
            self._gripper(self.grip["open"])
            self._move(above)
            self._move(grab)
            self._gripper(self.grip["closed"])

            if self._gripper_empty():
                self._gripper(self.grip["open"])
                self._move(above)
                self._move("home")
                return Result(False, f"沒夾到東西，{name}可能不在第 {slot_id} 格。")

            self._move(above)
            self._move("handover")

            if not self._wait_taken():
                # pull 模式下沒人拿：放回原格
                self._move(above)
                self._move(grab)
                self._gripper(self.grip["open"])
                self._move(above)
                self._move("home")
                return Result(False, f"沒有人拿，{name}已放回原位。")

            self._gripper(self.grip["open"])
            self._move("home")
            return Result(True, f"{name}給你。")
        except StopRequested:
            return Result(False, "動作已中止。")
        except KeyError as e:
            return Result(False, str(e))

    def go_home(self) -> Result:
        self._stop.clear()
        try:
            self._check_poses("home")
            self._move("home")
            return Result(True, "已回到原位。")
        except StopRequested:
            return Result(False, "動作已中止。")
        except KeyError as e:
            return Result(False, str(e))

    def stop(self) -> None:
        self._stop.set()

    # ---------- 基本動作 ----------
    def _check_poses(self, *names: str) -> None:
        missing = [n for n in names if n not in self.poses]
        if missing:
            raise KeyError(f"姿勢 {', '.join(missing)} 尚未錄製，請執行 tools/record_pose.py。")

    def _current_cmd(self) -> dict[str, float]:
        if self._cmd is None:
            self._cmd = self.robot.get_joints()
        return self._cmd

    def _step_towards(self, target: dict[str, float]) -> None:
        """以 max_step_deg 為上限，一步一步把指令位置推向 target。"""
        cmd = dict(self._current_cmd())
        max_step = self.motion["max_step_deg"]
        period = self.motion["period_s"]
        while True:
            if self._stop.is_set():
                raise StopRequested
            done = True
            for k, goal in target.items():
                diff = goal - cmd[k]
                if abs(diff) > max_step:
                    cmd[k] += max_step if diff > 0 else -max_step
                    done = False
                else:
                    cmd[k] = goal
            self.robot.send_joints({k: cmd[k] for k in target})
            self._cmd = cmd
            if done:
                break
            if period:
                time.sleep(period)
        if self.motion["settle_s"]:
            time.sleep(self.motion["settle_s"])

    def _move(self, pose_name: str) -> None:
        print(f"  → {pose_name}")
        pose = self.poses[pose_name]
        self._step_towards({j: float(pose[j]) for j in ARM_JOINTS})

    def _gripper(self, value: float) -> None:
        self._step_towards({GRIPPER: float(value)})

    def _gripper_empty(self) -> bool:
        actual = self.robot.get_joints()[GRIPPER]
        return actual <= self.grip["closed"] + self.grip["empty_margin"]

    def _wait_taken(self) -> bool:
        """timeout 模式：等 wait_s 秒後視為已拿；pull 模式：偵測關節被拉動。"""
        h = self.handover
        if h["mode"] == "timeout":
            self._sleep(h["wait_s"])
            return True
        ref = self.robot.get_joints()
        deadline = time.time() + h["pull_timeout_s"]
        while time.time() < deadline:
            now = self.robot.get_joints()
            if any(abs(now[j] - ref[j]) > h["pull_threshold_deg"] for j in ARM_JOINTS + [GRIPPER]):
                return True
            self._sleep(0.05)
        return False

    def _sleep(self, seconds: float) -> None:
        end = time.time() + seconds
        while time.time() < end:
            if self._stop.is_set():
                raise StopRequested
            time.sleep(min(0.05, max(0.0, end - time.time())))
