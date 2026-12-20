# Changelog / 更新日志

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
