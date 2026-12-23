"""蓝牙电量任务栏工具 — 入口。

功能：任务栏右下角悬浮电量条 + 系统托盘图标，展示已连接蓝牙外设的电量。
"""
import ctypes
import json
import logging
import os
import queue
import sys
import threading
import tkinter as tk

import config as cfgmod
import alerts
import icons
import monitor
import version

log = logging.getLogger(__name__)

MUTEX_NAME = "Local\\BtBatteryTray.SingleInstance"
ERROR_ALREADY_EXISTS = 183


def _probe(out_path):
    cfg = cfgmod.Config()
    devices = monitor.fetch_status(
        thresholds=cfg.get("thresholds"), overrides=cfg.get("device_type_overrides")
    )
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(devices, f, ensure_ascii=False, indent=2)
    return 0


class Controller:
    def __init__(self, root, cfg):
        import overlay  # 延迟导入，--probe 模式无需 tk

        self.root = root
        self.cfg = cfg
        self.devices = []
        self.version = 0
        self._lock = threading.Lock()
        self.visible = bool(cfg.get("show_bar", True))
        self.auto_start = bool(cfg.get("auto_start", True))
        self.actions = queue.Queue()
        self.refresh_evt = threading.Event()
        self.stop_evt = threading.Event()
        self._last_version = -1
        self._last_light = icons.is_light_taskbar()
        self._tick_count = 0
        self.icon = None
        self.tracker = alerts.AlertTracker()
        self.settings_dialog = None

        self.autostart_var = tk.BooleanVar(value=self.auto_start)
        callbacks = {
            "refresh": self.request_refresh,
            "hide_bar": self.hide_bar,
            "toggle_autostart": self.toggle_autostart,
            "reset_position": self.reset_position,
            "open_settings": self.open_settings,
            "open_logs": self.open_logs,
            "quit": self.quit,
            "on_position": self._save_position,
            "autostart_var": self.autostart_var,
        }
        self.bar = overlay.BatteryBar(root, callbacks)
        import notify_ui

        self.popups = notify_ui.PopupManager(root, self)
        self._bar_shown = False
        mons = overlay.list_monitors()
        mon_dev = cfg.get("monitor_device") or ""
        valid = {m["device"] for m in mons}
        if mon_dev not in valid:
            mon_dev = next((m["device"] for m in mons if m["primary"]), mons[0]["device"] if mons else "")
        self.monitor_device = mon_dev
        self.bar.set_monitor(mon_dev)
        self._monitors = mons
        pos = cfg.get("position")
        if isinstance(pos, (list, tuple)) and len(pos) == 2:
            try:
                self.bar.set_custom_position((int(pos[0]), int(pos[1])))
            except Exception:
                pass

    # ---- 启动 ----

    def start(self):
        self._sync_autostart_on_start()
        self._start_tray()
        self._worker = threading.Thread(target=self._worker_loop, name="bt-refresh", daemon=True)
        self._worker.start()
        self.root.after(120, self._tick)

    def _sync_autostart_on_start(self):
        if getattr(sys, "frozen", False) and not os.environ.get("BT_TRAY_NO_AUTOSTART"):
            import autostart

            autostart.set_enabled(self.auto_start)
        # 未打包运行时不动注册表，避免开发测试误改
        if not self.auto_start:
            self.autostart_var.set(False)

    def _start_tray(self):
        import pystray

        mon_items = []
        for mon in self._monitors:
            dev = mon["device"]

            # pystray 会校验回调签名，不能用带默认参数的 lambda
            def _make_action(d=dev):
                def action(icon, item):
                    self.actions.put(("set_monitor", d))

                return action

            def _make_checked(d=dev):
                def checked(item):
                    return self.monitor_device == d

                return checked

            mon_items.append(
                pystray.MenuItem(mon["label"], _make_action(), checked=_make_checked())
            )
        monitor_menu = pystray.Menu(*mon_items) if mon_items else pystray.Menu(
            pystray.MenuItem("未检测到显示器", lambda icon, item: None, enabled=False)
        )
        menu = pystray.Menu(
            pystray.MenuItem("立即刷新", lambda icon, item: self.request_refresh(), default=True),
            pystray.MenuItem("电量提醒设置…", lambda icon, item: self.actions.put("open_settings")),
            pystray.MenuItem(
                "显示电量条",
                lambda icon, item: self.actions.put("toggle_bar"),
                checked=lambda item: self.visible,
            ),
            pystray.MenuItem("显示位置", monitor_menu),
            pystray.MenuItem(
                "开机自启动",
                lambda icon, item: self.actions.put("toggle_autostart"),
                checked=lambda item: self.auto_start,
            ),
            pystray.MenuItem("恢复默认位置", lambda icon, item: self.actions.put("reset_position")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("打开日志文件夹", lambda icon, item: self.open_logs()),
            pystray.MenuItem("退出", lambda icon, item: self.actions.put("quit")),
        )
        img = icons.draw_tray_icon("unknown", None, self._last_light)
        self.icon = pystray.Icon(version.APP_ID, img, f"{version.APP_NAME} v{version.APP_VERSION}", menu)
        self.icon.run_detached()
        log.info("托盘图标已创建")

    # ---- 数据刷新 ----

    def _worker_loop(self):
        while not self.stop_evt.is_set():
            try:
                thresholds = self.cfg.get("thresholds")
                overrides = self.cfg.get("device_type_overrides")
                devices = monitor.fetch_status(thresholds=thresholds, overrides=overrides)
                with self._lock:
                    self.devices = devices
                    self.version += 1
                summary = " | ".join(
                    f'{d["name"]} {d["battery"] if d["battery"] is not None else "--"}%'
                    + (
                        " (充电中)"
                        if d.get("charge_state") == "charging"
                        else " (充电中·推断)"
                        if d.get("charge_state") == "charging_inferred"
                        else ""
                    )
                    for d in devices
                ) or "无已连接设备"
                log.info("刷新完成: %s", summary)
            except Exception:
                log.exception("刷新数据失败")
            timeout = max(5, int(self.cfg.get("refresh_seconds", 30)))
            self.refresh_evt.wait(timeout)
            self.refresh_evt.clear()
            if self.stop_evt.is_set():
                break

    def request_refresh(self):
        self.refresh_evt.set()

    # ---- 定时循环（Tk 线程） ----

    def _tick(self):
        try:
            while True:
                try:
                    action = self.actions.get_nowait()
                except queue.Empty:
                    break
                self._handle_action(action)
            if self.stop_evt.is_set():
                return
            self._tick_count += 1
            light = self._last_light
            if self._tick_count % 20 == 0:
                light = icons.is_light_taskbar()
            with self._lock:
                version = self.version
                devices = list(self.devices)
            if version != self._last_version:
                self._last_version = version
                self._last_light = light
                self._apply(devices, light)
                self._check_alerts(devices)
            elif light != self._last_light:
                self._last_light = light
                self._apply(devices, light)
        except Exception:
            log.exception("界面刷新异常")
        if not self.stop_evt.is_set():
            self.root.after(120, self._tick)

    def _apply(self, devices, light):
        pal = icons.palette(light)
        if self.visible:
            self.bar.render(devices, pal, light)
            if not self._bar_shown:
                self.bar.show()
                self._bar_shown = True
        self._update_tray(devices, pal, light)

    def _update_tray(self, devices, pal, light):
        if self.icon is None:
            return
        with_batt = [d for d in devices if d["battery"] is not None]
        if with_batt:
            worst = min(with_batt, key=lambda d: d["battery"])
            level, pct = worst["level"], worst["battery"]
        else:
            level, pct = "unknown", None
        try:
            self.icon.icon = icons.draw_tray_icon(level, pct, light)
            prefix = f"{version.APP_NAME} v{version.APP_VERSION}"
            if not devices:
                tip = f"{prefix} | 未连接蓝牙外设"
            else:
                parts = []
                for d in devices:
                    label = monitor.TYPE_LABELS.get(d["type"], "蓝牙设备")
                    val = f'{d["battery"]}%' if d["battery"] is not None else "--"
                    if d.get("charge_state") == "charging":
                        val += " 充电中"
                    elif d.get("charge_state") == "charging_inferred":
                        val += " 充电中(推断)"
                    parts.append(f"{label} {val}")
                tip = f"{prefix} | " + " | ".join(parts)
            self.icon.title = tip[:120]
        except Exception:
            log.exception("更新托盘图标失败")

    def snapshot_devices(self):
        with self._lock:
            return list(self.devices)

    # ---- 低电量提醒 ----

    def _check_alerts(self, devices):
        try:
            custom = self.cfg.get("alert_thresholds") or {}
            events = self.tracker.evaluate(devices, custom)
        except Exception:
            log.exception("电量提醒评估失败")
            return
        for ev in events:
            self._notify_alert(ev)

    def _notify_alert(self, event):
        title, text = alerts.format_notification(event)
        log.info("触发电量提醒: %s | %s", title, text)
        try:
            self.popups.show_alert(event)
        except Exception:
            log.exception("弹出电量提醒失败")

    def send_test_notification(self):
        try:
            self.popups.show_test()
        except Exception:
            log.exception("发送测试通知失败")

    def save_alert_thresholds(self, new_map):
        self.cfg.set("alert_thresholds", new_map)
        log.info("保存电量警戒值: %s", new_map)
        self.request_refresh()

    def open_settings(self):
        try:
            import settings_ui

            settings_ui.open_settings(self.root, self)
        except Exception:
            log.exception("打开设置窗口失败")

    def _update_menu(self):
        if self.icon is not None:
            try:
                self.icon.update_menu()
            except Exception:
                pass

    # ---- 动作 ----

    def _handle_action(self, action):
        if isinstance(action, tuple) and action and action[0] == "set_monitor":
            dev = action[1]
            self.monitor_device = dev
            self.cfg.set("monitor_device", dev)
            self.bar.set_monitor(dev)
            self.bar.set_custom_position(None)
            self.cfg.set("position", None)
            with self._lock:
                devices = list(self.devices)
            self._apply(devices, self._last_light)
            self._update_menu()
            return
        if action == "toggle_bar":
            self.visible = not self.visible
            self.cfg.set("show_bar", self.visible)
            if self.visible:
                with self._lock:
                    devices = list(self.devices)
                self._apply(devices, self._last_light)
            else:
                self.bar.hide()
                self._bar_shown = False
            self._update_menu()
        elif action == "toggle_autostart":
            self.auto_start = not self.auto_start
            self.cfg.set("auto_start", self.auto_start)
            self.autostart_var.set(self.auto_start)
            if getattr(sys, "frozen", False) and not os.environ.get("BT_TRAY_NO_AUTOSTART"):
                import autostart

                autostart.set_enabled(self.auto_start)
            self._update_menu()
        elif action == "reset_position":
            self.bar.set_custom_position(None)
            self.cfg.set("position", None)
            self.bar.reposition(force=True)
        elif action == "open_settings":
            self.open_settings()
        elif action == "quit":
            self._shutdown()

    def hide_bar(self):
        self.visible = False
        self.cfg.set("show_bar", False)
        self.bar.hide()
        self._bar_shown = False
        self._update_menu()

    def toggle_autostart(self):
        self.actions.put("toggle_autostart")

    def reset_position(self):
        self.actions.put("reset_position")

    def _save_position(self, x, y):
        self.cfg.set("position", [int(x), int(y)])

    def open_logs(self):
        try:
            os.startfile(cfgmod.log_dir())
        except Exception:
            log.exception("打开日志文件夹失败")

    def quit(self):
        self.actions.put("quit")

    def _shutdown(self):
        log.info("退出程序")
        self.stop_evt.set()
        self.refresh_evt.set()
        try:
            self.bar.hide()
        except Exception:
            pass
        try:
            self.popups.close_all()
        except Exception:
            pass
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
        try:
            self.root.destroy()
        except Exception:
            pass


def _acquire_single_instance():
    kernel32 = ctypes.windll.kernel32
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    h = kernel32.CreateMutexW(None, False, MUTEX_NAME)
    if not h:
        return None
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        return None
    return h


def main():
    args = sys.argv[1:]
    if "--probe" in args:
        cfgmod.setup_logging()
        idx = args.index("--probe")
        out = args[idx + 1] if idx + 1 < len(args) else "probe.json"
        return _probe(out)

    cfgmod.setup_logging()
    log.info("===== 启动 %s v%s =====", version.APP_NAME, version.APP_VERSION)
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

    mutex = _acquire_single_instance()
    if mutex is None:
        log.info("已有实例在运行，退出")
        return 0

    cfg = cfgmod.Config()
    root = tk.Tk()
    root.withdraw()
    root.title("充满了吗")
    ctrl = Controller(root, cfg)

    def _report_exception(*args):
        log.error("Tk 未捕获异常: %s", args, exc_info=True)

    root.report_callback_exception = _report_exception
    try:
        ctrl.start()
    except Exception:
        log.exception("启动失败")
        return 1
    if "--settings" in args:
        root.after(400, ctrl.open_settings)
    try:
        root.mainloop()
    finally:
        log.info("主循环结束")
    return 0


if __name__ == "__main__":
    sys.exit(main())
