"""讀取 config.yaml 與 poses.yaml。"""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_config(path: str | Path = ROOT / "config.yaml") -> dict:
    path = Path(path)
    with path.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["_root"] = path.parent
    return cfg


def enabled_arms(cfg: dict) -> dict[str, dict]:
    return {name: a for name, a in cfg["arms"].items() if a.get("enabled", True)}


def load_poses(cfg: dict) -> dict:
    """回傳 {手臂名稱: {姿勢名稱: {關節: 角度}}}。
    有任一支真手臂時必須有 poses.yaml；全部是 mock 時找不到就用範例檔。"""
    root = Path(cfg.get("_root", ROOT))
    poses_path = root / cfg.get("poses_file", "poses.yaml")
    if not poses_path.exists():
        if any(a["use_real"] for a in enabled_arms(cfg).values()):
            raise FileNotFoundError(
                f"找不到 {poses_path.name}。真手臂模式需要先執行 "
                "`python tools/record_pose.py --arm <手臂名稱>` 錄製 home 姿勢。"
            )
        poses_path = root / "poses.example.yaml"
        print(f"[設定] mock 模式：使用 {poses_path.name}（假資料）")
    with poses_path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
