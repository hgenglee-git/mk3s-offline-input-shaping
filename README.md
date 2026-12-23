# MK3S Offline Input Shaping Playback

在原廠 8-bit **Original Prusa i3 MK3S**（ATmega2560 / Einsy RAMBo 1.0a）**不換主板**的前提下，
把 Input Shaping 與 Pressure Advance 的運算搬到電腦端預先算好，輸出 512 B SD 磁區對齊的
`.ist` v0.1 步進時間表，再由改裝版 MK3S 韌體（`3.14.1-IST`）以 `M980` 指令離線播放。

> ## ⚠️ 安全聲明：目前為 M2 v4.1 模擬階段，尚未刷機實測
>
> 本專案至今**只完成電腦端轉譯、振動模擬、PC 閉迴路測試與韌體編譯期分析，尚未刷入任何
> 實機、未做 M3 空跑、更未實印**。韌體已由審查端以正式版 v3.14.1 基底完整編譯驗證，待放行後，才可依 [`docs/測試操作手冊.md`](docs/測試操作手冊.md) 進行
> M3「無耗材、不加熱、Z ≥ 25 mm 抬高空跑」5 關演練；5 關全過前**嚴禁裝載耗材或加熱實印**。
> 播放期間斷電續印、斷料偵測與撞車偵測會暫時關閉（結束後自動恢復），測試全程人員必須在旁看守，
> 並備妥原廠 3.14.1 `.hex` 以便隨時刷回。

## 專案定位與架構

```text
PrusaSlicer G-code
      │
      ▼  電腦端（Python，mk3s_offline_is/）
  解析 → 全檔 look-ahead 規劃 → Input Shaping (ZV/MZV/EI)
      → Hann 平滑 Pressure Advance → 1 ms 時隙取樣（hp_errfb 量化抖動）
      │
      ├──►  <name>.ist          512 B 對齊步進時間表（格式見 FORMAT_v0.1.md）
      └──►  <name>_is.gcode     包裝檔：歸零、網格調平後以 M980 呼叫 .ist
      │
      ▼  SD 卡 → MK3S 改裝韌體 3.14.1-IST（prusa_firmware_changes/）
  M980 離線播放：4 塊環形緩衝、40 kHz ISR 步進輸出、
  world2machine + MBL + Live Z 即時補償、暫停/停靠/恢復/停止
```

- **韌體基準**：`prusa3d/Prusa-Firmware` commit
  `74a577bc0e5902767b072ee85f499dc1361bf6ba`（正式版標籤 v3.14.1）。改動以 patch +
  `Firmware/is_playback.{h,cpp}` 形式提供，`IS_OFFLINE_PLAYBACK` 由標頭檔內建啟用，
  版本字串覆寫為 `3.14.1-IST`，不需另外注入編譯巨集。
- **`.ist` v0.1 格式**：little-endian、512 B 磁區對齊、24 B 塊標頭、每塊 122 筆
  1 ms 紀錄、CRC-16-CCITT 驗證、事件紀錄（溫度/風扇/暫停點等）。
  完整規格見 [`mk3s_offline_is/FORMAT_v0.1.md`](mk3s_offline_is/FORMAT_v0.1.md)。

## 目前進度（2026-12-23，v4.1）

| 里程碑 | 內容 | 狀態 |
|---|---|---|
| **M1** | Python 轉譯器、`.ist` v0.1 格式、二階振動模擬器 | ✅ 完成。`pytest` **30 passed / 1 skipped / 0 failed**（skip 為真實檔端到端測試，原始 G-code 未隨附）。報告：[`mk3s_offline_is/output/M1_REPORT.md`](mk3s_offline_is/output/M1_REPORT.md) |
| **M2** | ATmega2560 韌體播放引擎，含四輪審查修正 v4.1（播放引擎未改；patch 改由 `git diff` 產生、基底更正為正式版 v3.14.1、編譯腳本 LTO/pipefail 修正） | ✅ 模擬、PC 閉迴路測試（[`harness/`](harness/)）與審查端完整韌體編譯完成。**尚未刷機。** 修正對照：[`docs/README_M2_V4_1_FOR_CLAUDE.md`](docs/README_M2_V4_1_FOR_CLAUDE.md) |
| **M3** | 無耗材、不加熱、Z ≥ 25 mm 抬高空跑 5 關演練 | 🟡 操作手冊與空跑檔皆已更新 v4.1：5 組（[`samples/m3_airprint/`](samples/m3_airprint/)，含新增 `M3_5FN` 風扇關卡，時長 66.57/20.98/90.96/183.41/268.62 秒）已補齊並經 `check_airprint.py` 校驗，待 M2 放行後執行 |
| **M4** | 實印驗證 | ⬜ 未開始。開始前必須先完成 [`docs/M4_TODO.md`](docs/M4_TODO.md) 的 3 項修正 |

### 安全與控制機制（M2 v4.1）

- 4 塊環形緩衝（488 ms：3 塊覆寫原廠 `block_buffer` + 1 靜態槽）。
- 200 ms 速度線性加減速；停靠/恢復加減速 100% 由 ISR 驅動，不受 40 ms LCD 卡頓影響。
- 停靠中按停止約 220 ms 平順停下；恢復中保留暫停請求（不吃掉）。
- 暫停優先等待安全暫停點（最多 3 秒），逾時才啟動減速停靠；停止為立即減速。
- `world2machine` + MBL（網格調平）+ Live Z 即時補償；風扇以檔案基準值比例調整、
  溫度以差值調整，避免 Tune 後被檔案事件覆寫或連續調節複利誤差。

## 實測數據

### 真實檔效益（31 分鐘檔，0.6 mm PLA）

來源：`Single_V4_020_OverhangFix.gcode`（PrusaSlicer 2.9.8、MK3S 0.6 mm 噴嘴、
層高 0.2 mm、線寬 0.65 mm），ZV 整形 + `hp_errfb` 量化。
原始數據：[`docs/real_31min_sweep_summary.json`](docs/real_31min_sweep_summary.json)。

| 設定 | 總時間 | 相對原廠提速 | 最大連續擠出體積流量 | 4 軸終點誤差 |
|---|---:|---:|---:|---:|
| 原生 1800/1200 mm/s²（未整形） | 31.39 min | — | 14.25 mm³/s | 0 |
| IS + 2500 mm/s² | 29.24 min | +6.83% | 14.25 mm³/s | 0 |
| IS + 3500 mm/s² | 28.53 min | +9.09% | 14.25 mm³/s | 0 |
| IS + 4000 mm/s² | 28.29 min | +9.88% | 14.25 mm³/s | 0 |

最大連續體積流量 14.25 mm³/s 未超過 E3D V6 熱端約 15 mm³/s 上限。
注意 3500 / 4000 mm/s² 高於原廠一般模式上限，M3 空跑將先從原廠加速度驗證。

### 資源佔用（`MK3S_ENGLISH`）

下表為第六輪審查以正式版 v3.14.1 基底完整編譯的結果，已重編出測試韌體 `MK3S_3.14.1-IST_M3_feb1611.hex`，通過 Intel HEX 校驗與反組譯檢查，可進入 M3 抬高空跑（尚未刷機）。堆疊為靜態估計，尚未在實機量測；先前文件寫的 608 B 出自分析工具的快取錯誤，已修正。

| 項目 | 實測值 |
|---|---|
| Flash | 243,456 B（92.9%；原廠 230,756 B），剩餘約 10,496 B |
| 靜態 SRAM | 6,355 / 8,192 B，剩餘約 1,837 B |
| 播放時堆疊估計餘裕（靜態分析） | 約 957 B |
| 非播放時堆疊估計餘裕（最壞為 XYZ 校正） | 約 381 B |
| 停靠/恢復中按停止 | 最慢 224 ms 平順停下 |
| LCD 卡頓 5–40 ms | 停靠停前速度鎖定 X 9 / Y 5 mm/s |

## 快速重現

### 1. Python 轉譯器與測試

需求：Python 3.12（開發環境）、`numpy`、`matplotlib`；跑測試另需 `pytest`。

```bash
cd mk3s_offline_is
python3 -m venv .venv
.venv/bin/pip install numpy matplotlib pytest
.venv/bin/python -m pytest -q        # 預期：30 passed, 1 skipped

# G-code → .ist + 包裝檔（--accel-xy 同時覆寫 M201 與 M204 上限）
.venv/bin/python -m mk3s_is.cli translate <input.gcode> out.ist \
    --output-wrapper out_is.gcode --accel-xy 3500 --report-json out.json

# 轉角振動與低速量化模擬套件
.venv/bin/python -m mk3s_is.cli simulate --out-dir output
```

主要選項：`--shaper-x/--shaper-y`（`zv` 預設，可選 `mzv`/`ei`）、
`--freq-x/--freq-y`（預設 40 Hz）、`--zeta-x/--zeta-y`（預設 0.1）、
`--pa-k`、`--pa-smooth`（預設 0.02 s）、`--dither`（預設 `hp_errfb`）、
`--accel-xy/--vel-xy/--jerk-xy`。完整說明：`python -m mk3s_is.cli translate --help`。
注意：共振頻率目前以 40 Hz / ζ=0.1 測試，實機量測後應以實際值重新轉譯。

### 2. 編譯 MK3S 韌體（產出 `.hex` / `.elf` / `.map` 並驗證）

需求：`avr-gcc` 工具鏈（審查基準 7.3.0）、CMake、Ninja；simavr 為選配。

```bash
# 先取得原廠韌體（腳本會 checkout 基準 commit、套 patch、複製 is_playback.{h,cpp}）
git clone https://github.com/prusa3d/Prusa-Firmware.git ../Prusa-Firmware

./scripts/build_and_verify_mk3s.sh ../Prusa-Firmware
```

腳本依序：checkout 基準 commit → 套用
[`prusa_firmware_changes/prusa_firmware_m2.patch`](prusa_firmware_changes/prusa_firmware_m2.patch)
並複製 `is_playback.{h,cpp}` → 以 `cmake/AnyAvrGcc.cmake` toolchain 編譯
`MK3S_ENGLISH` → 驗證 `is_playback_run` 符號（ISR 已被 LTO 併入中斷）與
`3.14.1-IST` 版本字串 → `avr-size` 與堆疊分析 → simavr 基準（若已安裝）。
產出在 `build_artifacts_m2_v4/`（已被 `.gitignore` 排除）。
**編譯成功不等於可刷機**：刷寫前請先完成審查放行並照操作手冊備份 `M503` 與 Live Z。

### 3. M3 安全空跑（M2 放行後）

把空跑檔（v4.1 共 5 組：`M3_1X`、`M3_2SQ`、`M3_3SH`、`M3_5FN`、`M3_4FL`，各含 `.gcode` + `.ist`，位於 `samples/m3_airprint/`）複製到 SD 卡根目錄，
依 [`docs/測試操作手冊.md`](docs/測試操作手冊.md) 由簡到難逐關執行。
全部為 Z ≥ 25 mm、不加熱（`M104 S0` / `M140 S0`）、不擠出（E = 0）、原廠加速度。

## 目錄結構

```text
mk3s-offline-input-shaping/
├── README.md
├── LICENSE                            # GNU GPL v3.0
├── .gitignore
├── mk3s_offline_is/                   # Python 轉譯器、模擬器、測試與基準報告
│   ├── FORMAT_v0.1.md                 # .ist v0.1 二進位格式規格書
│   ├── mk3s_is/                       # 核心套件（cli, config, gcode_parser,
│   │                                  #   planner, shaper, pressure_advance,
│   │                                  #   format_ist, sampler, simulator, report）
│   ├── tests/                         # pytest 測試套件
│   ├── tools/
│   │   ├── check_airprint.py          # M3 空跑 .ist 拆解校驗工具
│   │   └── generate_m3_airprint.py    # M3 空跑檔產生器
│   ├── m2_bench/                      # simavr 基準（isr_bench.cpp）與堆疊分析
│   └── output/                        # M1/M2 報告、圖表 PNG 與 JSON 數據
├── prusa_firmware_changes/            # Prusa-Firmware v3.14.1 (74a577bc) 改動
│   ├── prusa_firmware_m2.patch
│   └── Firmware/
│       ├── is_playback.h
│       └── is_playback.cpp
├── harness/                           # PC 端 C++ 閉迴路模擬（h.cpp, t4b.py, u.py, t_airprint.py, t_sd_stall.py）
├── scripts/
│   └── build_and_verify_mk3s.sh       # 一鍵編譯 + 符號/版本/大小/堆疊/simavr 驗證
├── samples/
│   └── m3_airprint/                   # M3 安全抬高空跑檔（v4.1 五組，含 M3_5FN 風扇關卡）
└── docs/
    ├── 測試操作手冊.md                 # M3 5 關安全空跑與復原手冊（v4.1）
    ├── M3_TEST_REPORT_TEMPLATE.md     # M3 實機測試報告範本
    ├── M4_TODO.md                     # M4 實印前待修清單
    ├── README_M2_V4_FOR_CLAUDE.md     # M2 v4 審查修正對照表
    ├── README_M2_V4_1_FOR_CLAUDE.md   # M2 v4.1 第四輪審查修正與驗證紀錄
    └── real_31min_sweep_summary.json  # 31 分鐘真實檔掃描數據
```

## 授權與上游致謝

本專案以 **GNU General Public License v3.0** 釋出，見 [`LICENSE`](LICENSE)。

- 韌體改動基於 [prusa3d/Prusa-Firmware](https://github.com/prusa3d/Prusa-Firmware)
  v3.14.1（commit `74a577bc0e5902767b072ee85f499dc1361bf6ba`，GPL v3）。
- Input Shaping 公式（ZV/MZV/EI）參考 [Klipper](https://github.com/Klipper3d/klipper)
  `klippy/extras/shaper_defs.py`（GPL v3），出處已標註於
  `mk3s_offline_is/mk3s_is/shaper.py`。
