"""兩人之間約定的資料結構。改這裡之前先跟對方講。"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Command:
    """輸入端（語音或文字）送進佇列的一句話。"""
    text: str      # 例如「幫我拿剪刀」
    source: str    # "voice" 或 "text"


@dataclass
class Intent:
    """parser 解析後的結果。"""
    kind: str                    # "fetch" | "stop" | "home" | "unknown"
    slot_id: int | None = None   # kind == "fetch" 時才有
    note: str = ""               # 給使用者的補充說明，例如「一次只能拿一樣」


@dataclass
class Result:
    """技能執行結果。"""
    ok: bool
    message: str
