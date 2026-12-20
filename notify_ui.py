"""低电量提醒弹窗：Windows 风格的右下角卡片通知。

说明：本机 Windows 系统通知总开关处于关闭状态（ToastEnabled=0），原生托盘通知不会显示，
因此使用自带的无边框弹窗卡片（置顶、不抢焦点、12 秒自动消失、点击关闭、多条自动堆叠）。
"""
import ctypes
import logging
import tkinter as tk
import tkinter.font as tkfont

from PIL import ImageTk

import icons
import monitor
import overlay

log = logging.getLogger(__name__)

AUTO_CLOSE_MS = 12000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
user32 = ctypes.windll.user32


def _popup_colors(pal, light):
    if light:
        return {"card_bg": "#FFFFFF", "title": "#111827", "body": "#4B5563", "close": "#6B7280"}
    return {"card_bg": "#2B2B2B", "title": "#F3F4F6", "body": "#D1D5DB", "close": "#9CA3AF"}


class AlertPopup:
    def __init__(self, manager, key, icon_kind, icon_color, heading, body, pal, light):
        self.manager = manager
        self.key = key
        self.closed = False
        self._job = None
        s = manager.scale
        col = _popup_colors(pal, light)
        self.root = manager.root
        self.top = tk.Toplevel(self.root)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        self.top.configure(bg=pal["border"])
        self._fonts = (
            tkfont.Font(family="Microsoft YaHei UI", size=-int(round(15 * s)), weight="bold"),
            tkfont.Font(family="Microsoft YaHei UI", size=-int(round(13 * s))),
            tkfont.Font(family="Microsoft YaHei UI", size=-int(round(15 * s)), weight="bold"),
        )
        self.width = int(round(380 * s))
        self.frame = tk.Frame(self.top, bg=col["card_bg"])
        self.frame.pack(padx=1, pady=1, fill="both", expand=True)
        inner = tk.Frame(self.frame, bg=col["card_bg"], padx=int(round(14 * s)), pady=int(round(12 * s)))
        inner.pack(fill="both", expand=True)
        inner.columnconfigure(1, weight=1)

        icon_sz = int(round(28 * s))
        img = icons.draw_device_icon(icon_kind, icon_color, icon_sz)
        photo = ImageTk.PhotoImage(img)
        self._photo = photo
        self.icon_lbl = tk.Label(inner, image=photo, bg=col["card_bg"])
        self.icon_lbl.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, int(round(10 * s))))

        self.heading_lbl = tk.Label(
            inner,
            text=heading,
            bg=col["card_bg"],
            fg=col["title"],
            font=self._fonts[0],
            anchor="w",
            justify="left",
        )
        self.heading_lbl.grid(row=0, column=1, sticky="ew")
        self.close_lbl = tk.Label(
            inner,
            text="✕",
            bg=col["card_bg"],
            fg=col["close"],
            font=self._fonts[2],
            cursor="hand2",
            padx=int(round(4 * s)),
        )
        self.close_lbl.grid(row=0, column=2, sticky="ne")
        self.body_lbl = tk.Label(
            inner,
            text=body,
            bg=col["card_bg"],
            fg=col["body"],
            font=self._fonts[1],
            anchor="w",
            justify="left",
            wraplength=self.width - icon_sz - int(round(64 * s)),
        )
        self.body_lbl.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(int(round(4 * s)), 0))

        for w in (self.top, self.frame, inner, self.icon_lbl, self.heading_lbl, self.body_lbl, self.close_lbl):
            w.bind("<Button-1>", self._on_click, add="+")
        self.top.update_idletasks()
        # 用实际请求尺寸做右对齐，避免预留宽度和真实窗口宽度不一致
        self.width = self.top.winfo_reqwidth()
        self.height = self.top.winfo_reqheight()
        try:
            hwnd = self.top.winfo_id()
            parent = user32.GetParent(hwnd)
            hwnd = parent or hwnd
            style = user32.GetWindowLongW(hwnd, -20)
            user32.SetWindowLongW(hwnd, -20, style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)
        except Exception:
            pass
        self.top.deiconify()
        try:
            hwnd = self.top.winfo_id()
            parent = user32.GetParent(hwnd)
            user32.ShowWindow(parent or hwnd, SW_SHOWNOACTIVATE)
        except Exception:
            pass
        self._job = self.root.after(AUTO_CLOSE_MS, self.close)

    def _on_click(self, event=None):
        self.close()

    def move(self, x, y):
        if not self.closed:
            try:
                self.top.geometry(f"+{int(x)}+{int(y)}")
                self.top.attributes("-topmost", True)
            except Exception:
                pass

    def close(self):
        if self.closed:
            return
        self.closed = True
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except Exception:
                pass
            self._job = None
        try:
            self.top.destroy()
        except Exception:
            pass
        self.manager._remove(self)


class PopupManager:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self.popups = []
        self.scale = overlay.system_scale()

    def _anchor(self):
        """返回 (右边 x, 底边 y)：右对齐到电量条所在显示器的托盘区域，放在电量条正上方。"""
        bar = self.controller.bar
        try:
            s = bar.scale
            bar.top.update_idletasks()
            if bar.visible and bar.top.winfo_viewable():
                bx, by = bar.top.winfo_x(), bar.top.winfo_y()
                bw, bh = bar.top.winfo_width(), bar.top.winfo_height()
                pt = overlay.POINT(bx + bw // 2, by + bh // 2)
                hmon = user32.MonitorFromPoint(pt, 2)
                mi = overlay.MONITORINFO()
                mi.cbSize = ctypes.sizeof(overlay.MONITORINFO)
                if hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                    work = mi.rcWork
                    right = work.right - int(round(10 * s))
                    bottom = min(work.bottom - int(round(10 * s)), by - int(round(8 * s)))
                    return right, bottom
            work, _ = bar._work_area()
            right = work.right - int(round(10 * s))
            bottom = work.bottom - int(round(10 * s))
            return right, bottom
        except Exception:
            return 1910, 1140

    def _reflow(self):
        right, bottom = self._anchor()
        gap = int(round(8 * self.scale))
        for popup in reversed(self.popups):
            x = right - popup.width
            y = bottom - popup.height
            popup.move(x, y)
            bottom = y - gap

    def _remove(self, popup):
        if popup in self.popups:
            self.popups.remove(popup)
        if self.popups:
            self._reflow()

    def _show(self, key, icon_kind, icon_color, heading, body):
        # 同一设备已有弹窗则先关掉旧的，避免重复堆叠
        for p in list(self.popups):
            if p.key == key:
                p.closed = True
                try:
                    if p._job is not None:
                        self.root.after_cancel(p._job)
                except Exception:
                    pass
                try:
                    p.top.destroy()
                except Exception:
                    pass
                self.popups.remove(p)
        try:
            light = icons.is_light_taskbar()
            pal = icons.palette(light)
            popup = AlertPopup(self, key, icon_kind, icon_color, heading, body, pal, light)
            self.popups.append(popup)
            self._reflow()
            log.info("弹窗提醒: %s | %s", heading, body)
        except Exception:
            log.exception("显示弹窗提醒失败")

    def show_alert(self, event):
        dtype = event.get("type", "other")
        kind = dtype if dtype in monitor.TYPE_LABELS else "other"
        type_label = monitor.TYPE_LABELS.get(dtype, "蓝牙设备")
        name = event.get("name", "")
        heading = f"{type_label} {name} 电量不足".strip()
        body = (
            f"当前电量 {event.get('battery')}%，已低于 {event.get('threshold')}% 提醒线，记得充电。"
        )
        try:
            thresholds = self.controller.cfg.get("thresholds") or {}
            level = monitor.level_of(event.get("battery"), thresholds)
        except Exception:
            level = "low"
        pal = icons.palette(icons.is_light_taskbar())
        # 提醒卡片统一用暖色图标：真正低电（红）或一般提醒（橙），避免出现“电量不足却绿色”的违和感
        color = icons.level_color(pal, "low" if level == "low" else "mid")
        self._show(f"alert:{name}", kind, color, heading, body)

    def show_test(self):
        pal = icons.palette(icons.is_light_taskbar())
        color = icons.level_color(pal, "mid")
        self._show(
            "test",
            "other",
            color,
            "充满了吗 · 测试通知",
            "以后设备电量低于警戒值时会这样提醒你：右下角弹出卡片，12 秒后自动消失，点一下即可关闭。",
        )

    def close_all(self):
        for p in list(self.popups):
            p.closed = True
            if p._job is not None:
                try:
                    self.root.after_cancel(p._job)
                except Exception:
                    pass
            try:
                p.top.destroy()
            except Exception:
                pass
        self.popups.clear()
