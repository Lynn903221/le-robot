"""真手臂：包裝 LeRobot 的 SO101Follower。整個專案只有這裡會 import lerobot。

LeRobot 改版很快，import 路徑或類別名稱若有變動，只需要改這個檔案。
找不到時，到 lerobot 原始碼的 src/lerobot/robots/ 底下確認實際名稱。
"""
from __future__ import annotations

from robot.robot_interface import ALL_JOINTS, RobotInterface


def _import_so101():
    try:
        from lerobot.robots.so101_follower import SO101Follower, SO101FollowerConfig
        return SO101Follower, SO101FollowerConfig
    except ImportError as e:
        raise ImportError(
            "無法 import LeRobot 的 SO101Follower。請確認已安裝 `pip install -e \".[feetech]\"`，"
            "並到 lerobot/src/lerobot/robots/ 確認類別名稱後修改 src/robot/real_robot.py。"
        ) from e


class RealRobot(RobotInterface):
    def __init__(self, port: str, robot_id: str):
        SO101Follower, SO101FollowerConfig = _import_so101()
        self._robot = SO101Follower(SO101FollowerConfig(port=port, id=robot_id))

    def connect(self) -> None:
        # 若找不到校正檔，LeRobot 會在這裡引導校正
        self._robot.connect()

    def disconnect(self) -> None:
        self._robot.disconnect()

    def get_joints(self) -> dict[str, float]:
        obs = self._robot.get_observation()
        return {k: float(obs[k]) for k in ALL_JOINTS}

    def send_joints(self, targets: dict[str, float]) -> None:
        self._robot.send_action(dict(targets))

    def set_torque(self, enabled: bool) -> None:
        """關掉扭力後可以用手扳動手臂（錄姿勢用）。"""
        bus = self._robot.bus
        bus.enable_torque() if enabled else bus.disable_torque()
