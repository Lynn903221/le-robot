# 校正檔備份

LeRobot 把校正檔存在 `~/.cache/huggingface/lerobot/calibration/robots/so101_follower/<id>.json`。

- 校正完後，把那個 json 複製一份到這個資料夾並 commit。
- 換電腦時，把它複製回上面的路徑，就不用重新校正。
- 檔名中的 `<id>` 要和 `config.yaml` 的 `robot.id` 一致。
