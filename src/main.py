"""進入點。

用法：
  python src/main.py --mock --sim --no-voice   # 什麼硬體都不用：假手臂 + 虛擬的臉（印出追蹤過程）
  python src/main.py --mock --no-voice         # 假手臂 + 真的 webcam：看追蹤演算法對你的臉的反應
  python src/main.py --real                    # 兩支真手臂
  python src/main.py --real --only camera      # 只開相機手臂
指令（打字或說話）：開始跟拍、暫停、回家；加上「燈光」或「相機」只控制其中一支。輸入 q 離開。
"""
from __future__ import annotations

import argparse
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.config import enabled_arms, load_config, load_poses  # noqa: E402
from core.controller import Controller  # noqa: E402
from core.parser import CommandParser  # noqa: E402
from inputs.text_listener import TextListener  # noqa: E402
from inputs.voice_listener import VoiceListener  # noqa: E402
from tracking.arm_tracker import ArmTracker  # noqa: E402
from tracking.controller_math import TrackParams  # noqa: E402


def build_robot(arm_cfg: dict):
    if arm_cfg["use_real"]:
        from robot.real_robot import RealRobot  # 只有真手臂模式才 import lerobot
        return RealRobot(arm_cfg["port"], arm_cfg["id"])
    from robot.mock_robot import MockRobot
    return MockRobot()


def build_vision(arm_cfg: dict, cfg: dict, robot, sim: bool):
    """回傳 (camera, detector)。sim 模式下兩者都是虛擬場景。"""
    if sim:
        from vision.sim import SimFaceScene
        scene = SimFaceScene(robot, cfg["tracking"]["pan_joint"], cfg["tracking"]["tilt_joint"])
        return scene, scene
    from vision.camera import Camera
    from vision.face_detector import FaceDetector
    cam = Camera(arm_cfg["camera_index"], cfg["camera"]["width"], cfg["camera"]["height"])
    return cam, FaceDetector()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--real", action="store_true", help="所有手臂都用真手臂")
    mode.add_argument("--mock", action="store_true", help="所有手臂都用假手臂")
    ap.add_argument("--sim", action="store_true", help="用虛擬的臉取代 webcam（只能搭配 --mock）")
    ap.add_argument("--only", choices=["camera", "light"], help="只啟用其中一支手臂")
    ap.add_argument("--no-voice", action="store_true", help="關閉語音輸入")
    ap.add_argument("--verbose", action="store_true", help="每秒印出追蹤狀態")
    args = ap.parse_args()

    cfg = load_config(args.config) if args.config else load_config()
    for name, a in cfg["arms"].items():
        if args.real:
            a["use_real"] = True
        if args.mock:
            a["use_real"] = False
        if args.only:
            a["enabled"] = name == args.only
    arms = enabled_arms(cfg)
    if args.sim and any(a["use_real"] for a in arms.values()):
        sys.exit("--sim 只能搭配假手臂使用（加上 --mock）。")

    poses = load_poses(cfg)
    trackers: dict[str, ArmTracker] = {}
    for name, a in arms.items():
        robot = build_robot(a)
        camera, detector = build_vision(a, cfg, robot, args.sim)
        trackers[name] = ArmTracker(
            name, robot, camera, detector,
            TrackParams.from_config(cfg["tracking"], a), cfg["tracking"], poses[name]["home"],
            verbose=args.verbose or args.sim,
        )

    parser = CommandParser(list(trackers))
    controller = Controller(parser, trackers, reply=lambda msg: print(f"[助手] {msg}"))
    quit_event = threading.Event()
    loop_stop = threading.Event()
    threads = []

    for t in trackers.values():
        t.robot.connect()
        t.camera.open()
    try:
        for t in trackers.values():
            t.go_home()   # 開機先回到 home，到了之後暫停，等「開始」指令
            th = threading.Thread(target=t.run, args=(loop_stop,), daemon=True)
            th.start()
            threads.append(th)

        TextListener(controller.submit, on_quit=quit_event.set).start()
        if cfg["voice"]["enabled"] and not args.no_voice:
            VoiceListener(controller.submit, cfg["_root"] / cfg["voice"]["model_path"],
                          cfg["voice"]["sample_rate"], parser.voice_vocabulary()).start()

        print(f"已啟用：{'、'.join(trackers)}。{parser.help_text()} 輸入 q 離開。")
        controller.run(quit_event)
    except KeyboardInterrupt:
        pass
    finally:
        loop_stop.set()
        for th in threads:
            th.join(timeout=2)
        print("歸位後斷線……")
        for t in trackers.values():
            t.home_blocking()
            t.camera.close()
            t.robot.disconnect()


if __name__ == "__main__":
    main()
