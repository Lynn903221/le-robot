"""文字輸入：背景執行緒讀取鍵盤，每一行變成一個 Command。"""
from __future__ import annotations

import threading
from typing import Callable

from core.types import Command

QUIT_WORDS = {"q", "quit", "exit", "離開", "結束"}


class TextListener:
    def __init__(self, submit: Callable[[Command], None], on_quit: Callable[[], None]):
        self.submit = submit
        self.on_quit = on_quit

    def start(self) -> None:
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        while True:
            try:
                line = input().strip()
            except EOFError:
                self.on_quit()
                return
            if not line:
                continue
            if line.lower() in QUIT_WORDS:
                self.on_quit()
                return
            self.submit(Command(text=line, source="text"))
