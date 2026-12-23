# Changelog / 更新日志

## v1.2.0 — 2026-12-23

### 中文
- 无硬件充电标志的键鼠（如 Kzzi K98 V2）新增「充电中（推断）」显示：检测到电量比上一轮上升时，在百分比前显示 ⚡ 并在悬停/托盘提示标注「充电中（推断）」，保持 15 分钟；电量下降（如拔线后回落）或超时后立即取消。罗技 HID++ 设备仍使用硬件状态字节，不受影响。

### English
- For mice/keyboards without a hardware charging flag (e.g. Kzzi K98 V2), added “Charging (inferred)”: when the battery percentage rises compared with the previous poll, a ⚡ bolt is shown with “Charging (inferred)” in the hover/tray tooltip for 15 minutes; it is cleared immediately when the battery drops (e.g. after unplugging) or when the window expires. Logitech HID++ devices still use the hardware status byte.

## v1.1.1 — 2026-12-22

### 中文
- 修复鼠标未充电却偶发显示「已充满/充电中」的误报：现在只有连续两次刷新（约 30 秒间隔）都读到「充电中」状态才显示 ⚡ 和「充电中」，读到放电或 FULL 立即取消；不再把状态字节 `3`（FULL）显示为「已充满」，只有真正在充电时才显示充电标记。

### English
- Fixed false “Charging / Fully charged” indicators when the mouse was not charging: the ⚡ bolt and “Charging” tooltip now require two consecutive charging readings (~30 s apart), are cleared immediately on discharging/full, and status byte `3` (FULL) is no longer shown as “Fully charged” — the indicator appears only while actually charging.

## v1.1.0 — 2026-12-21

### 中文
- 新增充电状态显示：支持罗技 HID++ 的蓝牙设备（MX Master 3S 等）在充电或已充满时，电量条中百分比前会显示闪电标记，悬停提示与托盘提示显示「充电中」/「已充满」。
- 说明：Kzzi K98 V2 等仅通过标准蓝牙电量服务上报百分比的设备没有充电标志，保持只显示电量（已实测官方网页驱动与系统设备属性均无充电字段）。

### English
- Added charging status: Logitech HID++ Bluetooth devices (e.g. MX Master 3S) now show a bolt icon before the percentage while charging or fully charged, with “Charging” / “Fully charged” in the hover and tray tooltips.
- Note: devices that only report a standard Bluetooth battery percentage (e.g. Kzzi K98 V2) have no charging flag and still show the percentage only (verified against Windows device properties and the official web driver).

## v1.0.0 — 2026-12-20

### 中文
- 首个公开版本：任务栏右侧悬浮电量条，实时显示已连接蓝牙鼠标、键盘、耳机的电量数字、设备图标与颜色分级（≥50% 绿 / 20–49% 橙 / <20% 红）。
- 托盘图标 + 右键菜单：立即刷新、电量提醒设置、显示/隐藏电量条、切换显示器、开机自启动、恢复默认位置、打开日志、退出。
- 低电量弹窗提醒：每台设备可自定义多个警戒值（如 `40,25,10`）；未设置的设备默认在低于 20% / 10% / 5% 时提醒；同一档只提醒一次，充电回升后重新生效；启动时已低电会补发一次。
- 支持拖动电量条并记忆位置；自适应深色/浅色任务栏；启动时自动写入开机自启动。
- exe 内置版本号（FileVersion `1.0.0.0` / ProductVersion `1.0.0`）。

### English
- Initial public release: a floating battery bar near the Windows 11 taskbar showing connected Bluetooth mice, keyboards and headphones with device icons, numeric percentage and color levels (green ≥50%, orange 20–49%, red <20%).
- Tray icon with menu: refresh now, alert settings, show/hide bar, choose monitor, start with Windows, reset position, open logs, quit.
- Low-battery pop-up reminders: per-device custom thresholds (e.g. `40,25,10`); unset devices use 20% / 10% / 5% by default; each threshold fires once and re-arms after charging; notifies once on startup if already low.
- Drag to move (position remembered), dark/light taskbar themes, auto-start enabled by default.
- Version metadata embedded in the exe (FileVersion `1.0.0.0` / ProductVersion `1.0.0`).
