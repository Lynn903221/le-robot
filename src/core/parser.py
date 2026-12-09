"""把一句話解析成 Intent。

規則（照架構文件）：
1. 含有停止詞 → stop，優先於一切
2. 含有歸位詞 → home
3. 含有某一格的任一同義詞 → fetch（出現多樣時只拿最先提到的那一樣）
4. 都沒有 → unknown
"""
from __future__ import annotations

import re

from core.types import Intent

STOP_WORDS = ["停止", "停下", "停", "stop"]
HOME_WORDS = ["回家", "歸位", "回原位", "home"]


def _normalize(text: str) -> str:
    # Vosk 中文輸出常在字之間加空格（「幫 我 拿 剪刀」），先全部移除再比對
    return re.sub(r"\s+", "", text).lower()


class CommandParser:
    def __init__(self, slots: dict[int, dict]):
        self.slots = slots
        # (同義詞, slot_id)，長的詞先比對，避免「透明膠帶」被「膠帶」搶先
        self._aliases = sorted(
            ((a.lower(), sid) for sid, s in slots.items() for a in s["aliases"]),
            key=lambda x: -len(x[0]),
        )

    def parse(self, text: str) -> Intent:
        t = _normalize(text)
        if not t:
            return Intent("unknown")
        if any(w in t for w in STOP_WORDS):
            return Intent("stop")
        if any(w in t for w in HOME_WORDS):
            return Intent("home")

        # 找出每一格在句子中最早出現的位置
        first_pos: dict[int, int] = {}
        for alias, sid in self._aliases:
            pos = t.find(alias)
            if pos >= 0 and (sid not in first_pos or pos < first_pos[sid]):
                first_pos[sid] = pos
        if not first_pos:
            return Intent("unknown")

        ordered = sorted(first_pos, key=first_pos.get)
        note = "一次只能拿一樣，先拿第一個。" if len(ordered) > 1 else ""
        return Intent("fetch", slot_id=ordered[0], note=note)

    def item_names(self) -> list[str]:
        return [s["name"] for s in self.slots.values()]

    def voice_vocabulary(self) -> list[str]:
        """給語音辨識限制詞彙用，可以大幅提高準確率。"""
        words = {a for _, s in self.slots.items() for a in s["aliases"]}
        words.update(STOP_WORDS + HOME_WORDS + ["幫我拿", "拿", "給我", "我要"])
        return sorted(w for w in words if not w.isascii())
