"""USB webcam 包裝。"""
from __future__ import annotations

import cv2


class Camera:
    def __init__(self, index: int, width: int = 640, height: int = 480):
        self.index = index
        self.width = width
        self.height = height
        self._cap: cv2.VideoCapture | None = None

    def open(self) -> None:
        self._cap = cv2.VideoCapture(self.index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        if not self._cap.isOpened():
            raise RuntimeError(f"打不開鏡頭 {self.index}，請用 tools/camera_check.py 確認編號。")

    def read(self):
        """回傳一幀影像（numpy 陣列），讀不到時回傳 None。"""
        if self._cap is None:
            return None
        ok, frame = self._cap.read()
        return frame if ok else None

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
            self._cap = None
