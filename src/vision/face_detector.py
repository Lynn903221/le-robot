"""人臉偵測：找出畫面中最大的正臉。

預設用 OpenCV 內建的 Haar 正臉模型：不用另外下載、CPU 就能即時跑，而且只認正臉，剛好符合需求。
之後想換成更準的模型（例如 MediaPipe、YuNet），只要保持 detect(frame) -> Face | None 的介面即可。
"""
from __future__ import annotations

import cv2

from core.types import Face


class FaceDetector:
    def __init__(self, min_size_ratio: float = 0.08, min_neighbors: int = 5):
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._cascade = cv2.CascadeClassifier(path)
        if self._cascade.empty():
            raise RuntimeError(f"載入人臉模型失敗：{path}")
        self.min_size_ratio = min_size_ratio
        self.min_neighbors = min_neighbors

    def detect_all(self, frame) -> list[tuple[int, int, int, int]]:
        """回傳所有臉的 (x, y, w, h)，單位是像素。"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        h, w = gray.shape
        min_px = int(w * self.min_size_ratio)
        faces = self._cascade.detectMultiScale(
            gray, scaleFactor=1.1, minNeighbors=self.min_neighbors, minSize=(min_px, min_px)
        )
        return [tuple(int(v) for v in f) for f in faces]

    def detect(self, frame) -> Face | None:
        if frame is None:
            return None
        faces = self.detect_all(frame)
        if not faces:
            return None
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])   # 鎖定最大的臉
        h, w = frame.shape[:2]
        return Face(cx=(x + fw / 2) / w, cy=(y + fh / 2) / h, size=fw / w)
