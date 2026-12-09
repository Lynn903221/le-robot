"""錄製 home 姿勢：關閉扭力 → 用手把手臂扳到想要的位置 → 按 Enter → 寫進 poses.yaml。

用法：
  python tools/record_pose.py --arm camera
  python tools/record_pose.py --arm light
home 是追蹤開始前的位置、臉不見太久時回去的位置，也是程式結束斷線前停的位置。
斷線後馬達會失去扭力，所以 home 要選一個手臂不會倒下的穩定姿勢，同時鏡頭大致對著使用者會坐的位置。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from core.config import load_config  # noqa: E402
from robot.real_robot import RealRobot  # noqa: E402
from robot.robot_interface import ARM_JOINTS  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", required=True, help="config.yaml 裡的手臂名稱，例如 camera、light")
    ap.add_argument("--pose", default="home", help="姿勢名稱（預設 home）")
    args = ap.parse_args()

    cfg = load_config()
    arm = cfg["arms"][args.arm]
    path = ROOT / cfg.get("poses_file", "poses.yaml")
    poses = (yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else None) or {}

    robot = RealRobot(arm["port"], arm["id"])
    robot.connect()
    robot.set_torque(False)
    print("扭力已關閉，可以用手扳動手臂。請一手扶著，避免它因重力掉下來。")
    try:
        input(f"把 {args.arm} 手臂扳到「{args.pose}」的位置後按 Enter……")
        joints = robot.get_joints()
        poses.setdefault(args.arm, {})[args.pose] = {j: round(joints[j], 1) for j in ARM_JOINTS}
        path.write_text(yaml.safe_dump(poses, allow_unicode=True, sort_keys=False), encoding="utf-8")
        print(f"已錄下 {args.arm}.{args.pose}：{poses[args.arm][args.pose]}")
    finally:
        robot.set_torque(True)
        input("扭力已恢復。扶好手臂後按 Enter 斷線（斷線後手臂會失去扭力）……")
        robot.disconnect()


if __name__ == "__main__":
    main()
