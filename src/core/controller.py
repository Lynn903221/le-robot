"""主控制器：從佇列取指令 → 解析 → 轉給對應手臂的 ArmTracker。"""
from __future__ import annotations

import queue
import threading
from typing import Callable

from core.parser import CommandParser
from core.types import Command

ACTION_WORDS = {"start": "開始跟拍", "pause": "暫停", "home": "回到原位"}
ARM_LABELS = {"camera": "相機手臂", "light": "燈光手臂"}


class Controller:
    def __init__(self, parser: CommandParser, trackers: dict, reply: Callable[[str], None] = print):
        self.parser = parser
        self.trackers = trackers          # {手臂名稱: ArmTracker}
        self.reply = reply
        self.queue: "queue.Queue[Command]" = queue.Queue()

    # 輸入端（語音、文字 listener）呼叫這個
    def submit(self, cmd: Command) -> None:
        self.queue.put(cmd)

    def run(self, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            try:
                cmd = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            self.handle(cmd)

    def handle(self, cmd: Command) -> None:
        intent = self.parser.parse(cmd.text)
        src = "🎤" if cmd.source == "voice" else "⌨️"
        print(f"{src} 收到：「{cmd.text}」→ {intent.kind} {intent.arms}")

        if intent.kind == "unknown":
            self.reply(intent.note or self.parser.help_text())
            return

        for arm in intent.arms:
            tracker = self.trackers[arm]
            {"start": tracker.start, "pause": tracker.pause, "home": tracker.go_home}[intent.kind]()
        names = "、".join(ARM_LABELS.get(a, a) for a in intent.arms)
        self.reply(f"{names}：{ACTION_WORDS[intent.kind]}。")
