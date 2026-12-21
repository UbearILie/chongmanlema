"""图标绘制（Pillow）：设备类型图标、托盘动态图标、exe 图标。"""
import logging

from PIL import Image, ImageDraw

log = logging.getLogger(__name__)

PALETTES = {
    "dark": {
        "bg": "#202020",
        "border": "#3C3C3C",
        "fg": "#F3F4F6",
        "tooltip_bg": "#2B2B2B",
        "tooltip_border": "#4B4B4B",
        "high": "#4ADE80",
        "mid": "#FBBF24",
        "low": "#F87171",
        "unknown": "#9CA3AF",
        "charge": "#FBBF24",
    },
    "light": {
        "bg": "#F3F3F3",
        "border": "#D0D0D0",
        "fg": "#1F2937",
        "tooltip_bg": "#FFFFFF",
        "tooltip_border": "#C8C8C8",
        "high": "#15803D",
        "mid": "#B45309",
        "low": "#DC2626",
        "unknown": "#6B7280",
        "charge": "#D97706",
    },
}


def is_light_taskbar():
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as key:
            value, _ = winreg.QueryValueEx(key, "SystemUsesLightTheme")
            return bool(int(value))
    except Exception:
        return False


def palette(light=None):
    if light is None:
        light = is_light_taskbar()
    return PALETTES["light" if light else "dark"]


def level_color(pal, level):
    return pal.get(level, pal["unknown"])


# ---- 设备类型图标 ---------------------------------------------------------

_ICON_CACHE = {}


def _shapes(draw, kind, color, s):
    """在 0..100 坐标系中绘制，s 为缩放系数。"""
    w = max(2, int(round(7.5 * s)))
    if kind == "mouse":
        # 胶囊形机身
        draw.rounded_rectangle(
            [30 * s, 8 * s, 70 * s, 92 * s], radius=20 * s, outline=color, width=w
        )
        # 中间滚轮
        draw.rounded_rectangle(
            [45 * s, 24 * s, 55 * s, 46 * s], radius=5 * s, fill=color
        )
    elif kind == "keyboard":
        draw.rounded_rectangle(
            [8 * s, 26 * s, 92 * s, 74 * s], radius=10 * s, outline=color, width=w
        )
        # 两排按键 + 空格键
        for row_y in (38, 50):
            for col in range(4):
                x = (25 + col * 14) * s
                draw.rounded_rectangle(
                    [x, row_y * s, x + 8 * s, (row_y + 6) * s], radius=1.5 * s, fill=color
                )
        draw.rounded_rectangle(
            [34 * s, 62 * s, 66 * s, 68 * s], radius=1.5 * s, fill=color
        )
    elif kind == "headphone":
        # 头梁
        draw.arc(
            [16 * s, 8 * s, 84 * s, 78 * s], start=180, end=360, fill=color, width=w
        )
        draw.line([(16 * s, 43 * s), (16 * s, 52 * s)], fill=color, width=w)
        draw.line([(84 * s, 43 * s), (84 * s, 52 * s)], fill=color, width=w)
        # 左右耳罩
        draw.rounded_rectangle(
            [6 * s, 48 * s, 27 * s, 86 * s], radius=9 * s, fill=color
        )
        draw.rounded_rectangle(
            [73 * s, 48 * s, 94 * s, 86 * s], radius=9 * s, fill=color
        )
    else:
        # 通用蓝牙符号
        draw.line([(50 * s, 8 * s), (50 * s, 92 * s)], fill=color, width=w)
        draw.line(
            [(50 * s, 8 * s), (72 * s, 28 * s), (28 * s, 68 * s)],
            fill=color,
            width=w,
            joint="curve",
        )
        draw.line(
            [(50 * s, 92 * s), (72 * s, 72 * s), (28 * s, 32 * s)],
            fill=color,
            width=w,
            joint="curve",
        )


def draw_device_icon(kind, color, size):
    key = (kind, color, size)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    _shapes(draw, kind, color, big / 100.0)
    img = img.resize((size, size), Image.LANCZOS)
    _ICON_CACHE[key] = img
    return img


def draw_bolt(color, size):
    """充电闪电标记。"""
    key = ("bolt", color, size)
    cached = _ICON_CACHE.get(key)
    if cached is not None:
        return cached
    ss = 4
    big = size * ss
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = big / 100.0
    pts = [
        (60 * s, 4 * s),
        (20 * s, 56 * s),
        (45 * s, 56 * s),
        (36 * s, 96 * s),
        (80 * s, 42 * s),
        (54 * s, 42 * s),
        (70 * s, 4 * s),
    ]
    d.polygon(pts, fill=color)
    img = img.resize((size, size), Image.LANCZOS)
    _ICON_CACHE[key] = img
    return img


# ---- 托盘图标 -------------------------------------------------------------

def draw_tray_icon(level, pct, light=None):
    """64x64 电池图标：外框用前景色，内部按电量比例填充等级颜色。"""
    pal = palette(light)
    size = 64
    ss = 4
    s = size * ss
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = s / 64.0
    fg = pal["fg"]
    # 电池壳
    d.rounded_rectangle([6 * k, 17 * k, 50 * k, 47 * k], radius=6 * k, outline=fg, width=int(4.5 * k))
    # 正极帽
    d.rounded_rectangle([50 * k, 25 * k, 59 * k, 39 * k], radius=2.5 * k, fill=fg)
    color = level_color(pal, level)
    inner_l, inner_r = 12 * k, 44 * k
    inner_t, inner_b = 23 * k, 41 * k
    if pct is None:
        # 无电量数据：画一条灰色短横
        d.rounded_rectangle(
            [21 * k, 29 * k, 35 * k, 35 * k], radius=2 * k, fill=color
        )
    else:
        pct = max(0, min(100, int(pct)))
        fill_w = max(4 * k, (inner_r - inner_l) * pct / 100.0)
        d.rounded_rectangle(
            [inner_l, inner_t, inner_l + fill_w, inner_b], radius=2 * k, fill=color
        )
    return img.resize((size, size), Image.LANCZOS)


def draw_app_icon_image(size=256):
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # 圆角深色底
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill="#1F2937")
    k = s / 64.0
    # 电池壳（白色）
    d.rounded_rectangle([10 * k, 18 * k, 46 * k, 46 * k], radius=5 * k, outline="#FFFFFF", width=int(4 * k))
    d.rounded_rectangle([46 * k, 25 * k, 55 * k, 39 * k], radius=2.5 * k, fill="#FFFFFF")
    # 内部绿色电量
    d.rounded_rectangle([16 * k, 24 * k, 40 * k, 40 * k], radius=2 * k, fill="#4ADE80")
    return img


def save_app_ico(path):
    img = draw_app_icon_image(256)
    img.save(path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
