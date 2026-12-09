import pytest

from core.config import load_config
from core.parser import CommandParser


@pytest.fixture
def parser():
    return CommandParser(load_config()["slots"])


@pytest.mark.parametrize("text, slot", [
    ("剪刀", 2),
    ("幫我拿一下剪刀", 2),
    ("幫 我 拿 剪刀", 2),          # Vosk 輸出常帶空格
    ("我要透明膠帶", 3),
    ("給我原子筆", 1),
    ("pen please", 1),
    ("便條紙", 4),
])
def test_fetch(parser, text, slot):
    intent = parser.parse(text)
    assert intent.kind == "fetch"
    assert intent.slot_id == slot


def test_two_items_takes_first(parser):
    intent = parser.parse("膠帶跟剪刀")
    assert intent.slot_id == 3
    assert intent.note


@pytest.mark.parametrize("text", ["停", "停止", "STOP", "快停下來剪刀"])
def test_stop_has_priority(parser, text):
    assert parser.parse(text).kind == "stop"


def test_home(parser):
    assert parser.parse("回家").kind == "home"


@pytest.mark.parametrize("text", ["", "   ", "今天天氣如何", "蘋果"])
def test_unknown(parser, text):
    assert parser.parse(text).kind == "unknown"
