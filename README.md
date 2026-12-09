# SO-101 收納盒取物助手

用語音或打字說出想要的物品，SO-101 手臂從固定位置的收納盒取出、遞給你，再回到原位。

架構文件（模組、狀態機、分工）：https://claude.ai/artifact/EvCoYBzfMFSx2KxM79m9j2

## 快速開始（不接手臂，mock 模式）

```bash
git clone <這個 repo>
cd so101-fetch-assistant
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest                                  # 跑測試
python src/main.py --mock --no-voice    # 打字測試：輸入「剪刀」「停」「回家」，q 離開
```

## 接上真手臂

1. 安裝 LeRobot（Python 3.12）：
   ```bash
   git clone https://github.com/huggingface/lerobot.git
   cd lerobot && pip install -e ".[feetech]"
   ```
2. 接線：控制板接電源（電壓要符合馬達版本）＋ USB-C 接電腦。
3. 找埠號、校正：
   ```bash
   lerobot-find-port
   lerobot-calibrate --robot.type=so101_follower --robot.port=<埠號> --robot.id=my_arm
   ```
4. 修改 `config.yaml` 的 `robot.port`、`robot.id`。
5. 錄姿勢（產生 `poses.yaml`）：`python tools/record_pose.py`
6. 執行：`python src/main.py --real`

> ⚠️ `home` 姿勢請錄成手臂收合、靠在桌面上的姿勢。程式結束斷線時馬達會失去扭力，手臂若在半空中會掉下來。
> ⚠️ 第一次上真機時，把 `motion.max_step_deg` 調小（例如 1.0），手放在電源旁。

## 語音

```bash
pip install vosk sounddevice
```
下載中文模型放到 `models/`（見 `models/README.md`）。沒有模型時程式會自動只用文字輸入。

## 資料夾

```
config.yaml            物品表、硬體與動作參數
poses.yaml             真手臂的姿勢（record_pose.py 產生，要 commit）
poses.example.yaml     mock 用的假姿勢
src/main.py            進入點
src/core/              types / parser / controller / config   ← A 負責
src/inputs/            文字與語音輸入                         ← A 負責
src/robot/             介面、真假手臂、技能（狀態機）         ← B 負責
tools/record_pose.py   錄姿勢工具                             ← B 負責
tests/                 單元測試（全部用 mock，不需硬體）
```

兩人的交界：`Skills.fetch(slot_id) -> Result`，以及 `src/core/types.py` 的資料結構。

## 協作規則

- `main` 隨時可以在真手臂上跑；每個功能開一個分支，發 PR 由對方看過再合併。
- PR 前先跑 `pytest`。
- 調參數改 `config.yaml`，不要把數值寫死在程式裡。
- LeRobot 版本：（裝好後填上 `pip show lerobot` 的版本號）
