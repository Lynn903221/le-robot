"""閉迴路模擬：假手臂 + 虛擬的臉，確認追蹤真的會收斂、狀態切換正確。"""
from core.config import load_config
from robot.mock_robot import MockRobot
from tracking.arm_tracker import LOST, PAUSED, RETURNING, TRACKING, ArmTracker
from tracking.controller_math import TrackParams
from vision.sim import SimFaceScene

HOME = {"shoulder_pan.pos": 0.0, "shoulder_lift.pos": -60.0, "elbow_flex.pos": 60.0,
        "wrist_flex.pos": 0.0, "wrist_roll.pos": 0.0}


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def make(target):
    cfg = load_config()
    tr = cfg["tracking"]
    clock = FakeClock()
    robot = MockRobot()
    state = {"target": target}
    scene = SimFaceScene(robot, tr["pan_joint"], tr["tilt_joint"],
                         path=lambda t: state["target"], clock=clock)
    params = TrackParams.from_config(tr, {"aim": [0.5, 0.5]})
    tracker = ArmTracker("test", robot, scene, scene, params, tr, HOME, clock=clock, log=lambda m: None)
    return tracker, robot, clock, state


def run(tracker, clock, n, dt=1 / 15):
    for _ in range(n):
        clock.t += dt
        tracker.tick()


def test_starts_paused_and_does_not_move():
    tracker, robot, clock, _ = make((20.0, 10.0))
    run(tracker, clock, 30)
    assert tracker.state == PAUSED
    assert robot.state["shoulder_pan.pos"] == 0.0


def test_converges_to_face():
    tracker, robot, clock, _ = make((20.0, -10.0))
    tracker.start()
    run(tracker, clock, 150)
    assert tracker.state == TRACKING
    # 收斂到死區內：剩餘誤差 < deadzone × 視角(60°)
    assert abs(robot.state["shoulder_pan.pos"] - 20.0) < 0.06 * 60
    assert abs(robot.state["wrist_flex.pos"] - (-10.0)) < 0.06 * 60


def test_lost_then_return_home_then_reacquire():
    tracker, robot, clock, state = make((20.0, 0.0))
    tracker.start()
    run(tracker, clock, 150)
    state["target"] = None                 # 臉消失
    run(tracker, clock, 2)
    assert tracker.state == LOST
    pan_when_lost = robot.state["shoulder_pan.pos"]
    run(tracker, clock, 15)                # 1 秒：還在原地等
    assert tracker.state == LOST
    assert robot.state["shoulder_pan.pos"] == pan_when_lost
    run(tracker, clock, 60)                # 超過 lost_hold_s
    assert tracker.state == RETURNING
    run(tracker, clock, 200)
    assert robot.state["shoulder_pan.pos"] == 0.0     # 回到 home
    state["target"] = (-15.0, 0.0)         # 臉在另一邊出現
    run(tracker, clock, 2)
    assert tracker.state == TRACKING


def test_pause_freezes_and_home_command_returns_then_pauses():
    tracker, robot, clock, _ = make((25.0, 0.0))
    tracker.start()
    run(tracker, clock, 30)
    tracker.pause()
    frozen = robot.state["shoulder_pan.pos"]
    run(tracker, clock, 30)
    assert robot.state["shoulder_pan.pos"] == frozen
    tracker.go_home()
    run(tracker, clock, 200)
    assert tracker.state == PAUSED
    assert robot.state["shoulder_pan.pos"] == 0.0


def test_never_exceeds_limits_or_step():
    tracker, robot, clock, _ = make((80.0, 0.0))
    tracker.start()
    prev = robot.get_joints()
    for _ in range(300):
        run(tracker, clock, 1)
        now = robot.get_joints()
        assert abs(now["shoulder_pan.pos"] - prev["shoulder_pan.pos"]) <= 2.0 + 1e-9
        prev = now
    assert robot.state["shoulder_pan.pos"] <= 90
