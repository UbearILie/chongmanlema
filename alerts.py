"""低电量提醒逻辑。

规则：
- 每台设备可自定义多个警戒值（如 40,25,10）；未设置或留空的设备使用默认 [20, 10, 5]。
- 电量严格低于警戒值（battery < threshold）即触发。
- 同一警戒值只提醒一次，电量回升到 >= 该值（充电）后重新生效。
- 一次刷新里跨越多个警戒值（如 25% → 8%）只弹一条提醒，取触发的最低阈值（最紧急的一档）。
- 程序启动 / 设备首次出现时若电量已低于警戒线，补发一次提醒。
"""
import re

DEFAULT_THRESHOLDS = (20, 10, 5)

_SPLIT_RE = re.compile(r"[,，\s、;；]+")


def normalize_thresholds(values):
    """把任意输入规整为升序去重的整数列表（1-99）。"""
    result = []
    if values is None:
        return result
    if isinstance(values, (int, float)):
        values = [values]
    for v in values:
        try:
            n = int(v)
        except Exception:
            continue
        if 1 <= n <= 99 and n not in result:
            result.append(n)
    result.sort()
    return result


def parse_threshold_text(text):
    """解析设置窗口输入，如 '40, 25，10' → ([40, 25, 10], None) 或 ([], 错误信息)。"""
    text = (text or "").strip()
    if not text:
        return [], None
    tokens = [t for t in _SPLIT_RE.split(text) if t != ""]
    values = []
    for tok in tokens:
        if not re.fullmatch(r"\d{1,3}", tok):
            return [], f"「{tok}」不是有效的数字"
        n = int(tok)
        if not (1 <= n <= 99):
            return [], f"{n} 超出范围（需为 1-99）"
        if n not in values:
            values.append(n)
    values.sort(reverse=True)
    return values, None


def thresholds_for(name, custom_map):
    """设备当前生效的警戒值列表（升序）。"""
    custom = normalize_thresholds((custom_map or {}).get(name))
    return custom if custom else list(DEFAULT_THRESHOLDS)


class AlertTracker:
    def __init__(self):
        self._notified = {}       # 设备名 -> 已提醒过的阈值集合
        self._last_config = {}    # 设备名 -> 上次生效的阈值元组

    def reset(self):
        self._notified.clear()
        self._last_config.clear()

    def evaluate(self, devices, custom_map):
        """输入本轮设备列表，返回需要弹出的提醒事件列表。"""
        events = []
        for dev in devices:
            name = dev.get("name") or ""
            battery = dev.get("battery")
            if not name or battery is None:
                continue
            thresholds = thresholds_for(name, custom_map)
            key = tuple(thresholds)
            if self._last_config.get(name) != key:
                # 警戒值配置变了，按新配置重新评估
                self._last_config[name] = key
                self._notified.pop(name, None)
            notified = self._notified.setdefault(name, set())
            # 电量回升后重新武装对应的警戒值
            for t in list(notified):
                if battery >= t:
                    notified.discard(t)
            crossed_new = [t for t in thresholds if battery < t and t not in notified]
            if not crossed_new:
                continue
            # 同一轮跨越多个阈值时只发最紧急的一条（最低阈值），并把跨过的都标记为已提醒
            threshold = min(crossed_new)
            notified.update(crossed_new)
            events.append(
                {
                    "name": name,
                    "battery": int(battery),
                    "threshold": int(threshold),
                    "type": dev.get("type", "other"),
                }
            )
        return events


def format_notification(event):
    """生成通知标题与正文。"""
    title = "充满了吗 · 电量不足"
    dtype = event.get("type", "other")
    from monitor import TYPE_LABELS

    type_label = TYPE_LABELS.get(dtype, "蓝牙设备")
    text = (
        f"「{type_label} {event['name']}」当前电量 {event['battery']}%，"
        f"已低于 {event['threshold']}% 提醒线，记得充电。"
    )
    # Shell_NotifyIcon 正文上限 255 字符、标题 63 字符
    return title[:63], text[:255]
