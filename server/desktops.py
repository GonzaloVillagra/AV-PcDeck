"""Custom desktops (dashboards). Seeded once from config/catalog.json."""
import json
import threading
import uuid

from . import keys
from .config import CONFIG_DIR, load_settings, write_json
from .i18n import Problem, tr
from .library import NAME as IMG_NAME

FILE = CONFIG_DIR / "desktops.json"
CATALOG = CONFIG_DIR / "catalog.es.json"
_lock = threading.Lock()
WIDGET_TYPES = {"button", "mixer", "stats", "app", "weather"}
ACTION_TYPES = {"keys", "text", "media", "audio", "obs"}
STATS_KINDS = {"pc", "game"}
# optional size-1 shapes and the widget types that support each
SHAPES = {"tall": {"weather"}, "square": {"button", "app", "stats"}}
DEFAULT_COLOR = "#34d399"
DEFAULT_BG_DIM = 0.45
MAX_BG_DIM = 0.9


def new_id() -> str:
    return uuid.uuid4().hex[:8]


def load_catalog(lang: str = "es") -> dict:
    """config/catalog.<lang>.json (labels and Office shortcuts differ by language), else catalog.json."""
    f = CONFIG_DIR / f"catalog.{lang}.json"
    return json.loads((f if f.exists() else CATALOG).read_text(encoding="utf-8"))


def _seed() -> list[dict]:
    # First desktop, named in the language picked in /setup
    return [{"id": new_id(), "name": tr("Inicio", load_settings()["language"]), "icon": "ph:house", "color": DEFAULT_COLOR, "links": [], "widgets": []}]


def load() -> list[dict]:
    with _lock:
        data = json.loads(FILE.read_text(encoding="utf-8"))["desktops"] if FILE.exists() else []
        if not data:
            data = _seed()
            _write(data)
        return data


def _write(desktops: list[dict]) -> None:
    write_json(FILE, {"desktops": desktops})


# ---------- validation ----------
def _clamp(value, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


def _is_broken_image(icon) -> bool:
    """An 'img:<name>' icon whose name is not a valid library file."""
    icon = str(icon or "")
    return icon.startswith("img:") and not IMG_NAME.match(icon[4:])


def _valid_bg(obj: dict) -> bool:
    return bool(IMG_NAME.match(str(obj.get("bg") or "")))


def _bg_dim(obj: dict) -> float:
    return _clamp(obj.get("bg_dim", DEFAULT_BG_DIM), 0.0, MAX_BG_DIM)


def _check_button(w: dict) -> None:
    action = w.get("action") or {}
    if action.get("type") not in ACTION_TYPES:
        raise Problem("Acción desconocida en «{label}»", label=w.get("label", ""))
    if action["type"] == "keys":
        try:
            keys.validate_keys(action.get("keys", ""))
        except Problem as e:
            raise Problem("«{label}»: {error}", label=w.get("label", ""), error=e)


def _clean_weather(w: dict) -> None:
    try:
        lat, lon = w.get("lat"), w.get("lon")
        w["lat"] = None if lat is None else _clamp(lat, -90.0, 90.0)
        w["lon"] = None if lon is None else _clamp(lon, -180.0, 180.0)
        w["place"] = str(w.get("place") or "")[:40]
    except (TypeError, ValueError):
        raise Problem("Ubicación del clima inválida")


def _clean_widget(src: dict) -> dict:
    w = dict(src)
    if w.get("type") not in WIDGET_TYPES:
        raise Problem("Widget desconocido: {type}", type=w.get("type"))
    if w["type"] == "button":
        _check_button(w)
    if w["type"] == "weather":
        _clean_weather(w)
    if _is_broken_image(w.get("icon", "")):
        w["icon"] = "ph:image-broken"
    if "bg" in w:
        if _valid_bg(w):
            w["bg_dim"] = _bg_dim(w)
        else:
            w.pop("bg", None)
            w.pop("bg_dim", None)
    w["id"] = w.get("id") or new_id()
    w["size"] = 2 if w.get("size") == 2 else 1
    if w["type"] != "stats" or w.get("kind") not in STATS_KINDS:
        w.pop("kind", None)
    for shape, types in SHAPES.items():
        if w.get(shape) and w["size"] == 1 and w["type"] in types:
            w[shape] = True
        else:
            w.pop(shape, None)
    return w


def _clean_desktop(d: dict) -> dict:
    icon = d.get("icon")
    clean = {
        "id": d.get("id") or new_id(),
        "name": (d.get("name") or "Escritorio")[:30],
        "icon": icon if icon and not _is_broken_image(icon) else "ph:squares-four",
        "color": d.get("color") or DEFAULT_COLOR,
        "links": [str(x).lower() for x in d.get("links", [])],
        "widgets": [_clean_widget(w) for w in d.get("widgets", [])],
    }
    if _valid_bg(d):  # full-screen photo behind the desktop
        clean.update(bg=d["bg"], bg_dim=_bg_dim(d))
    return clean


def validate(desktops: list) -> list[dict]:
    if not isinstance(desktops, list):
        raise Problem("Formato inválido")
    return [_clean_desktop(d) for d in desktops]


def save(desktops: list) -> list[dict]:
    clean = validate(desktops)
    with _lock:
        _write(clean)
    return clean


def find_widget(desk_id: str, widget_id: str) -> dict | None:
    for d in load():
        if d["id"] == desk_id:
            return next((w for w in d["widgets"] if w["id"] == widget_id), None)
    return None
