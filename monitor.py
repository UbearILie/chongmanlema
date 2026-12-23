"""蓝牙设备发现与电量读取。

数据来源（已在本机 Windows 11 26100 验证）：
1. 已连接设备列表：WinRT DeviceInformation（AEP，Association Endpoint），
   经典蓝牙与 BLE 分别用各自 ProtocolId 查询 IsConnected=True 的端点。
2. 电量：PnP 设备属性 DEVPKEY_Device_BatteryLevel
   （{104EA319-6EE2-4701-BD47-8DDBF425BBE5} PID 2）。
   - BLE 键鼠：BTHLE\\DEV_<addr> 节点
   - 经典蓝牙耳机：BTHENUM 下 HFP AG 节点（实例 ID 含 _<addr>_）
3. BLE 兜底：若 PnP 属性暂缺，且设备确已连接，则用 GATT 读 Battery Service 0x180F/0x2A19。
"""
import asyncio
import ctypes
import ctypes.wintypes as wt
import logging
import re
import time
import uuid

from winsdk.windows.devices.enumeration import DeviceInformation, DeviceInformationKind
from winsdk.windows.devices.bluetooth import BluetoothLEDevice, BluetoothConnectionStatus
from winsdk.windows.devices.bluetooth.genericattributeprofile import GattCommunicationStatus

log = logging.getLogger(__name__)

BATTERY_FMTID = "104ea319-6ee2-4701-bd47-8ddbf425bbe5"
BATTERY_PID = 2
BATTERY_SVC = uuid.UUID("0000180f-0000-1000-8000-00805f9b34fb")
BATTERY_CHR = uuid.UUID("00002a19-0000-1000-8000-00805f9b34fb")

# 与系统 BluetoothDevice.GetDeviceSelectorFromConnectionStatus(Connected) 等价的查询条件。
# 只用 IsConnected=True 会触发蓝牙 Inquiry 等待（约 30 秒）；带上 IssueInquiry=False 的 OR
# 条件后走系统缓存，实测 0.1 秒内返回且只包含已连接设备。
_CONNECTED_COND = (
    " AND (System.Devices.Aep.IsConnected:=System.StructuredQueryType.Boolean#True "
    "OR System.Devices.Aep.Bluetooth.IssueInquiry:=System.StructuredQueryType.Boolean#False)"
)
CLASSIC_AQS = (
    'System.Devices.DevObjectType:=5 '
    'AND System.Devices.Aep.ProtocolId:="{E0CBF06C-CD8B-4647-BB8A-263B43F0F974}"'
    + _CONNECTED_COND
)
BLE_AQS = (
    'System.Devices.DevObjectType:=5 '
    'AND System.Devices.Aep.ProtocolId:="{BB7BB05E-5972-42B5-94FC-76EAA7084D49}"'
    + _CONNECTED_COND
)

_ADDR_RE = re.compile(r"([0-9A-Fa-f]{2}(?::[0-9A-Fa-f]{2}){5})$")
_DEV_UNDERSCORE_RE = re.compile(r"[_&]([0-9A-F]{12})(?:_|\\|$)")

# ---- SetupAPI -------------------------------------------------------------

DIGCF_PRESENT = 0x2
DIGCF_ALLCLASSES = 0x4
ERROR_INSUFFICIENT_BUFFER = 122
DEVPROP_TYPE_BYTE = 0x3
DEVPROP_TYPE_UINT16 = 0x4
DEVPROP_TYPE_UINT32 = 0x5
DEVPROP_TYPE_INT16 = 0x6
DEVPROP_TYPE_INT32 = 0x7
DEVPROP_TYPE_UINT64 = 0x8
DEVPROP_TYPE_STRING = 0x12


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wt.DWORD),
        ("Data2", wt.WORD),
        ("Data3", wt.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _DEVPROPKEY(ctypes.Structure):
    _fields_ = [("fmtid", _GUID), ("pid", wt.ULONG)]


class _SP_DEVINFO_DATA(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("ClassGuid", _GUID),
        ("DevInst", wt.DWORD),
        ("Reserved", ctypes.c_void_p),
    ]


def _guid_from_str(text):
    u = uuid.UUID(text)
    g = _GUID()
    g.Data1 = u.time_low
    g.Data2 = u.time_mid
    g.Data3 = u.time_hi_version
    for i, b in enumerate(u.bytes[8:]):
        g.Data4[i] = b
    return g


_setupapi = None
_battery_key = None


def _init_setupapi():
    global _setupapi, _battery_key
    if _setupapi is not None:
        return _setupapi
    api = ctypes.WinDLL("setupapi", use_last_error=True)
    api.SetupDiGetClassDevsW.restype = wt.HANDLE
    api.SetupDiGetClassDevsW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, wt.HWND, wt.DWORD]
    api.SetupDiEnumDeviceInfo.argtypes = [wt.HANDLE, wt.DWORD, ctypes.POINTER(_SP_DEVINFO_DATA)]
    api.SetupDiEnumDeviceInfo.restype = wt.BOOL
    api.SetupDiGetDeviceInstanceIdW.argtypes = [
        wt.HANDLE,
        ctypes.POINTER(_SP_DEVINFO_DATA),
        wt.LPWSTR,
        wt.DWORD,
        ctypes.POINTER(wt.DWORD),
    ]
    api.SetupDiGetDeviceInstanceIdW.restype = wt.BOOL
    api.SetupDiGetDevicePropertyW.argtypes = [
        wt.HANDLE,
        ctypes.POINTER(_SP_DEVINFO_DATA),
        ctypes.POINTER(_DEVPROPKEY),
        ctypes.POINTER(wt.ULONG),
        ctypes.c_void_p,
        wt.ULONG,
        ctypes.POINTER(wt.ULONG),
        wt.DWORD,
    ]
    api.SetupDiGetDevicePropertyW.restype = wt.BOOL
    api.SetupDiDestroyDeviceInfoList.argtypes = [wt.HANDLE]
    api.SetupDiDestroyDeviceInfoList.restype = wt.BOOL
    key = _DEVPROPKEY()
    key.fmtid = _guid_from_str(BATTERY_FMTID)
    key.pid = BATTERY_PID
    _setupapi = api
    _battery_key = key
    return api


def _decode_prop(prop_type, raw):
    try:
        if prop_type == DEVPROP_TYPE_BYTE:
            return int(raw[0])
        if prop_type in (DEVPROP_TYPE_UINT16, DEVPROP_TYPE_INT16):
            return int.from_bytes(raw[:2], "little", signed=(prop_type == DEVPROP_TYPE_INT16))
        if prop_type in (DEVPROP_TYPE_UINT32, DEVPROP_TYPE_INT32):
            return int.from_bytes(raw[:4], "little", signed=(prop_type == DEVPROP_TYPE_INT32))
        if prop_type == DEVPROP_TYPE_UINT64:
            return int.from_bytes(raw[:8], "little")
        if prop_type == DEVPROP_TYPE_STRING:
            text = raw.decode("utf-16le", "ignore").strip("\x00").strip()
            return int(text)
    except Exception:
        return None
    return None


def _read_battery_prop(api, key, info):
    prop_type = wt.ULONG()
    size = wt.ULONG()
    data = ctypes.create_string_buffer(512)
    ok = api.SetupDiGetDevicePropertyW(
        info["set"], ctypes.byref(info["sp"]), ctypes.byref(key),
        ctypes.byref(prop_type), data, len(data), ctypes.byref(size), 0,
    )
    if not ok:
        return None
    if size.value > len(data):
        data = ctypes.create_string_buffer(size.value)
        ok = api.SetupDiGetDevicePropertyW(
            info["set"], ctypes.byref(info["sp"]), ctypes.byref(key),
            ctypes.byref(prop_type), data, len(data), ctypes.byref(size), 0,
        )
        if not ok:
            return None
    value = _decode_prop(prop_type.value, data.raw[: size.value])
    if value is None or not (0 <= value <= 100):
        return None
    return value


def _addr_from_instance_id(iid):
    upper = iid.upper()
    if upper.startswith("BTHLE\\DEV_"):
        token = upper.split("\\", 2)[1][len("DEV_"):]
        if re.fullmatch(r"[0-9A-F]{12}", token):
            return token
        return None
    if upper.startswith("BTHENUM\\"):
        m = _DEV_UNDERSCORE_RE.search(upper)
        if m:
            return m.group(1)
    return None


def read_pnp_batteries():
    """扫描 PnP 设备树，返回 {地址(12位大写十六进制): 电量}。"""
    result = {}
    try:
        api = _init_setupapi()
    except Exception:
        log.exception("初始化 SetupAPI 失败")
        return result
    h = api.SetupDiGetClassDevsW(None, None, None, DIGCF_ALLCLASSES | DIGCF_PRESENT)
    if not h or h == ctypes.c_void_p(-1).value:
        log.error("SetupDiGetClassDevsW 失败: %s", ctypes.get_last_error())
        return result
    try:
        idx = 0
        while True:
            sp = _SP_DEVINFO_DATA()
            sp.cbSize = ctypes.sizeof(_SP_DEVINFO_DATA)
            if not api.SetupDiEnumDeviceInfo(h, idx, ctypes.byref(sp)):
                break
            idx += 1
            buf = ctypes.create_unicode_buffer(512)
            need = wt.DWORD()
            if not api.SetupDiGetDeviceInstanceIdW(h, ctypes.byref(sp), buf, 512, ctypes.byref(need)):
                continue
            iid = buf.value
            upper = iid.upper()
            if not (upper.startswith("BTHLE\\DEV_") or upper.startswith("BTHENUM\\")):
                continue
            addr = _addr_from_instance_id(iid)
            if not addr:
                continue
            holder = {"set": h, "sp": sp}
            value = _read_battery_prop(api, _battery_key, holder)
            if value is not None:
                # 同地址多节点时优先保留已有值（例如 HFP AG 节点）
                result.setdefault(addr, value)
    finally:
        api.SetupDiDestroyDeviceInfoList(h)
    return result


# ---- WinRT 枚举与 GATT ----------------------------------------------------

def _parse_addr_from_id(device_id):
    m = _ADDR_RE.search(device_id or "")
    if not m:
        return None
    return m.group(1).replace(":", "").upper()


async def _discover_connected():
    found = {}
    for transport, aqs in (("classic", CLASSIC_AQS), ("ble", BLE_AQS)):
        try:
            infos = await DeviceInformation.find_all_async(aqs, [], DeviceInformationKind.ASSOCIATION_ENDPOINT)
        except Exception:
            log.exception("枚举已连接设备失败(%s)", transport)
            continue
        for d in infos:
            addr = _parse_addr_from_id(d.id)
            if not addr:
                continue
            name = (d.name or "").strip()
            item = found.get(addr)
            if item is None:
                found[addr] = {"addr": addr, "name": name, "transport": transport}
            else:
                if name and not item["name"]:
                    item["name"] = name
                # 同一地址同时有经典与 BLE 时，优先记 BLE（键鼠走 BLE 电量属性）
                if transport == "ble":
                    item["transport"] = "ble"
    return list(found.values())


async def _gatt_read_many(addrs):
    values = {}
    for addr in addrs:
        ble = None
        try:
            ble = await BluetoothLEDevice.from_bluetooth_address_async(int(addr, 16))
            if ble is None or ble.connection_status != BluetoothConnectionStatus.CONNECTED:
                continue
            svc_res = await ble.get_gatt_services_for_uuid_async(BATTERY_SVC)
            if svc_res.status != GattCommunicationStatus.SUCCESS:
                continue
            for svc in svc_res.services:
                try:
                    chr_res = await svc.get_characteristics_for_uuid_async(BATTERY_CHR)
                    for ch in chr_res.characteristics:
                        rr = await ch.read_value_async()
                        if rr.status == GattCommunicationStatus.SUCCESS and rr.value:
                            raw = bytes(rr.value)
                            if raw and 0 <= raw[0] <= 100:
                                values[addr] = raw[0]
                finally:
                    try:
                        svc.close()
                    except Exception:
                        pass
        except Exception:
            log.exception("GATT 读取电量失败 %s", addr)
        finally:
            if ble is not None:
                try:
                    ble.close()
                except Exception:
                    pass
    return values


# ---- 充电状态（Logitech HID++） -------------------------------------------

LOGITECH_VID = 0x046D
LOGITECH_HIDPP_USAGE_PAGE = 0xFF43
HIDPP_UNIFIED_BATTERY_FEATURE = 0x1004

# 状态字节含义参考 Logitech HID++ UNIFIED_BATTERY (0x1004) 协议定义
_HIDPP_CHARGE_STATE = {
    0x00: "discharging",
    0x01: "charging",   # RECHARGING
    0x02: "charging",   # ALMOST_FULL
    0x03: "full",       # FULL（已充满/不在充电）
    0x04: "charging",   # SLOW_RECHARGE
}

# 每个设备最近一次（稳定后的）充电显示状态：{addr: {"pending": int, "stable": "charging"|None}}
_CHARGE_STATE_CACHE = {}

# 无硬件充电标志的设备（如 Kzzi 键盘）用「电量上升」推断充电中：
# 检测到电量比上次升高后保持显示一段时间，电量下降或超时后取消。
INFERRED_CHARGE_HOLD_SECONDS = 15 * 60
_LAST_BATTERY = {}
_INFERRED_CHARGE_UNTIL = {}


def _infer_charge_state(addr, battery, now=None):
    """电量上升 → 推断为充电中（返回 charging_inferred），否则返回 None。"""
    now = time.time() if now is None else now
    prev = _LAST_BATTERY.get(addr)
    if prev is not None:
        if battery > prev:
            _INFERRED_CHARGE_UNTIL[addr] = now + INFERRED_CHARGE_HOLD_SECONDS
        elif battery < prev:
            _INFERRED_CHARGE_UNTIL.pop(addr, None)
    _LAST_BATTERY[addr] = battery
    until = _INFERRED_CHARGE_UNTIL.get(addr)
    if until:
        if now < until:
            return "charging_inferred"
        _INFERRED_CHARGE_UNTIL.pop(addr, None)
    return None


def _smooth_charge_state(addr, raw_state):
    """把原始状态字节转成 UI 显示状态。

    - 只有 charging 连续出现 2 次（约 30 秒间隔）才判定为充电中，避免鼠标唤醒/固件偶发单次
      返回异常状态造成误报；
    - discharging / full / unknown 立即清除充电标记；
    - 单次读取失败（None）保持上一次结果，避免偶发抖动。
    """
    c = _CHARGE_STATE_CACHE.setdefault(addr, {"pending": 0, "stable": None})
    if raw_state is None:
        return c["stable"]
    if raw_state == "charging":
        c["pending"] += 1
        if c["pending"] >= 2:
            c["stable"] = "charging"
    else:
        c["pending"] = 0
        c["stable"] = None
    return c["stable"]


def list_logitech_hidpp():
    """列出所有罗技 HID++ 厂商接口（usage page 0xFF43），返回 [(小写路径, 原始 path)]。"""
    items = []
    try:
        import hid

        for d in hid.enumerate():
            if d.get("vendor_id") == LOGITECH_VID and d.get("usage_page") == LOGITECH_HIDPP_USAGE_PAGE:
                path = d.get("path") or b""
                ps = path.decode("utf-8", "ignore") if isinstance(path, (bytes, bytearray)) else str(path)
                items.append((ps.lower(), path))
    except Exception:
        log.debug("枚举 Logitech HID++ 接口失败", exc_info=True)
    return items


def _hidpp_request(dev, feat_idx, func_byte, params=b"", swid=0x01, wait=0.5):
    while dev.read(64):
        pass
    buf = bytearray(20)
    buf[0] = 0x11
    buf[1] = 0xFF
    buf[2] = feat_idx
    buf[3] = func_byte
    buf[4 : 4 + len(params)] = params
    if dev.write(bytes(buf)) <= 0:
        return None
    deadline = time.time() + wait
    while time.time() < deadline:
        r = dev.read(64)
        if r:
            rb = bytes(r)
            if len(rb) >= 7 and rb[0] == 0x11 and (rb[3] & 0x0F) == swid:
                return rb
        time.sleep(0.01)
    return None


def read_logitech_charge_state(path):
    """读取罗技设备的充电状态字节。返回 charging / full / discharging / unknown，失败返回 None。"""
    dev = None
    try:
        import hid

        dev = hid.device()
        dev.open_path(path)
        dev.set_nonblocking(1)
        # Root feature 0x0000 function 0x00: getFeature(0x1004)
        r = _hidpp_request(dev, 0x00, 0x01, b"\x10\x04")
        if not r:
            return None
        feat_idx = r[4]
        if not feat_idx:
            return None
        # Unified Battery function 0x10: get_battery_unified -> [level%, approx, status_byte, ...]
        r = _hidpp_request(dev, feat_idx, 0x11)
        if not r:
            return None
        status_byte = r[6]
        return _HIDPP_CHARGE_STATE.get(status_byte, "unknown")
    except Exception:
        log.debug("读取 Logitech HID++ 充电状态失败", exc_info=True)
        return None
    finally:
        if dev is not None:
            try:
                dev.close()
            except Exception:
                pass


# ---- 类型识别 -------------------------------------------------------------

_KEYBOARD_WORDS = (
    "keyboard", "kzzi", "keychron", "kbd", "keypad", "键盘", "mx keys", "logi k",
    "k98", "k87", "k75", "k68", "k380", "k480", "k850", "rog azoth", "nuphy",
)
_MOUSE_WORDS = (
    "mouse", "鼠标", "mx master", "mx anywhere", "mx ergo", "mx vertical",
    "lift", "m720", "m590", "m330", "m650", "g304", "g502", "g703", "g903",
    "magic mouse", "vertical mouse", "anywhere",
)
_HEADPHONE_WORDS = (
    "headphone", "headset", "earphone", "earbuds", "buds", "wh-", "wf-", "ch-",
    "airpods", "freebuds", "耳机", "耳麦", "音箱", "speaker", "soundbar", "bose",
    "sony", "aac", "ldac", "audio",
)

TYPE_LABELS = {"mouse": "鼠标", "keyboard": "键盘", "headphone": "耳机", "other": "蓝牙设备"}
TYPE_PRIORITY = {"mouse": 0, "keyboard": 1, "headphone": 2, "other": 3}


def classify_device(name, overrides=None):
    if overrides:
        for key, value in overrides.items():
            if key and key.lower() in (name or "").lower():
                return value if value in TYPE_LABELS else "other"
    n = (name or "").lower()
    # 先匹配更具体的类别
    for word in _HEADPHONE_WORDS:
        if word in n:
            return "headphone"
    for word in _KEYBOARD_WORDS:
        if word in n:
            return "keyboard"
    for word in _MOUSE_WORDS:
        if word in n:
            return "mouse"
    return "other"


def level_of(battery, thresholds):
    if battery is None:
        return "unknown"
    high = int(thresholds.get("high", 50))
    low = int(thresholds.get("low", 20))
    if battery >= high:
        return "high"
    if battery < low:
        return "low"
    return "mid"


def fetch_status(thresholds=None, overrides=None):
    """返回按类型排序的设备列表。异常时尽量返回已获得的信息。"""
    thresholds = thresholds or {}
    devices = []
    try:
        connected = asyncio.run(_discover_connected())
    except Exception:
        log.exception("设备发现失败")
        connected = []
    pnp = read_pnp_batteries()
    log.info("已连接: %s | PnP电量: %s", connected, pnp)

    logitech_paths = {}
    if any(d["transport"] == "ble" for d in connected):
        for path_str, raw_path in list_logitech_hidpp():
            for d in connected:
                if d["transport"] == "ble" and d["addr"].lower() in path_str:
                    logitech_paths.setdefault(d["addr"], raw_path)

    need_gatt = [d["addr"] for d in connected if pnp.get(d["addr"]) is None and d["transport"] == "ble"]
    gatt = {}
    if need_gatt:
        try:
            gatt = asyncio.run(_gatt_read_many(need_gatt))
        except Exception:
            log.exception("GATT 批量读取失败")

    for d in connected:
        addr = d["addr"]
        battery = pnp.get(addr)
        source = "pnp"
        if battery is None and addr in gatt:
            battery = gatt[addr]
            source = "gatt"
        if battery is None:
            source = ""
        dtype = classify_device(d["name"], overrides)
        charge_state = None
        has_hw_charge = False
        if d["transport"] == "ble" and logitech_paths:
            path = logitech_paths.get(addr)
            if path is not None:
                has_hw_charge = True
                raw_charge = read_logitech_charge_state(path)
                charge_state = _smooth_charge_state(addr, raw_charge)
        if not has_hw_charge and charge_state is None and dtype in ("mouse", "keyboard") and battery is not None:
            charge_state = _infer_charge_state(addr, battery)
        devices.append(
            {
                "name": d["name"] or addr,
                "addr": addr,
                "transport": d["transport"],
                "type": dtype,
                "battery": battery,
                "level": level_of(battery, thresholds),
                "source": source,
                "charge_state": charge_state,
            }
        )
    devices.sort(key=lambda x: (TYPE_PRIORITY.get(x["type"], 9), x["name"].lower()))
    return devices
