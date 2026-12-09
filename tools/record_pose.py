"""錄製姿勢：關閉扭力 → 用手把手臂扳到想要的位置 → 輸入姿勢名稱 → 寫進 poses.yaml。

用法：python tools/record_pose.py
需要錄的姿勢：home、handover，以及每一格的 slot_N_above、slot_N_grab。
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from core.config import load_config  # noqa: E402
from robot.real_robot import RealRobot  # noqa: E402
from robot.robot_interface import ARM_JOINTS  # noqa: E402


def required_poses(cfg: dict) -> list[str]:
    names = ["home", "handover"]
    for sid in cfg["slots"]:
        names += [f"slot_{sid}_above", f"slot_{sid}_grab"]
    return names


def main() -> None:
    cfg = load_config()
    path = ROOT / cfg.get("poses_file", "poses.yaml")
    poses = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    poses = poses or {}

    robot = RealRobot(cfg["robot"]["port"], cfg["robot"]["id"])
    robot.connect()
    robot.set_torque(False)
    print("扭力已關閉，可以用手扳動手臂。請一手扶著手臂，避免它因重力掉下來。")
    try:
        while True:
            todo = [n for n in required_poses(cfg) if n not in poses]
            print(f"\n尚未錄製：{', '.join(todo) if todo else '（全部完成）'}")
            name = input("把手臂扳到定位後，輸入姿勢名稱（Enter 錄下一個未錄的，q 離開）：").strip()
            if name.lower() == "q":
                break
            if not name:
                if not todo:
                    continue
                name = todo[0]
            joints = robot.get_joints()
            poses[name] = {j: round(joints[j], 1) for j in ARM_JOINTS}
            path.write_text(yaml.safe_dump(poses, allow_unicode=True, sort_keys=False), encoding="utf-8")
            print(f"已錄下 {name}：{poses[name]}")
    finally:
        robot.set_torque(True)
        robot.disconnect()
        print(f"已存到 {path.name}")


if __name__ == "__main__":
    main()
