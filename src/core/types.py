"""兩人之間約定的資料結構。改這裡之前先跟對方講。"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Command:
    """輸入端（語音或文字）送進佇列的一句話。"""
    text: str      # 例如「開始跟拍」
    source: str    # "voice" 或 "text"


@dataclass
class Intent:
    """parser 解析後的結果。"""
    kind: str                                    # "start" | "pause" | "home" | "unknown"
    arms: list[str] = field(default_factory=list)  # 要作用的手臂，例如 ["camera", "light"]
    note: str = ""


@dataclass
class Face:
    """人臉偵測結果（A 產出、B 使用的交界）。座標都以畫面寬高為 1。"""
    cx: float      # 臉中心 x，0 = 最左、1 = 最右
    cy: float      # 臉中心 y，0 = 最上、1 = 最下
    size: float    # 臉寬佔畫面寬的比例
