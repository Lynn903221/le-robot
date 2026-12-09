# SO-101 雙手臂自動跟拍與打光

兩支 SO-101 手臂各用一顆追蹤鏡頭找到人的正臉，持續轉動讓臉保持在畫面中：
相機手臂（從臂）夾手機負責運鏡，燈光手臂（主臂）夾 LED 燈負責打光。
用語音或打字控制：「開始跟拍」「暫停」「回家」，加上「燈光」或「相機」只控制其中一支。

架構文件（硬體、狀態機、分工）：https://claude.ai/artifact/Ej84iNdygJkNr8AYvHHGdc

## 快速開始（什麼硬體都不用）

```bash
git clone https://github.com/Lynn903221/le-robot.git
cd le-robot
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest                                          # 跑測試（含閉迴路模擬）
python src/main.py --mock --sim --no-voice      # 假手臂 + 虛擬的臉，看追蹤過程
python src/main.py --mock --no-voice --only camera   # 假手臂 + 筆電鏡頭，看它對你的臉怎麼反應
```

輸入「開始跟拍」「燈光暫停」「回家」試試看，輸入 q 離開。

## 接上真手臂

1. 安裝 LeRobot（Python 3.12）：
   ```bash
   git clone https://github.com/huggingface/lerobot.git
   cd lerobot && pip install -e ".[feetech]"
   pip install "opencv-python<5"     # LeRobot 可能會把 OpenCV 升到 5，要降回 4
   ```
2. 接線：每支手臂的控制板各接電源與 USB。主臂一律用 5V；從臂依馬達版本（7.4V 版用 5V、12V 版用 12V）。燈另外供電。
3. 找埠號，兩支手臂**都用 follower 類型**校正（主臂也是）：
   ```bash
   lerobot-find-port
   lerobot-calibrate --robot.type=so101_follower --robot.port=<相機手臂埠號> --robot.id=camera_arm
   lerobot-calibrate --robot.type=so101_follower --robot.port=<燈光手臂埠號> --robot.id=light_arm
   ```
4. 找追蹤鏡頭編號：`python tools/camera_check.py`，再用 `--index N` 預覽確認是哪一顆。
5. 把埠號與鏡頭編號填進 `config.yaml` 的 `arms`。
6. 錄 home 姿勢（產生 `poses.yaml`，要 commit）：
   ```bash
   python tools/record_pose.py --arm camera
   python tools/record_pose.py --arm light
   ```
7. 先單獨測一支：`python src/main.py --real --only camera --no-voice --verbose`
   - 臉往右、手臂卻往左轉 → `pan_sign` 改成 -1；上下相反 → `tilt_sign` 改成 -1
   - 會來回抖 → 調低 `kp_deg`、加大 `deadzone` 或 `smoothing`；跟不上 → 反過來調
8. 兩支一起：`python src/main.py --real`

> ⚠️ 程式結束時手臂會先回 home 再斷線，斷線後馬達失去扭力，所以 home 要錄成不會倒下的穩定姿勢。
> ⚠️ 手機約 200 g，請夾在靠近手腕的位置、手臂不要伸直，運作幾分鐘就摸一下馬達溫度。
> ⚠️ 主臂當從臂使用是我們的推測做法，尚未實測；第一週請優先驗證。

## 語音

```bash
pip install vosk sounddevice
```
下載中文模型放到 `models/`（見 `models/README.md`）。沒有模型時程式會自動只用文字輸入。

## 資料夾

```
config.yaml              兩支手臂的埠號、鏡頭、追蹤參數
poses.yaml               真手臂的 home 姿勢（record_pose.py 產生）
poses.example.yaml       mock 用的假姿勢
src/main.py              進入點
src/core/                types / parser / controller / config     ← A 負責
src/inputs/              文字與語音輸入                           ← A 負責
src/vision/              鏡頭、人臉偵測、模擬場景                 ← A 負責
src/tracking/            追蹤數學（controller_math）與狀態機      ← B 負責
src/robot/               介面、真手臂、假手臂                     ← B 負責
tools/                   record_pose.py、camera_check.py          ← B / A
tests/                   單元測試與閉迴路模擬（不需硬體）
```

兩人的交界：`src/core/types.py` 的 `Face`。A 保證給出準確穩定的臉位置，B 保證手臂跟得上又不抖。

## 協作規則

- `main` 隨時可以跑；每個功能開一個分支，發 PR 由對方看過再合併。
- PR 前先跑 `pytest`。
- 調參數改 `config.yaml`，不要把數值寫死在程式裡。
- LeRobot 版本：（裝好後填上 `pip show lerobot` 的版本號）
