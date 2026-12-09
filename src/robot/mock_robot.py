"""假手臂：不接硬體，記住目前位置並模擬夾爪夾到東西。"""
from __future__ import annotations

from robot.robot_interface import ALL_JOINTS, GRIPPER, RobotInterface


class MockRobot(RobotInterface):
    def __init__(self, object_present: bool = True, object_width: float = 20.0):
        # object_present=False 可用來模擬「格子裡沒東西 → 夾空」
        self.object_present = object_present
        self.object_width = object_width
        self.state = {j: 0.0 for j in ALL_JOINTS}
        self.state[GRIPPER] = 30.0
        self.connected = False

    def connect(self) -> None:
        self.connected = True
        print("[mock] 假手臂已連線")

    def disconnect(self) -> None:
        self.connected = False
        print("[mock] 假手臂已斷線")

    def get_joints(self) -> dict[str, float]:
        return dict(self.state)

    def send_joints(self, targets: dict[str, float]) -> None:
        for k, v in targets.items():
            if k == GRIPPER and self.object_present and v < self.object_width:
                v = self.object_width  # 夾到東西，夾爪停在物體寬度
            self.state[k] = v
