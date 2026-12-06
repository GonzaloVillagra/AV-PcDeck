"""Program shortcuts: registry (config/apps.json), launch, focus, close, icons."""
import ctypes
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import threading
import time
import uuid
from ctypes import wintypes
from pathlib import Path

import psutil

from .config import CONFIG_DIR, write_json
from .i18n import Missing, Problem
from .library import decode_data_url
from .winicons import extract_png

APPS_FILE = CONFIG_DIR / "apps.json"
ICON_DIR = CONFIG_DIR / "icons"
ICON_DIR.mkdir(exist_ok=True)
_lock = threading.Lock()

u32 = ctypes.WinDLL("user32", use_last_error=True)
WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
u32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
u32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
u32.GetWindow.restype = wintypes.HWND
u32.GetForegroundWindow.restype = wintypes.HWND
u32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
u32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
WM_CLOSE, GW_OWNER, SW_RESTORE = 0x0010, 4, 9
VK_MENU, KEYEVENTF_KEYUP = 0x12, 0x0002
MAX_ICON_BYTES = 600_000


# ---------- registry ----------
def load() -> list[dict]:
    if not APPS_FILE.exists():
        return []
    return json.loads(APPS_FILE.read_text(encoding="utf-8")).get("apps", [])


def _save(apps: list[dict]) -> None:
    write_json(APPS_FILE, {"apps": apps}, indent=2)


def get(app_id: str) -> dict:
    for a in load():
        if a["id"] == app_id:
            return a
    raise Missing("Programa no encontrado")


def upsert(data: dict) -> dict:
    if not data.get("launch"):
        raise Problem("Falta la ruta del programa")
    app = {
        "id": data.get("id") or uuid.uuid4().hex[:10],
        "name": (data.get("name") or Path(data["launch"]).stem)[:40],
        "launch": data["launch"],
        "exe": data.get("exe") or (data["launch"] if data["launch"].lower().endswith(".exe") else ""),
        "args": data.get("args", ""),
        "icon": data.get("icon") or {"type": "exe"},
        "accent": data.get("accent") or "#34d399",
    }
    with _lock:
        apps = load()
        idx = next((i for i, a in enumerate(apps) if a["id"] == app["id"]), None)
        if idx is None:
            apps.append(app)
        else:
            apps[idx] = app
        _save(apps)
    return app


def remove(app_id: str) -> None:
    with _lock:
        _save([a for a in load() if a["id"] != app_id])
    (ICON_DIR / f"{app_id}.png").unlink(missing_ok=True)


def reorder(ids: list[str]) -> None:
    with _lock:
        apps = {a["id"]: a for a in load()}
        _save([apps[i] for i in ids if i in apps] + [a for k, a in apps.items() if k not in ids])


# ---------- icons ----------
def save_image(app_id: str, data_url: str) -> None:
    _, raw = decode_data_url(data_url, MAX_ICON_BYTES)
    get(app_id)
    (ICON_DIR / f"{app_id}.png").write_bytes(raw)


def exe_icon(path: str) -> bytes | None:
    if not path or not os.path.exists(path):
        return None
    st = os.stat(path)
    key = hashlib.sha1(f"{path.lower()}|{st.st_mtime_ns}".encode()).hexdigest()[:16]
    cached = ICON_DIR / f"exe_{key}.png"
    if cached.exists():
        return cached.read_bytes()
    png = extract_png(path)
    if png:
        cached.write_bytes(png)
    return png


def app_icon(app_id: str) -> bytes | None:
    custom = ICON_DIR / f"{app_id}.png"
    app = get(app_id)
    if app["icon"].get("type") == "image" and custom.exists():
        return custom.read_bytes()
    return exe_icon(app.get("exe") or app["launch"])


# ---------- installed programs (Start Menu) — must run on a COM thread ----------
_scan_cache: tuple[float, list] = (0.0, [])


def _resolve_lnk(path: str) -> tuple[str, str]:
    from comtypes.client import CreateObject
    from comtypes.persist import IPersistFile
    from comtypes.shelllink import ShellLink

    link = CreateObject(ShellLink)
    link.QueryInterface(IPersistFile).Load(path, 0)
    p = link.GetPath(0)
    return (p[0] if isinstance(p, tuple) else p), link.GetArguments()


def scan_installed() -> list[dict]:
    global _scan_cache
    if time.monotonic() - _scan_cache[0] < 120:
        return _scan_cache[1]
    roots = [Path(os.environ.get("PROGRAMDATA", "")) / "Microsoft/Windows/Start Menu/Programs",
             Path(os.environ.get("APPDATA", "")) / "Microsoft/Windows/Start Menu/Programs"]
    skip = re.compile(r"uninstall|desinstal|readme|help|ayuda|website|manual", re.I)
    found: dict[str, dict] = {}
    for root in roots:
        for lnk in root.rglob("*.lnk"):
            if skip.search(lnk.stem):
                continue
            try:
                target, args = _resolve_lnk(str(lnk))
            except Exception:
                continue
            if not target.lower().endswith(".exe") or not os.path.exists(target):
                continue
            key = target.lower() + "|" + args
            if key not in found:
                found[key] = {"name": lnk.stem, "launch": str(lnk), "exe": target}
    items = sorted(found.values(), key=lambda x: x["name"].lower())
    _scan_cache = (time.monotonic(), items)
    return items


def running_windows() -> list[dict]:
    """Programs that currently have a visible top-level window (to add something not in Start Menu)."""
    pids = {pid for pid, _ in _windows()}
    seen, out = set(), []
    for pid in pids:
        try:
            p = psutil.Process(pid)
            exe = p.exe()
        except (psutil.Error, OSError):
            continue
        if exe.lower() in seen or exe.lower().startswith(os.environ.get("SYSTEMROOT", r"C:\Windows").lower()):
            continue
        seen.add(exe.lower())
        out.append({"name": Path(exe).stem, "launch": exe, "exe": exe})
    return sorted(out, key=lambda x: x["name"].lower())


# ---------- process control ----------
def _exe_name(app: dict) -> str:
    return Path(app.get("exe") or app["launch"]).name.lower()


def running_map(apps: list[dict] | None = None) -> dict[str, bool]:
    apps = load() if apps is None else apps
    names = set()
    for p in psutil.process_iter(["name"]):
        if p.info["name"]:
            names.add(p.info["name"].lower())
    return {a["id"]: _exe_name(a) in names for a in apps}


def _pids(app: dict) -> set[int]:
    name = _exe_name(app)
    return {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == name}


def _windows() -> list[tuple[int, int]]:
    out = []

    def cb(hwnd, _):
        if u32.IsWindowVisible(hwnd) and not u32.GetWindow(hwnd, GW_OWNER) and u32.GetWindowTextLengthW(hwnd) > 0:
            pid = wintypes.DWORD()
            u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            out.append((pid.value, hwnd))
        return True

    u32.EnumWindows(WNDENUMPROC(cb), 0)
    return out


def launch(app: dict) -> None:
    target = app["launch"]
    if not os.path.exists(target):
        raise Problem("No existe: {path}", path=target)
    if app.get("args"):
        os.startfile(target, arguments=app["args"])  # inherits Admin rights
    else:
        # explorer.exe starts it with normal user rights even though this server runs as Admin
        subprocess.Popen(["explorer.exe", target], creationflags=subprocess.CREATE_NO_WINDOW)


def _bring_to_front(hwnd) -> None:
    if u32.IsIconic(hwnd):
        u32.ShowWindow(hwnd, SW_RESTORE)
    u32.keybd_event(VK_MENU, 0, 0, 0)  # ALT tap unlocks SetForegroundWindow
    u32.SetForegroundWindow(hwnd)
    u32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)


def focus(app: dict) -> bool:
    pids = _pids(app)
    hwnd = next((h for pid, h in _windows() if pid in pids), None)
    if hwnd is None:
        return False
    _bring_to_front(hwnd)
    return True


def close(app: dict, force: bool = False) -> str:
    pids = _pids(app)
    if not pids:
        return "No estaba abierto"
    if force:
        for pid in pids:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass
        return "Cerrado a la fuerza"
    hwnds = [h for pid, h in _windows() if pid in pids]
    for h in hwnds:
        u32.PostMessageW(h, WM_CLOSE, 0, 0)
    return "Cerrando…" if hwnds else "Sin ventana: usa Forzar cierre"


# ---------- foreground / profile targeting ----------
def foreground() -> tuple[int, str | None]:
    """(pid, exe name in lowercase) of the window in front."""
    pid = wintypes.DWORD()
    u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid))
    try:
        return pid.value, psutil.Process(pid.value).name().lower()
    except (psutil.Error, OSError):
        return pid.value, None


def matches(exe: str | None, patterns: list[str]) -> bool:
    return bool(exe) and any(fnmatch.fnmatch(exe, p.lower()) for p in patterns)


def ensure_foreground(patterns: list[str], label: str) -> None:
    """Brings the target program to the front before sending keys; errors if it is not open."""
    if matches(foreground()[1], patterns):
        return
    names = {p.pid: (p.info["name"] or "").lower() for p in psutil.process_iter(["name"])}
    for pid, hwnd in _windows():
        if matches(names.get(pid), patterns):
            _bring_to_front(hwnd)
            time.sleep(0.15)  # let the window take focus before keys are sent
            return
    raise Problem("{name} no está abierto", name=label)
