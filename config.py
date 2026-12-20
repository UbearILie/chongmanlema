"""配置与日志路径管理。"""
import copy
import json
import logging
import logging.handlers
import os
import sys

APP_NAME = "BtBatteryTray"

DEFAULT_CONFIG = {
    "refresh_seconds": 30,
    "thresholds": {"high": 50, "low": 20},
    "auto_start": True,
    "show_bar": True,
    "monitor_device": "",
    "position": None,
    "device_type_overrides": {},
    "alert_thresholds": {},
}


def data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def config_path():
    return os.path.join(data_dir(), "config.json")


def log_dir():
    path = os.path.join(data_dir(), "logs")
    os.makedirs(path, exist_ok=True)
    return path


def setup_logging():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    fh = logging.handlers.RotatingFileHandler(
        os.path.join(log_dir(), "app.log"), maxBytes=512 * 1024, backupCount=2, encoding="utf-8"
    )
    fh.setFormatter(fmt)
    logger.addHandler(fh)
    if sys.stderr is not None and not getattr(sys, "frozen", False):
        sh = logging.StreamHandler()
        sh.setFormatter(fmt)
        logger.addHandler(sh)


class Config:
    def __init__(self, path=None):
        self.path = path or config_path()
        self.data = copy.deepcopy(DEFAULT_CONFIG)
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8-sig") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                for key, value in raw.items():
                    if key == "thresholds" and isinstance(value, dict):
                        self.data["thresholds"].update(value)
                    elif key in self.data:
                        self.data[key] = value
        except FileNotFoundError:
            self.save()
        except Exception:
            logging.getLogger(__name__).exception("读取配置失败，使用默认配置")

    def save(self):
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except Exception:
            logging.getLogger(__name__).exception("保存配置失败")

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value
        self.save()
