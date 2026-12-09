"""確認鏡頭編號與人臉偵測。

用法：
  python tools/camera_check.py              # 列出所有打得開的鏡頭編號
  python tools/camera_check.py --index 1    # 開啟 1 號鏡頭預覽，框出偵測到的臉（按 q 離開）
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vision.face_detector import FaceDetector  # noqa: E402


def list_cameras(max_index: int = 6) -> None:
    found = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i)
        if cap.isOpened() and cap.read()[0]:
            found.append(i)
        cap.release()
    print(f"打得開的鏡頭：{found if found else '沒有'}")
    print("用 --index N 逐一預覽，確認哪個是相機手臂、哪個是燈光手臂，再填進 config.yaml。")


def preview(index: int) -> None:
    cap = cv2.VideoCapture(index)
    det = FaceDetector()
    while True:
        ok, frame = cap.read()
        if not ok:
            print("讀不到畫面。")
            break
        faces = det.detect_all(frame)
        for (x, y, w, h) in faces:
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 200, 0), 2)
        face = det.detect(frame)
        if face:
            cv2.putText(frame, f"target ({face.cx:.2f}, {face.cy:.2f})", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 0), 2)
        cv2.imshow(f"camera {index}  (q to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", type=int)
    a = ap.parse_args()
    preview(a.index) if a.index is not None else list_cameras()
