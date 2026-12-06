import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
WEB_DIR = ROOT / "web"
SETTINGS_FILE = CONFIG_DIR / "settings.json"

# Everything the server needs; config/settings.json (written by setup.ps1) only overrides what it lists.
DEFAULTS = {
    "language": "es",  # es | en: server messages and the default for new phones
    "host": "127.0.0.1",  # 0.0.0.0 = also reachable over WiFi (needs pairing by USB first)
    "port": 8080,
    "telemetry_interval_ms": 500,
    "telemetry_idle_ms": 2000,
    "audio_refresh_ms": 2000,
    "features": {
        "gpu": True,  # AMD (ADLX) or NVIDIA (NVML) sensors, whichever is present
        "cpu_temp": True,  # LibreHardwareMonitorLib + PawnIO driver, needs admin
        "fps": True,  # ETW frame events, needs admin
        "obs": False,
        "weather": True,  # Open-Meteo, the PC fetches it
    },
    "obs": {"host": "localhost", "port": 4455, "password": ""},
    "adb": {"auto_reverse": True, "path": ""},
    "output_cycle": [], "device_hint": None,
}


def _merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_settings() -> dict:
    saved = json.loads(SETTINGS_FILE.read_text(encoding="utf-8")) if SETTINGS_FILE.exists() else {}
    return _merge(DEFAULTS, saved)


def write_json(path: Path, data: dict, indent: int = 1) -> None:
    """Write via a temp file + rename, so a crash mid-write never leaves a half-written config."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
    tmp.replace(path)
