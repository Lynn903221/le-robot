import threading
import time

import pytest

from core.config import load_config
from core.controller import Controller
from core.parser import CommandParser
from core.types import Command
from robot.mock_robot import MockRobot
from robot.robot_interface import GRIPPER
from robot.skills import Skills

POSES = {
    "home": dict.fromkeys(["shoulder_pan.pos", "shoulder_lift.pos", "elbow_flex.pos",
                           "wrist_flex.pos", "wrist_roll.pos"], 0.0),
}
POSES["handover"] = {**POSES["home"], "shoulder_pan.pos": 45.0}
for i in range(1, 5):
    POSES[f"slot_{i}_above"] = {**POSES["home"], "shoulder_pan.pos": -10.0 * i}
    POSES[f"slot_{i}_grab"] = {**POSES["home"], "shoulder_pan.pos": -10.0 * i, "shoulder_lift.pos": 20.0}


def fast_cfg(**motion):
    cfg = load_config()
    cfg["motion"] = {"max_step_deg": 3.0, "period_s": 0.0, "settle_s": 0.0, **motion}
    cfg["handover"] = {**cfg["handover"], "mode": "timeout", "wait_s": 0.0}
    return cfg


def test_fetch_success_returns_home():
    robot = MockRobot()
    skills = Skills(robot, fast_cfg(), POSES)
    r = skills.fetch(2)
    assert r.ok, r.message
    assert robot.state["shoulder_pan.pos"] == 0.0          # 回到 home
    assert robot.state[GRIPPER] == load_config()["gripper"]["open"]


def test_empty_slot_reports_failure():
    robot = MockRobot(object_present=False)
    r = Skills(robot, fast_cfg(), POSES).fetch(1)
    assert not r.ok
    assert "沒夾到" in r.message
    assert robot.state["shoulder_pan.pos"] == 0.0


def test_missing_pose_is_reported():
    poses = {k: v for k, v in POSES.items() if k != "slot_3_grab"}
    r = Skills(MockRobot(), fast_cfg(), poses).fetch(3)
    assert not r.ok
    assert "slot_3_grab" in r.message


def test_never_moves_faster_than_limit():
    robot = MockRobot()
    sent = []
    orig = robot.send_joints
    robot.send_joints = lambda t: (sent.append(dict(robot.state)), orig(t))
    Skills(robot, fast_cfg(), POSES).fetch(4)
    for before, after in zip(sent, sent[1:]):
        for k in before:
            if k != GRIPPER:
                assert abs(after[k] - before[k]) <= 3.0 + 1e-9


def test_controller_stop_interrupts_and_rejects_while_busy():
    replies = []
    skills = Skills(MockRobot(), fast_cfg(period_s=0.01), POSES)
    ctl = Controller(CommandParser(load_config()["slots"]), skills, reply=replies.append)
    ctl.handle(Command("剪刀", "text"))
    time.sleep(0.05)
    assert ctl.busy
    ctl.handle(Command("膠帶", "text"))
    assert any("忙" in m for m in replies)
    ctl.handle(Command("停", "text"))
    ctl.wait_idle(timeout=2)
    assert not ctl.busy
    assert any("中止" in m for m in replies)


def test_controller_unknown_lists_items():
    replies = []
    ctl = Controller(CommandParser(load_config()["slots"]), None, reply=replies.append)
    ctl.handle(Command("幫我拿手機", "voice"))
    assert "剪刀" in replies[-1]
