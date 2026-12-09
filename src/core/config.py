"""讀取 config.yaml 與 poses.yaml。"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path = ROOT / "config.yaml") -> dict:
    path = Path(path)
    with path.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    # YAML 的 key 可能被讀成字串，統一轉成 int
    cfg["slots"] = {int(k): v for k, v in cfg["slots"].items()}
    cfg["_root"] = path.parent
    return cfg


def load_poses(cfg: dict) -> dict:
    """真手臂模式必須有 poses.yaml；mock 模式找不到時退回範例檔。"""
    root = Path(cfg.get("_root", ROOT))
    poses_path = root / cfg.get("poses_file", "poses.yaml")
    if not poses_path.exists():
        if cfg["robot"]["use_real"]:
            raise FileNotFoundError(
                f"找不到 {poses_path.name}。真手臂模式需要先執行 "
                "`python tools/record_pose.py` 錄製姿勢。"
            )
        poses_path = root / "poses.example.yaml"
        print(f"[設定] mock 模式：使用 {poses_path.name}（假資料）")
    with poses_path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
