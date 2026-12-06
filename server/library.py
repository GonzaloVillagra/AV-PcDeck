"""Image library: icons and backgrounds uploaded from the phone/PC, kept for reuse.
Files are named by content hash (same image uploaded twice = one entry) and only deleted on request."""
import base64
import hashlib
import json
import re
import shutil
import threading
import time

from .config import CONFIG_DIR, write_json
from .i18n import Missing, Problem

DIR = CONFIG_DIR / "library"
META = CONFIG_DIR / "library.json"
NAME = re.compile(r"^[0-9a-f]{16}\.(jpg|png|webp)$")
KINDS = {"icon", "bg"}
MAX_BYTES = 1_500_000
_lock = threading.Lock()


DATA_URL = re.compile(r"data:image/(jpeg|png|webp);base64,(.+)")


def decode_data_url(data_url: str, max_bytes: int) -> tuple[str, bytes]:
    """'data:image/png;base64,...' -> ('png', raw bytes). Raises ValueError if invalid or too big."""
    m = DATA_URL.match(data_url or "")
    if not m:
        raise Problem("Imagen inválida")
    raw = base64.b64decode(m.group(2))
    if len(raw) > max_bytes:
        raise Problem("Imagen demasiado grande")
    return ("jpg" if m.group(1) == "jpeg" else m.group(1)), raw


def _write(items: list[dict]) -> None:
    write_json(META, {"items": items})


def _migrate() -> list[dict]:
    """First run: adopt photos from the old config/backgrounds and custom app icons from config/icons."""
    DIR.mkdir(exist_ok=True)
    items: list[dict] = []
    old_bg = CONFIG_DIR / "backgrounds"
    if old_bg.exists():
        for f in sorted(old_bg.iterdir()):
            if NAME.match(f.name):
                shutil.copy2(f, DIR / f.name)
                items.append({"name": f.name, "kind": "bg", "added": f.stat().st_mtime})
    icons = CONFIG_DIR / "icons"
    if icons.exists():
        for f in sorted(icons.glob("*.png")):
            if f.name.startswith("exe_"):
                continue  # cache of program icons, not uploads
            raw = f.read_bytes()
            name = f"{hashlib.sha1(raw).hexdigest()[:16]}.png"
            if not any(i["name"] == name for i in items):
                (DIR / name).write_bytes(raw)
                items.append({"name": name, "kind": "icon", "added": f.stat().st_mtime})
    _write(items)
    return items


def _load() -> list[dict]:
    if not META.exists():
        return _migrate()
    return json.loads(META.read_text(encoding="utf-8"))["items"]


def items() -> list[dict]:
    with _lock:
        return sorted(_load(), key=lambda i: -i["added"])


def add(data_url: str, kind: str) -> dict:
    if kind not in KINDS:
        raise Problem("Tipo inválido")
    ext, raw = decode_data_url(data_url, MAX_BYTES)
    name = f"{hashlib.sha1(raw).hexdigest()[:16]}.{ext}"
    with _lock:
        lst = _load()
        hit = next((i for i in lst if i["name"] == name), None)
        if hit:
            return hit
        DIR.mkdir(exist_ok=True)
        (DIR / name).write_bytes(raw)
        item = {"name": name, "kind": kind, "added": time.time()}
        lst.append(item)
        _write(lst)
        return item


def get(name: str) -> bytes | None:
    if not NAME.match(name or ""):
        return None
    f = DIR / name
    if not f.exists():
        f = CONFIG_DIR / "backgrounds" / name  # widgets saved before the library existed
    return f.read_bytes() if f.exists() else None


def usage(desktops: list[dict]) -> dict[str, int]:
    """How many desktops/widgets use each image (as background or as icon)."""
    count: dict[str, int] = {}
    for d in desktops:
        refs = [d.get("icon"), "img:" + d["bg"] if d.get("bg") else None] + [r for w in d["widgets"] for r in (w.get("icon"), "img:" + w["bg"] if w.get("bg") else None)]
        for r in refs:
            if isinstance(r, str) and r.startswith("img:"):
                count[r[4:]] = count.get(r[4:], 0) + 1
    return count


def remove(name: str, used: int) -> None:
    if used:
        raise Problem("En uso en {n} lugar(es): cámbialo primero", n=used)
    with _lock:
        lst = _load()
        if not any(i["name"] == name for i in lst):
            raise Missing("No existe")
        _write([i for i in lst if i["name"] != name])
        (DIR / name).unlink(missing_ok=True)
