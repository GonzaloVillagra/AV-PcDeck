"""Setup helper, driven by Claude Code's /setup skill (or by hand). Standard library only.

    python scripts/setup.py doctor                 # JSON report: what is installed, what is missing
    python scripts/setup.py venv                   # create .venv and install requirements
    python scripts/setup.py configure --lang en --wifi --port 8080 --no-obs ...
    python scripts/setup.py adb --download         # fetch Google's platform-tools into tools/ (ask first)
    python scripts/setup.py firewall --add|--remove  # WiFi rule (needs an Administrator shell)

Each command prints JSON so the caller can read the result.
"""
import argparse
import ctypes
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config"
SETTINGS = CONFIG / "settings.json"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
ADB_LOCAL = ROOT / "tools" / "platform-tools" / "adb.exe"
ADB_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
FIREWALL_RULE = "AV PcDeck (WiFi)"
MIN_PY = (3, 11)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def out(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=1))


def run(cmd: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW)


def powershell(script: str) -> str:
    r = run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script])
    return r.stdout.strip()


def load_settings() -> dict:
    return json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}


# ---------- doctor ----------

def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def gpus() -> list[dict]:
    raw = powershell("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterCompatibility | ConvertTo-Json -Compress")
    try:
        items = json.loads(raw) if raw else []
    except json.JSONDecodeError:
        return []
    items = items if isinstance(items, list) else [items]
    result = []
    for g in items:
        name = g.get("Name") or ""
        vendor = "NVIDIA" if "nvidia" in name.lower() else "AMD" if ("amd" in name.lower() or "radeon" in name.lower()) else "other"
        result.append({"name": name, "vendor": vendor})
    return result


def find_adb() -> str | None:
    configured = load_settings().get("adb", {}).get("path")
    for c in (configured, ADB_LOCAL):
        if c and Path(c).is_file():
            return str(c)
    return shutil.which("adb")


def pawnio_installed() -> bool:
    """LibreHardwareMonitor reads CPU temperature through the PawnIO driver."""
    return run(["sc", "query", "PawnIO"]).returncode == 0


def deps_installed() -> bool:
    if not VENV_PY.exists():
        return False
    r = run([str(VENV_PY), "-c", "import fastapi, uvicorn, pycaw, psutil, httpx, websockets, clr"])
    return r.returncode == 0


def port_free(port: int) -> bool:
    with socket.socket() as s:
        try:
            s.bind(("0.0.0.0", port))
            return True
        except OSError:
            return False


def lan_ips() -> list[str]:
    ips = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
    return sorted(ip for ip in ips if not ip.startswith(("127.", "169.254.")))


def firewall_rule_exists() -> bool:
    return bool(powershell(f"Get-NetFirewallRule -DisplayName '{FIREWALL_RULE}' -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty Name"))


def autostart_installed() -> bool:
    return run(["schtasks", "/Query", "/TN", "AVPcDeck"]).returncode == 0


def cmd_doctor(_args) -> None:
    s = load_settings()
    port = s.get("port", 8080)
    out({
        "python": {"version": sys.version.split()[0], "ok": sys.version_info >= MIN_PY, "exe": sys.executable},
        "windows": sys.platform == "win32",
        "admin": is_admin(),
        "venv": VENV_PY.exists(),
        "deps": deps_installed(),
        "settings": SETTINGS.exists(),
        "gpus": gpus(),
        "adb": find_adb(),
        "pawnio": pawnio_installed(),
        "port": {"value": port, "free": port_free(port)},
        "lan_ips": lan_ips(),
        "firewall_rule": firewall_rule_exists(),
        "autostart": autostart_installed(),
        "winget": bool(shutil.which("winget")),
    })


# ---------- venv ----------

def cmd_venv(_args) -> None:
    if sys.version_info < MIN_PY:
        out({"ok": False, "error": f"Python {MIN_PY[0]}.{MIN_PY[1]}+ needed, this is {sys.version.split()[0]}"})
        sys.exit(1)
    if not VENV_PY.exists():
        r = run([sys.executable, "-m", "venv", str(ROOT / ".venv")], timeout=300)
        if r.returncode:
            out({"ok": False, "step": "venv", "error": r.stderr[-2000:]})
            sys.exit(1)
    r = run([str(VENV_PY), "-m", "pip", "install", "--disable-pip-version-check", "-r", str(ROOT / "requirements.txt")], timeout=900)
    out({"ok": r.returncode == 0, "step": "pip", "log": (r.stdout + r.stderr)[-2000:]})
    sys.exit(r.returncode)


# ---------- configure ----------

DEVICE_TIERS = ("light", "balanced", "max")
DEVICE_KINDS = ("phone", "tablet", "desktop")
DENSITIES = ("compact", "normal", "large")


def cmd_configure(a) -> None:
    s = load_settings()
    features = s.setdefault("features", {})
    if a.lang:
        s["language"] = a.lang
    if a.port:
        s["port"] = a.port
    if a.wifi is not None:
        s["host"] = "0.0.0.0" if a.wifi else "127.0.0.1"
    for name in ("gpu", "cpu_temp", "fps", "obs", "weather"):
        v = getattr(a, name)
        if v is not None:
            features[name] = v
    if a.obs_port or a.obs_password is not None:
        obs = s.setdefault("obs", {})
        if a.obs_port:
            obs["port"] = a.obs_port
        if a.obs_password is not None:
            obs["password"] = a.obs_password
    if a.adb_path is not None:
        s.setdefault("adb", {})["path"] = a.adb_path
    if a.device_name or a.device_tier or a.device_kind or a.device_density:
        # The phone wizard starts from this guess (made from the model the user named); the phone confirms it.
        hint = s.get("device_hint") or {}
        for key, v in (("name", a.device_name), ("tier", a.device_tier), ("kind", a.device_kind), ("density", a.device_density)):
            if v:
                hint[key] = v
        s["device_hint"] = hint
    if a.interval_ms:
        s["telemetry_interval_ms"] = a.interval_ms
    CONFIG.mkdir(exist_ok=True)
    tmp = SETTINGS.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(SETTINGS)
    shown = json.loads(json.dumps(s))
    if shown.get("obs", {}).get("password"):
        shown["obs"]["password"] = "***"
    out({"ok": True, "file": str(SETTINGS), "settings": shown})


# ---------- adb ----------

def cmd_adb(a) -> None:
    found = find_adb()
    if found and not a.download:
        out({"ok": True, "adb": found})
        return
    if not a.download:
        out({"ok": False, "adb": None, "hint": f"Not found. Re-run with --download to fetch {ADB_URL}"})
        sys.exit(1)
    with urllib.request.urlopen(ADB_URL, timeout=120) as r:
        data = r.read()
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(ROOT / "tools")
    out({"ok": ADB_LOCAL.exists(), "adb": str(ADB_LOCAL), "bytes": len(data)})


# ---------- firewall ----------

def cmd_firewall(a) -> None:
    if not is_admin():
        out({"ok": False, "error": "Needs an Administrator shell"})
        sys.exit(1)
    if a.remove:
        powershell(f"Remove-NetFirewallRule -DisplayName '{FIREWALL_RULE}' -ErrorAction SilentlyContinue")
        out({"ok": not firewall_rule_exists(), "removed": FIREWALL_RULE})
        return
    port = load_settings().get("port", 8080)
    powershell(f"Remove-NetFirewallRule -DisplayName '{FIREWALL_RULE}' -ErrorAction SilentlyContinue; "
               f"New-NetFirewallRule -DisplayName '{FIREWALL_RULE}' -Direction Inbound -Protocol TCP -LocalPort {port} "
               f"-Profile Private -Action Allow | Out-Null")
    out({"ok": firewall_rule_exists(), "rule": FIREWALL_RULE, "port": port, "profile": "Private"})


def flag(p: argparse.ArgumentParser, name: str, help_: str) -> None:
    p.add_argument(f"--{name.replace('_', '-')}", dest=name, action=argparse.BooleanOptionalAction, default=None, help=help_)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("doctor").set_defaults(fn=cmd_doctor)
    sub.add_parser("venv").set_defaults(fn=cmd_venv)

    c = sub.add_parser("configure")
    c.add_argument("--lang", choices=["es", "en"])
    c.add_argument("--port", type=int)
    flag(c, "wifi", "listen on the LAN (needs the firewall rule) instead of USB only")
    flag(c, "gpu", "GPU telemetry (AMD or NVIDIA)")
    flag(c, "cpu_temp", "CPU temperature (needs the PawnIO driver and Administrator)")
    flag(c, "fps", "FPS counter (needs Administrator)")
    flag(c, "obs", "OBS Studio control")
    flag(c, "weather", "weather widget (Open-Meteo, no key)")
    c.add_argument("--obs-port", type=int)
    c.add_argument("--obs-password")
    c.add_argument("--adb-path")
    c.add_argument("--interval-ms", type=int, help="default telemetry interval")
    c.add_argument("--device-name")
    c.add_argument("--device-kind", choices=DEVICE_KINDS)
    c.add_argument("--device-tier", choices=DEVICE_TIERS)
    c.add_argument("--device-density", choices=DENSITIES)
    c.set_defaults(fn=cmd_configure)

    d = sub.add_parser("adb")
    d.add_argument("--download", action="store_true")
    d.set_defaults(fn=cmd_adb)

    f = sub.add_parser("firewall")
    g = f.add_mutually_exclusive_group(required=True)
    g.add_argument("--add", action="store_true")
    g.add_argument("--remove", action="store_true")
    f.set_defaults(fn=cmd_firewall)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
