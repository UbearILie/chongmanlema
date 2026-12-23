"""任务栏右侧的悬浮电量条（tkinter 无边框窗口）。"""
import ctypes
import ctypes.wintypes as wt
import logging
import tkinter as tk
import tkinter.font as tkfont

from PIL import ImageTk

import icons
import monitor

log = logging.getLogger(__name__)

GWL_EXSTYLE = -20
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
MONITOR_DEFAULTTONEAREST = 2
MONITOR_DEFAULTTOPRIMARY = 1

user32 = ctypes.windll.user32


class RECT(ctypes.Structure):
    _fields_ = [("left", wt.LONG), ("top", wt.LONG), ("right", wt.LONG), ("bottom", wt.LONG)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wt.LONG), ("y", wt.LONG)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wt.DWORD),
        ("szDevice", wt.WCHAR * 32),
    ]


MONITORINFOF_PRIMARY = 0x1


def list_monitors():
    """按从左到右顺序返回显示器列表。"""
    found = []
    proc_type = ctypes.WINFUNCTYPE(wt.BOOL, wt.HANDLE, wt.HDC, ctypes.POINTER(RECT), wt.LPARAM)

    def _cb(hmon, hdc, lprc, lparam):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            found.append(
                {
                    "device": mi.szDevice,
                    "primary": bool(mi.dwFlags & MONITORINFOF_PRIMARY),
                    "monitor": (mi.rcMonitor.left, mi.rcMonitor.top, mi.rcMonitor.right, mi.rcMonitor.bottom),
                    "work": (mi.rcWork.left, mi.rcWork.top, mi.rcWork.right, mi.rcWork.bottom),
                }
            )
        return 1

    try:
        user32.EnumDisplayMonitors(0, None, proc_type(_cb), 0)
    except Exception:
        log.exception("枚举显示器失败")
    found.sort(key=lambda m: (m["monitor"][0], m["monitor"][1]))
    for i, m in enumerate(found, 1):
        m["label"] = f"显示器 {i}" + ("（主显示器）" if m["primary"] else "")
    return found


def system_scale():
    try:
        dpi = user32.GetDpiForSystem()
        if dpi:
            return dpi / 96.0
    except Exception:
        pass
    try:
        dc = user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(dc, 88)  # LOGPIXELSX
        user32.ReleaseDC(0, dc)
        if dpi:
            return dpi / 96.0
    except Exception:
        pass
    return 1.0


def _get_hwnd(top):
    try:
        child = top.winfo_id()
        parent = user32.GetParent(child)
        return parent or child
    except Exception:
        return top.winfo_id()


class BatteryBar:
    HEIGHT_LOGICAL = 34
    ICON_LOGICAL = 20
    FONT_LOGICAL = 15

    def __init__(self, root, callbacks, scale=None):
        self.root = root
        self.cb = callbacks
        self.scale = scale or system_scale()
        self.hwnd = None
        self.visible = False
        self.custom_pos = None
        self.monitor_device = None
        self._drag = None
        self._moved = False
        self._images = []
        self._font = None
        self._empty_font = None
        self._tooltip = None
        self._tip_job = None
        self._tip_text = ""
        self._device_texts = []
        self._last_default_pos = None
        self._pos_job = None
        self._menu = None

        self.top = tk.Toplevel(root)
        self.top.withdraw()
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        self.top.configure(bg="#202020")
        self.frame = tk.Frame(self.top, bd=0, highlightthickness=0)
        self.frame.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(self.frame, highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        self.top.update_idletasks()
        self.hwnd = _get_hwnd(self.top)
        self._apply_styles()
        self._bind_events()

    def _apply_styles(self):
        try:
            style = user32.GetWindowLongW(self.hwnd, GWL_EXSTYLE)
            user32.SetWindowLongW(
                self.hwnd, GWL_EXSTYLE, style | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
            )
        except Exception:
            log.exception("设置窗口样式失败")

    def _bind_events(self):
        c = self.canvas
        c.bind("<ButtonPress-1>", self._on_press)
        c.bind("<B1-Motion>", self._on_drag)
        c.bind("<ButtonRelease-1>", self._on_release)
        c.bind("<Double-Button-1>", self._on_double)
        c.bind("<Button-3>", self._on_right)
        for w in (self.top, self.canvas):
            w.bind("<Enter>", self._on_enter, add="+")
            w.bind("<Leave>", self._on_leave, add="+")

    # ---- 位置 ----

    def set_monitor(self, device):
        self.monitor_device = device or None

    def _work_area(self):
        try:
            mons = list_monitors()
            chosen = None
            if self.monitor_device:
                for m in mons:
                    if m["device"].upper() == self.monitor_device.upper():
                        chosen = m
                        break
            if chosen is None:
                for m in mons:
                    if m["primary"]:
                        chosen = m
                        break
            if chosen is None and mons:
                chosen = mons[0]
            if chosen is not None:
                w = chosen["work"]
                mo = chosen["monitor"]
                return RECT(w[0], w[1], w[2], w[3]), RECT(mo[0], mo[1], mo[2], mo[3])
        except Exception:
            log.exception("获取工作区失败")
        sw = user32.GetSystemMetrics(0)
        sh = user32.GetSystemMetrics(1)
        return RECT(0, 0, sw, sh), RECT(0, 0, sw, sh)

    def _default_position(self, width, height):
        work, monitor = self._work_area()
        mx = int(round(8 * self.scale))
        my = int(round(2 * self.scale))
        x = work.right - width - mx
        y = work.bottom - height - my
        # 若工作区不包含任务栏（如任务栏自动隐藏，或任务栏在别的屏幕），至少不要跑到屏幕外
        x = max(monitor.left, x)
        y = max(monitor.top, y)
        self._last_default_pos = (x, y)
        return x, y

    def set_custom_position(self, pos):
        self.custom_pos = pos

    def reposition(self, force=False):
        if not self.visible:
            return
        self.top.update_idletasks()
        width = self.top.winfo_width()
        height = self.top.winfo_height()
        if self.custom_pos:
            x, y = int(self.custom_pos[0]), int(self.custom_pos[1])
        else:
            x, y = self._default_position(width, height)
            if not force and self._last_default_pos == (x, y) and self.top.winfo_x() == x and self.top.winfo_y() == y:
                return
        self.top.geometry(f"+{x}+{y}")
        try:
            self.top.attributes("-topmost", True)
        except Exception:
            pass

    def _keep_position(self):
        if self.visible:
            try:
                self.top.update_idletasks()
                if not self.custom_pos:
                    w = self.top.winfo_width()
                    h = self.top.winfo_height()
                    x, y = self._default_position(w, h)
                    if self.top.winfo_x() != x or self.top.winfo_y() != y:
                        self.top.geometry(f"+{x}+{y}")
                self.top.attributes("-topmost", True)
            except Exception:
                log.exception("调整悬浮条位置失败")
        self._pos_job = self.root.after(2000, self._keep_position)

    # ---- 渲染 ----

    def render(self, devices, pal, light):
        self.pal = pal
        self._hide_tooltip()
        c = self.canvas
        c.delete("all")
        self._images = []
        s = self.scale
        h = int(round(self.HEIGHT_LOGICAL * s))
        pad_x = int(round(10 * s))
        gap = int(round(13 * s))
        item_gap = int(round(4 * s))
        icon_sz = int(round(self.ICON_LOGICAL * s))
        bolt_sz = int(round(11 * s))
        bolt_gap = int(round(2 * s))
        if self._font is None:
            try:
                self._font = tkfont.Font(family="Segoe UI", size=-int(round(self.FONT_LOGICAL * s)), weight="bold")
                self._empty_font = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(13 * s)))
            except Exception:
                self._font = ("Segoe UI", -int(round(self.FONT_LOGICAL * s)), "bold")
                self._empty_font = ("Microsoft YaHei UI", -int(round(13 * s)))
        self.top.configure(bg=pal["border"])
        self.frame.configure(bg=pal["border"])
        c.configure(bg=pal["bg"])

        x = pad_x
        lines = []
        if not devices:
            text = "未连接蓝牙外设"
            c.create_text(x, h // 2, text=text, fill=pal["unknown"], font=self._empty_font, anchor="w")
            x += self._empty_font.measure(text)
            self._device_texts = []
        else:
            for dev in devices:
                color = icons.level_color(pal, dev["level"])
                kind = dev["type"] if dev["type"] in monitor.TYPE_LABELS else "other"
                img = icons.draw_device_icon(kind, color, icon_sz)
                photo = ImageTk.PhotoImage(img)
                self._images.append(photo)
                c.create_image(x, h // 2, image=photo, anchor="w")
                x += icon_sz + item_gap
                charge_state = dev.get("charge_state")
                is_charging = charge_state in ("charging", "charging_inferred")
                if is_charging:
                    bolt = icons.draw_bolt(pal["charge"], bolt_sz)
                    bolt_photo = ImageTk.PhotoImage(bolt)
                    self._images.append(bolt_photo)
                    c.create_image(x, h // 2, image=bolt_photo, anchor="w")
                    x += bolt_sz + bolt_gap
                label = f'{dev["battery"]}%' if dev["battery"] is not None else "--"
                c.create_text(x, h // 2, text=label, fill=color, font=self._font, anchor="w")
                x += self._font.measure(label) + gap
                type_label = monitor.TYPE_LABELS.get(dev["type"], "蓝牙设备")
                if charge_state == "charging":
                    suffix = " · 充电中"
                elif charge_state == "charging_inferred":
                    suffix = " · 充电中（推断）"
                else:
                    suffix = ""
                lines.append(f'{type_label}  {dev["name"]}   {label}{suffix}')
            x -= gap
        width = x + pad_x
        c.configure(width=width, height=h)
        self.frame.configure(width=width + 2, height=h + 2)

        # tooltip 文本
        if devices:
            self._tip_text = "\n".join(lines)
        else:
            self._tip_text = "未连接蓝牙外设"

        if self.visible:
            self.reposition(force=True)

    # ---- 显示/隐藏 ----

    def show(self):
        self.visible = True
        self.top.deiconify()
        try:
            user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
        except Exception:
            pass
        self.reposition(force=True)
        if self._pos_job is None:
            self._pos_job = self.root.after(2000, self._keep_position)

    def hide(self):
        self.visible = False
        self._hide_tooltip()
        try:
            self.top.withdraw()
        except Exception:
            pass

    # ---- 鼠标交互 ----

    def _on_press(self, event):
        self._hide_tooltip()
        self._drag = (event.x_root, event.y_root, self.top.winfo_x(), self.top.winfo_y())
        self._moved = False

    def _on_drag(self, event):
        if not self._drag:
            return
        sx, sy, wx, wy = self._drag
        dx, dy = event.x_root - sx, event.y_root - sy
        if not self._moved and abs(dx) < 4 and abs(dy) < 4:
            return
        self._moved = True
        self.top.geometry(f"+{wx + dx}+{wy + dy}")

    def _on_release(self, event):
        if self._moved:
            x, y = self.top.winfo_x(), self.top.winfo_y()
            self.custom_pos = (x, y)
            try:
                self.cb.get("on_position")(x, y)
            except Exception:
                log.exception("保存位置失败")
        self._drag = None
        self._moved = False

    def _on_double(self, event):
        try:
            self.cb.get("refresh")()
        except Exception:
            log.exception("刷新失败")

    def _on_right(self, event):
        self._hide_tooltip()
        if self._tip_job is not None:
            try:
                self.root.after_cancel(self._tip_job)
            except Exception:
                pass
            self._tip_job = None
        self._show_menu(event.x_root, event.y_root)

    def _show_menu(self, x, y):
        try:
            if self._menu is not None:
                self._menu.destroy()
            m = tk.Menu(self.top, tearoff=0)
            m.add_command(label="立即刷新", command=self.cb.get("refresh"))
            m.add_command(label="电量提醒设置…", command=self.cb.get("open_settings"))
            m.add_command(label="隐藏电量条", command=self.cb.get("hide_bar"))
            m.add_checkbutton(
                label="开机自启动",
                command=self.cb.get("toggle_autostart"),
                variable=self.cb.get("autostart_var"),
            )
            if self.custom_pos:
                m.add_command(label="恢复默认位置", command=self.cb.get("reset_position"))
            m.add_separator()
            m.add_command(label="打开日志文件夹", command=self.cb.get("open_logs"))
            m.add_command(label="退出", command=self.cb.get("quit"))
            self._menu = m
            m.tk_popup(x, y)
        except Exception:
            log.exception("弹出菜单失败")

    # ---- 悬停提示 ----

    def _on_enter(self, event=None):
        if self._tip_job is None:
            self._tip_job = self.root.after(600, self._show_tooltip)

    def _on_leave(self, event=None):
        if self._tip_job is not None:
            self.root.after_cancel(self._tip_job)
            self._tip_job = None
        self._hide_tooltip()

    def _show_tooltip(self):
        self._tip_job = None
        try:
            if not self._tip_text:
                return
            if self._tooltip is not None:
                self._tooltip.destroy()
            pal = self.pal
            tip = tk.Toplevel(self.root)
            tip.overrideredirect(True)
            tip.attributes("-topmost", True)
            tip.configure(bg=pal["tooltip_border"])
            lbl = tk.Label(
                tip,
                text=self._tip_text,
                justify="left",
                bg=pal["tooltip_bg"],
                fg=pal["fg"],
                font=("Microsoft YaHei UI", -int(round(13 * self.scale))),
                padx=int(round(10 * self.scale)),
                pady=int(round(7 * self.scale)),
            )
            lbl.pack(padx=1, pady=1)
            tip.update_idletasks()
            w, h = tip.winfo_reqwidth(), tip.winfo_reqheight()
            bx, by = self.top.winfo_x(), self.top.winfo_y()
            bw = self.top.winfo_width()
            x = bx + bw - w
            y = by - h - int(round(6 * self.scale))
            if x < 0:
                x = 0
            if y < 0:
                y = by + self.top.winfo_height() + int(round(6 * self.scale))
            tip.geometry(f"+{x}+{y}")
            self._tooltip = tip
        except Exception:
            log.exception("显示悬停提示失败")

    def _hide_tooltip(self):
        if self._tooltip is not None:
            try:
                self._tooltip.destroy()
            except Exception:
                pass
            self._tooltip = None
