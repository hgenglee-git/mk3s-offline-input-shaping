# MK3S 離線 Input Shaping — M3 安全抬高空跑實機匯報

## 1. 測試基準與環境資訊
- 測試日期：2026-12-__
- 測試機台：Original Prusa i3 MK3S（Einsy RAMBo 1.0a，無耗材、熱床清空、全程 Z >= 25 mm、不加熱、E = 0、原廠加速度 1800/1200）
- GitHub Repo：hgenglee-git/mk3s-offline-input-shaping（main commit 1583f8f）
- 測試韌體：MK3S_3.14.1-IST_M3_feb1611.hex（基底 Prusa-Firmware v3.14.1 74a577bc，Flash 243,456 B / 92.9%，剩餘 10,496 B，SHA-256 前後 8 碼 d653acfa...872f226f）
- 測試空跑包：samples/m3_airprint/（v4.1 共 5 組 10 檔）
- SD 卡規格：____ GB / FAT32（檔案皆放根目錄）

## 2. 刷機前備份與開機核對
- M503 備份檔（MK3S_M503_backup.txt）：[ ] 已存檔
- 刷機前 Live adjust Z 數值：________ mm（[ ] 已拍照）
- 原廠正式版 v3.14.1 官方 .hex：[ ] 已備妥
- PrusaSlicer 刷寫結果：[ ] Flashing succeeded
- LCD Support 版本號顯示 3.14.1-IST：[ ] 確認一致
- 刷機後 Auto home 三軸歸零：[ ] 正常無異音
- 開印無耗材提示處理：[ ] 跳出 Continue? 選 Yes / [ ] 未跳出 / [ ] 已改 Checks -> Filament -> Warn

## 3. M3 逐關實機結果（請填 PASS 或 FAIL）

- 開始前｜SD 卡只放 M3_1X.gcode、不放 .ist
  結果：[ ] PASS / [ ] FAIL（未通過就不要進行後面的關卡）
  錯誤保護：LCD 顯示 IS ERR 2，按旋鈕後結束列印（[ ] 是 / [ ] 否）
  備註：

- 關卡 0｜M3_1X.gcode（移動中按 Stop）
  結果：[ ] PASS / [ ] FAIL
  減速手感：約 0.2 s 平順減速停下並解除馬達（[ ] 是 / [ ] 否）
  備註 / LCD 訊息：

- 關卡 1｜M3_1X.gcode（單軸慢速 40 mm/s，約 67 秒）
  結果：[ ] PASS / [ ] FAIL
  播放確認：無 IS ERR 且確實來回移動約 67 秒（[ ] 是 / [ ] 否）
  紙上十字比對：[ ] 吻合 / [ ] 偏移約 ____ mm（方向：____）
  備註 / 異音觀察：

- 關卡 2｜M3_2SQ.gcode（60x60 mm 方形 6 圈，約 21 秒）
  結果：[ ] PASS / [ ] FAIL
  紙上十字比對：[ ] 吻合 / [ ] 偏移約 ____ mm（方向：____）
  備註 / 轉角聲音觀察：

- 關卡 3a｜M3_3SH.gcode（暫停 -> 回抽停靠 -> 恢復，約 91 秒）
  結果：[ ] PASS / [ ] FAIL
  停靠與恢復動作：依序抬 Z/停靠顯示 IS Paused，Resume 續播完畢（[ ] 是 / [ ] 否；E 馬達沒轉是預期現象，不算 FAIL）
  紙上十字比對：[ ] 吻合 / [ ] 偏移約 ____ mm（方向：____）
  備註：

- 關卡 3b｜M3_3SH.gcode（IS Parking... 移動途中按 Stop）
  結果：[ ] PASS / [ ] FAIL
  停止反應：0.3 s 內平順減速停下並進入原廠結束流程（[ ] 是 / [ ] 否）
  備註 / LCD 訊息：

- 關卡 3c｜M3_5FN.gcode（Tune 風扇連調，約 3 分 03 秒）
  結果：[ ] PASS / [ ] FAIL
  風扇行為：200 -> 100 -> 120 後，經後續 M106 S200 維持約 120，結尾 M107 歸 0（[ ] 是 / [ ] 否）
  紙上十字比對：[ ] 吻合 / [ ] 偏移約 ____ mm（方向：____）
  備註：

- 關卡 3d｜M3_3SH.gcode（移動中拔 SD 卡異常保護）
  結果：[ ] PASS / [ ] FAIL
  保護反應：約 0.2 s 平順停下、LCD 顯示 IS ERR 9、按旋鈕後進入停止流程且加熱目標歸 0、不當機重開（[ ] 是 / [ ] 否）
  備註 / 實際顯示錯誤碼：

- 關卡 4｜M3_4FL.gcode（12 層加密填充完整空跑，約 4 分 29 秒）
  結果：[ ] PASS / [ ] FAIL
  紙上十字比對：[ ] 吻合 / [ ] 偏移約 ____ mm（方向：____）
  備註 / 全程順暢度與聲音：

## 4. 整體結論與刷回狀態
- M3 總結論：[ ] 開始前測試與全部 8 項通過，評估進入 M4 規劃 / [ ] 部分失敗（失敗關卡：____），暫停不進 M4
- 測試後韌體狀態：[ ] 暫留 3.14.1-IST / [ ] 已刷回原廠 v3.14.1 並確認 Live adjust Z 一致

## 5. 隨附資料清單
- [ ] LCD Support 版本號 3.14.1-IST 照片
- [ ] 各關卡紙上十字標記 Mark paper 與 Compare mark 對照照片
- [ ] 異常時：LCD 錯誤畫面照片 + 10 秒含聲音錄影 + MK3S_M503_backup.txt

## 6. 給 Muse 的後續更新指示（M3 跑完後執行）
- 請將本次 M3 實機紀錄整理存檔至 docs/M3_TEST_LOG.md
- 同步更新 README.md 的 M3 里程碑狀態（通過或待修正項）後 commit 並 push 到 main
