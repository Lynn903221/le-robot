import pytest

from core.parser import CommandParser


@pytest.fixture
def parser():
    return CommandParser(["camera", "light"])


@pytest.mark.parametrize("text, kind, arms", [
    ("開始跟拍", "start", ["camera", "light"]),
    ("開 始 跟拍", "start", ["camera", "light"]),     # Vosk 輸出常帶空格
    ("跟著我", "start", ["camera", "light"]),
    ("開始打光", "start", ["light"]),
    ("相機開始", "start", ["camera"]),
    ("暫停", "pause", ["camera", "light"]),
    ("燈光停", "pause", ["light"]),
    ("手機停止", "pause", ["camera"]),
    ("回家", "home", ["camera", "light"]),
    ("燈歸位", "home", ["light"]),
    ("STOP", "pause", ["camera", "light"]),
])
def test_parse(parser, text, kind, arms):
    intent = parser.parse(text)
    assert intent.kind == kind
    assert sorted(intent.arms) == sorted(arms)


def test_pause_has_priority(parser):
    assert parser.parse("開始然後停").kind == "pause"


@pytest.mark.parametrize("text", ["", "   ", "今天天氣如何"])
def test_unknown(parser, text):
    assert parser.parse(text).kind == "unknown"


def test_disabled_arm():
    p = CommandParser(["camera"])
    assert p.parse("燈光開始").kind == "unknown"
    assert p.parse("開始").arms == ["camera"]
