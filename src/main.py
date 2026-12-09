"""進入點。

用法：
  python src/main.py              # 依 config.yaml（預設為 mock）
  python src/main.py --real       # 強制使用真手臂
  python src/main.py --no-voice   # 只用文字輸入
"""
from __future__ import annotations

import argparse
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.config import load_config, load_poses  # noqa: E402
from core.controller import Controller  # noqa: E402
from core.parser import CommandParser  # noqa: E402
from inputs.text_listener import TextListener  # noqa: E402
from inputs.voice_listener import VoiceListener  # noqa: E402
from robot.skills import Skills  # noqa: E402


def build_robot(cfg: dict):
    if cfg["robot"]["use_real"]:
        from robot.real_robot import RealRobot  # 只有真手臂模式才 import lerobot
        return RealRobot(cfg["robot"]["port"], cfg["robot"]["id"])
    from robot.mock_robot import MockRobot
    return MockRobot()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--real", action="store_true", help="使用真手臂")
    mode.add_argument("--mock", action="store_true", help="使用假手臂")
    ap.add_argument("--no-voice", action="store_true", help="關閉語音輸入")
    args = ap.parse_args()

    cfg = load_config(args.config) if args.config else load_config()
    if args.real:
        cfg["robot"]["use_real"] = True
    if args.mock:
        cfg["robot"]["use_real"] = False

    robot = build_robot(cfg)
    skills = Skills(robot, cfg, load_poses(cfg))
    parser = CommandParser(cfg["slots"])
    controller = Controller(parser, skills, reply=lambda msg: print(f"[助手] {msg}"))
    quit_event = threading.Event()

    robot.connect()
    try:
        TextListener(controller.submit, on_quit=quit_event.set).start()
        if cfg["voice"]["enabled"] and not args.no_voice:
            VoiceListener(controller.submit, cfg["_root"] / cfg["voice"]["model_path"],
                          cfg["voice"]["sample_rate"], parser.voice_vocabulary()).start()

        print(f"可以拿：{'、'.join(parser.item_names())}。輸入 q 離開，輸入「停」可隨時中止。")
        controller.run(quit_event)
    except KeyboardInterrupt:
        skills.stop()
        controller.wait_idle()
    finally:
        print("歸位後斷線……")
        skills.go_home()
        robot.disconnect()


if __name__ == "__main__":
    main()
