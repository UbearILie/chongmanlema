"""低电量提醒设置窗口。"""
import logging
import tkinter as tk
import tkinter.font as tkfont

from PIL import ImageTk

import alerts
import icons
import monitor
import overlay
import version

log = logging.getLogger(__name__)


def _ui_colors(pal, light):
    if light:
        return {
            "field_bg": "#FFFFFF",
            "field_fg": "#111827",
            "btn_bg": "#E5E7EB",
            "btn_active": "#D1D5DB",
            "muted": "#6B7280",
            "err": "#DC2626",
        }
    return {
        "field_bg": "#2D2D2D",
        "field_fg": "#F3F4F6",
        "btn_bg": "#3A3A3A",
        "btn_active": "#4A4A4A",
        "muted": "#9CA3AF",
        "err": "#F87171",
    }


class SettingsDialog(tk.Toplevel):
    def __init__(self, root, controller):
        super().__init__(root)
        self.controller = controller
        self.scale = overlay.system_scale()
        s = self.scale
        light = icons.is_light_taskbar()
        pal = icons.palette(light)
        col = _ui_colors(pal, light)
        self.col = col
        self._images = []
        self.title("充满了吗 - 电量提醒设置")
        self.configure(bg=pal["bg"])
        self.resizable(False, False)
        try:
            app_img = icons.draw_app_icon_image(64).resize((32, 32))
            self._app_photo = ImageTk.PhotoImage(app_img)
            self.iconphoto(True, self._app_photo)
        except Exception:
            pass
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass

        font_base = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(14 * s)))
        font_title = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(17 * s)), weight="bold")
        font_name = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(14 * s)), weight="bold")
        font_small = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(12 * s)))
        font_btn = tkfont.Font(family="Microsoft YaHei UI", size=-int(round(13 * s)))
        self._fonts = (font_base, font_title, font_name, font_small, font_btn)

        body = tk.Frame(self, bg=pal["bg"], padx=int(round(18 * s)), pady=int(round(14 * s)))
        body.pack(fill="both", expand=True)

        header = tk.Frame(body, bg=pal["bg"])
        header.pack(fill="x")
        tk.Label(
            header,
            text="电量提醒设置",
            bg=pal["bg"],
            fg=pal["fg"],
            font=font_title,
            anchor="w",
        ).pack(side="left")
        tk.Label(
            header,
            text=f"v{version.APP_VERSION}",
            bg=pal["bg"],
            fg=col["muted"],
            font=font_small,
            anchor="e",
        ).pack(side="right", pady=(int(round(3 * s)), 0))
        tk.Label(
            body,
            text="为每台设备设置警戒值，可填多个数字，用逗号分隔（例如 40, 25, 10）。\n"
            "电量低于任一警戒值时会弹出右下角提醒卡片；同一档只提醒一次，电量回升后重新生效。\n"
            "留空表示使用默认三档：低于 20%、10%、5% 时提醒。",
            justify="left",
            bg=pal["bg"],
            fg=col["muted"],
            font=font_small,
            anchor="w",
            wraplength=int(round(540 * s)),
        ).pack(fill="x", pady=(int(round(4 * s)), int(round(10 * s))))

        list_frame = tk.Frame(body, bg=pal["bg"])
        list_frame.pack(fill="x")

        # 表头
        head = tk.Frame(list_frame, bg=pal["bg"])
        head.pack(fill="x", pady=(0, int(round(2 * s))))
        tk.Label(head, text="设备", bg=pal["bg"], fg=col["muted"], font=font_small, anchor="w").pack(
            side="left", padx=(int(round(30 * s)), 0)
        )
        tk.Label(head, text="警戒值（%）：留空 = 默认 20/10/5", bg=pal["bg"], fg=col["muted"], font=font_small, anchor="e").pack(
            side="right"
        )

        self.rows = []
        connected = controller.snapshot_devices()
        custom = controller.cfg.get("alert_thresholds") or {}
        connected_names = {d["name"] for d in connected}
        for dev in connected:
            vals = alerts.normalize_thresholds(custom.get(dev["name"]))
            self._add_row(list_frame, pal, dev, vals, connected=True)
        for name in sorted(custom.keys()):
            if name in connected_names:
                continue
            vals = alerts.normalize_thresholds(custom.get(name))
            dev = {
                "name": name,
                "type": monitor.classify_device(name),
                "battery": None,
                "level": "unknown",
            }
            self._add_row(list_frame, pal, dev, vals, connected=False)
        if not self.rows:
            tk.Label(
                list_frame,
                text="当前没有已连接的蓝牙设备，也没有已保存的自定义警戒值。\n连接设备后再打开此窗口即可设置。",
                justify="left",
                bg=pal["bg"],
                fg=col["muted"],
                font=font_base,
                anchor="w",
                padx=int(round(4 * s)),
                pady=int(round(10 * s)),
            ).pack(fill="x")

        self.error_var = tk.StringVar(value="")
        tk.Label(
            body,
            textvariable=self.error_var,
            bg=pal["bg"],
            fg=col["err"],
            font=font_small,
            anchor="w",
            wraplength=int(round(540 * s)),
        ).pack(fill="x", pady=(int(round(8 * s)), 0))

        btns = tk.Frame(body, bg=pal["bg"])
        btns.pack(fill="x", pady=(int(round(10 * s)), 0))
        self._make_button(btns, "发送测试通知", self._test_notify, pal, col, font_btn).pack(side="left")
        self._make_button(btns, "保存", self._save, pal, col, font_btn, primary=True).pack(side="right")
        self._make_button(btns, "取消", self.destroy, pal, col, font_btn).pack(
            side="right", padx=(0, int(round(8 * s)))
        )

        self.bind("<Escape>", lambda e: self.destroy())
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.update_idletasks()
        self._center()
        self.lift()
        self.focus_force()
        self.after(400, self._drop_topmost)
        if self.rows:
            self.after(50, self.rows[0]["entry"].focus_set)

    def _drop_topmost(self):
        try:
            self.attributes("-topmost", False)
        except Exception:
            pass

    def _center(self):
        try:
            mons = overlay.list_monitors()
            work = None
            for m in mons:
                if m["primary"]:
                    work = m["work"]
                    break
            if work is None and mons:
                work = mons[0]["work"]
            w, h = self.winfo_reqwidth(), self.winfo_reqheight()
            if work:
                x = work[0] + max(0, (work[2] - work[0] - w) // 2)
                y = work[1] + max(0, (work[3] - work[1] - h) // 3)
            else:
                x, y = 200, 150
            self.geometry(f"+{int(x)}+{int(y)}")
        except Exception:
            log.exception("设置窗口居中失败")

    def _make_button(self, parent, text, command, pal, col, font, primary=False):
        bg = "#2563EB" if primary else col["btn_bg"]
        fg = "#FFFFFF" if primary else pal["fg"]
        active = "#1D4ED8" if primary else col["btn_active"]
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=font,
            bg=bg,
            fg=fg,
            activebackground=active,
            activeforeground=fg,
            relief="flat",
            bd=0,
            padx=int(round(14 * self.scale)),
            pady=int(round(6 * self.scale)),
            cursor="hand2",
        )
        return btn

    def _add_row(self, parent, pal, dev, vals, connected):
        s = self.scale
        col = self.col
        frame = tk.Frame(parent, bg=pal["bg"], pady=int(round(4 * s)))
        frame.pack(fill="x")
        color = icons.level_color(pal, dev.get("level", "unknown")) if connected else pal["unknown"]
        kind = dev.get("type") if dev.get("type") in monitor.TYPE_LABELS else "other"
        img = icons.draw_device_icon(kind, color, int(round(20 * s)))
        photo = ImageTk.PhotoImage(img)
        self._images.append(photo)
        tk.Label(frame, image=photo, bg=pal["bg"]).grid(row=0, column=0, padx=(0, int(round(6 * s))))
        name_lbl = tk.Label(frame, text=dev["name"], bg=pal["bg"], fg=pal["fg"], font=self._fonts[2], anchor="w")
        name_lbl.grid(row=0, column=1, sticky="w")
        if connected:
            battery = dev.get("battery")
            status = f"已连接 · {battery}%" if battery is not None else "已连接 · 电量未知"
        else:
            status = "未连接"
        status_lbl = tk.Label(
            frame, text=status, bg=pal["bg"], fg=col["muted"], font=self._fonts[3], anchor="w"
        )
        status_lbl.grid(row=0, column=2, sticky="w", padx=(int(round(8 * s)), int(round(14 * s))))

        entry = tk.Entry(
            frame,
            width=16,
            font=self._fonts[0],
            bg=col["field_bg"],
            fg=col["field_fg"],
            insertbackground=col["field_fg"],
            relief="solid",
            bd=1,
            highlightthickness=1,
            highlightbackground=pal["border"],
            highlightcolor="#2563EB",
            justify="center",
        )
        entry.insert(0, ", ".join(str(v) for v in vals) if vals else "")
        entry.grid(row=0, column=3, ipady=int(round(3 * s)))
        tk.Label(frame, text="%", bg=pal["bg"], fg=pal["fg"], font=self._fonts[0]).grid(
            row=0, column=4, padx=(int(round(4 * s)), 0)
        )
        frame.columnconfigure(1, weight=1)
        self.rows.append({"name": dev["name"], "entry": entry})

    def _test_notify(self):
        try:
            self.controller.send_test_notification()
        except Exception:
            log.exception("发送测试通知失败")

    def _save(self):
        new_map = {}
        errors = []
        for row in self.rows:
            vals, err = alerts.parse_threshold_text(row["entry"].get())
            if err:
                errors.append(f"「{row['name']}」{err}")
                continue
            if vals:
                new_map[row["name"]] = vals
        if errors:
            self.error_var.set("请修正：" + "；".join(errors))
            return
        self.controller.save_alert_thresholds(new_map)
        self.destroy()


def open_settings(root, controller):
    existing = getattr(controller, "settings_dialog", None)
    if existing is not None:
        try:
            if existing.winfo_exists():
                existing.lift()
                existing.focus_force()
                return existing
        except Exception:
            pass
    dlg = SettingsDialog(root, controller)
    controller.settings_dialog = dlg
    return dlg
