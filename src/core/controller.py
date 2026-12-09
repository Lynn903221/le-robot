"""主控制器：從佇列取指令 → 解析 → 派給技能 → 回報結果。

- 一次只執行一個任務；手臂忙碌時新的取物指令回覆「忙碌中」，不排隊
- 「停」任何時候都會立刻處理
- 任務在背景執行緒跑，所以主迴圈隨時能收到「停」
"""
from __future__ import annotations

import queue
import threading
from typing import Callable

from core.parser import CommandParser
from core.types import Command, Intent, Result


class Controller:
    def __init__(self, parser: CommandParser, skills, reply: Callable[[str], None] = print):
        self.parser = parser
        self.skills = skills
        self.reply = reply
        self.queue: "queue.Queue[Command]" = queue.Queue()
        self._worker: threading.Thread | None = None

    # 輸入端（語音、文字 listener）呼叫這個
    def submit(self, cmd: Command) -> None:
        self.queue.put(cmd)

    @property
    def busy(self) -> bool:
        return self._worker is not None and self._worker.is_alive()

    def run(self, stop_event: threading.Event) -> None:
        while not stop_event.is_set():
            try:
                cmd = self.queue.get(timeout=0.1)
            except queue.Empty:
                continue
            self.handle(cmd)
        self.wait_idle()

    def handle(self, cmd: Command) -> None:
        intent = self.parser.parse(cmd.text)
        src = "🎤" if cmd.source == "voice" else "⌨️"
        print(f"{src} 收到：「{cmd.text}」→ {intent.kind}"
              + (f"（第 {intent.slot_id} 格）" if intent.slot_id else ""))

        if intent.kind == "stop":
            if self.busy:
                self.skills.stop()
                self.reply("已停止。說「回家」讓我歸位。")
            else:
                self.reply("目前沒有在動作。")
            return

        if intent.kind == "unknown":
            self.reply(f"我不知道你要什麼。我可以拿：{'、'.join(self.parser.item_names())}")
            return

        if self.busy:
            self.reply("我正在忙，等我做完再說一次喔。")
            return

        if intent.note:
            self.reply(intent.note)
        self._start(intent)

    def _start(self, intent: Intent) -> None:
        def job():
            if intent.kind == "fetch":
                name = self.parser.slots[intent.slot_id]["name"]
                self.reply(f"好的，去拿{name}。")
                result: Result = self.skills.fetch(intent.slot_id)
            else:  # home
                result = self.skills.go_home()
            self.reply(result.message)

        self._worker = threading.Thread(target=job, daemon=True)
        self._worker.start()

    def wait_idle(self, timeout: float | None = None) -> None:
        if self._worker is not None:
            self._worker.join(timeout)
