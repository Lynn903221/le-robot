"""語音輸入：背景持續聽麥克風，用 Vosk 離線辨識中文，每句話變成一個 Command。

需要：
  pip install vosk sounddevice
  下載中文模型（例如 vosk-model-small-cn-0.22）解壓到 config 的 voice.model_path
"""
from __future__ import annotations

import json
import queue
import threading
from pathlib import Path
from typing import Callable

from core.types import Command


class VoiceListener:
    def __init__(self, submit: Callable[[Command], None], model_path: str | Path,
                 sample_rate: int = 16000, vocabulary: list[str] | None = None):
        self.submit = submit
        self.model_path = Path(model_path)
        self.sample_rate = sample_rate
        self.vocabulary = vocabulary
        self._audio: "queue.Queue[bytes]" = queue.Queue()

    def start(self) -> bool:
        """成功啟動回傳 True；缺套件或模型時印出原因並回傳 False（只剩文字輸入）。"""
        try:
            import sounddevice  # noqa: F401
            import vosk  # noqa: F401
        except ImportError:
            print("[語音] 未安裝 vosk / sounddevice，只啟用文字輸入。")
            return False
        if not self.model_path.exists():
            print(f"[語音] 找不到模型 {self.model_path}，只啟用文字輸入。")
            return False
        threading.Thread(target=self._loop, daemon=True).start()
        return True

    def _loop(self) -> None:
        import sounddevice as sd
        import vosk

        vosk.SetLogLevel(-1)
        model = vosk.Model(str(self.model_path))
        if self.vocabulary:
            # 限制辨識詞彙：只會輸出這些詞，準確率高很多（小模型才支援）
            grammar = json.dumps(self.vocabulary + ["[unk]"], ensure_ascii=False)
            rec = vosk.KaldiRecognizer(model, self.sample_rate, grammar)
        else:
            rec = vosk.KaldiRecognizer(model, self.sample_rate)

        def callback(indata, frames, time_info, status):
            self._audio.put(bytes(indata))

        with sd.RawInputStream(samplerate=self.sample_rate, blocksize=8000,
                               dtype="int16", channels=1, callback=callback):
            print("[語音] 開始聆聽，直接說出要的物品。")
            while True:
                data = self._audio.get()
                if rec.AcceptWaveform(data):
                    text = json.loads(rec.Result()).get("text", "")
                    text = text.replace("[unk]", "").strip()
                    if text:
                        self.submit(Command(text=text, source="voice"))
