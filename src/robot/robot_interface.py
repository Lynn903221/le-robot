"""真手臂與假手臂共用的介面。skills.py 只透過這個介面控制手臂。"""
from __future__ import annotations

from abc import ABC, abstractmethod

ARM_JOINTS = [
    "shoulder_pan.pos",
    "shoulder_lift.pos",
    "elbow_flex.pos",
    "wrist_flex.pos",
    "wrist_roll.pos",
]
GRIPPER = "gripper.pos"
ALL_JOINTS = ARM_JOINTS + [GRIPPER]


class RobotInterface(ABC):
    @abstractmethod
    def connect(self) -> None: ...

    @abstractmethod
    def disconnect(self) -> None: ...

    @abstractmethod
    def get_joints(self) -> dict[str, float]:
        """回傳目前 6 個關節的讀值，key 為 ALL_JOINTS。"""

    @abstractmethod
    def send_joints(self, targets: dict[str, float]) -> None:
        """送出目標位置；可以只給部分關節。"""
