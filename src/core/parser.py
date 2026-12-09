"""把一句話解析成 Intent。

規則：
1. 含有暫停詞 → pause（優先於一切，安全第一）
2. 含有歸位詞 → home
3. 含有開始詞 → start
4. 都沒有 → unknown
手臂：句子提到「燈」只作用於燈光手臂，提到「相機、手機、鏡頭」只作用於相機手臂，都沒提到就是全部。
"""
from __future__ import annotations

import re

from core.types import Intent

PAUSE_WORDS = ["暫停", "停止", "停下", "停", "stop", "pause"]
HOME_WORDS = ["回家", "歸位", "回原位", "home"]
START_WORDS = ["開始", "跟拍", "追蹤", "跟著", "跟我", "打光", "start", "go"]

ARM_WORDS = {
    "light": ["燈光", "燈", "打光", "light"],
    "camera": ["相機", "手機", "鏡頭", "攝影", "camera"],
}


def _normalize(text: str) -> str:
    # Vosk 中文輸出常在字之間加空格（「開 始 跟拍」），先全部移除再比對
    return re.sub(r"\s+", "", text).lower()


class CommandParser:
    def __init__(self, arm_names: list[str]):
        self.arm_names = list(arm_names)

    def parse(self, text: str) -> Intent:
        t = _normalize(text)
        if not t:
            return Intent("unknown")

        if any(w in t for w in PAUSE_WORDS):
            kind = "pause"
        elif any(w in t for w in HOME_WORDS):
            kind = "home"
        elif any(w in t for w in START_WORDS):
            kind = "start"
        else:
            return Intent("unknown")

        mentioned = [a for a, words in ARM_WORDS.items() if any(w in t for w in words)]
        # 「打光」同時是開始詞和燈光詞：「開始打光」只作用於燈；單說「打光」也只作用於燈
        arms = [a for a in mentioned if a in self.arm_names]
        if mentioned and not arms:
            return Intent("unknown", note="那支手臂目前沒有啟用。")
        return Intent(kind, arms=arms or list(self.arm_names))

    def help_text(self) -> str:
        return "可以說：開始跟拍、暫停、回家；加上「燈光」或「相機」只控制其中一支。"

    def voice_vocabulary(self) -> list[str]:
        """給語音辨識限制詞彙用，可以大幅提高準確率。"""
        words = set(PAUSE_WORDS + HOME_WORDS + START_WORDS)
        for ws in ARM_WORDS.values():
            words.update(ws)
        return sorted(w for w in words if not w.isascii())
