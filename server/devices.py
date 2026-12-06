"""Phones and tablets set up with the device wizard. Used by phone.html to preview the app at their real size."""
import json
import threading

from .config import CONFIG_DIR, write_json
from .i18n import Problem

FILE = CONFIG_DIR / "devices.json"
TIERS = {"light", "balanced", "max"}
DENSITIES = {"compact", "normal", "large"}
KINDS = {"phone", "tablet", "desktop"}
_lock = threading.Lock()


def load() -> list[dict]:
    return json.loads(FILE.read_text(encoding="utf-8"))["devices"] if FILE.exists() else []


def _int(v, lo: int, hi: int) -> int:
    return max(lo, min(hi, int(v)))


def upsert(data: dict) -> dict:
    try:
        dev = {
            "id": str(data["id"])[:24],
            "name": str(data.get("name") or "")[:40],
            "kind": data["kind"] if data.get("kind") in KINDS else "phone",
            "width": _int(data["width"], 200, 4000),  # CSS px, portrait
            "height": _int(data["height"], 200, 4000),
            "dpr": round(max(0.5, min(5.0, float(data.get("dpr") or 1))), 2),
            "tier": data["tier"] if data.get("tier") in TIERS else "balanced",
            "density": data["density"] if data.get("density") in DENSITIES else "normal",
        }
    except (KeyError, TypeError, ValueError):
        raise Problem("Formato inválido")
    with _lock:
        items = [d for d in load() if d["id"] != dev["id"]] + [dev]
        write_json(FILE, {"devices": items[-12:]})  # keep the last few
    return dev
