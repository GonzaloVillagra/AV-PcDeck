import asyncio
import json
import logging
import socket
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from . import apps, audio, desktops, devices, keys, lan, library, weather
from .adb import find_adb, keep_reverse
from .config import WEB_DIR, load_settings
from .i18n import Missing, Problem, message, pick_lang, tr
from .obs import OBS, executor as obs_executor
from .telemetry import system
from .telemetry.cpu import CPU
from .telemetry.fps import FPS
from .telemetry.gpu import open_gpu

log = logging.getLogger("avpcdeck")

settings = load_settings()
FEATURES = settings["features"]  # what setup.ps1 turned on
LANG = settings["language"]  # default language; each phone sends its own
clients: set[WebSocket] = set()
obs_ctl = OBS(settings["obs"], enabled=FEATURES["obs"])
# Own sensor readers (no external apps): GPU from the AMD or NVIDIA driver, FPS from Windows' frame events, CPU
# temperature and power with LibreHardwareMonitorLib loaded in this process. CPU opens at startup (~1 s), see lifespan.
gpu = open_gpu(FEATURES["gpu"])
fps_meter = FPS()
cpu: CPU | None = None
activity: dict[WebSocket, str] = {}  # what each phone reports: active / idle / hidden
prefs: dict[WebSocket, dict] = {}  # each phone's language and telemetry interval (from its device profile)
adb_state: dict = {"devices": [], "adb": None}
ALLOWED_ORIGINS = {f"http://localhost:{settings['port']}", f"http://127.0.0.1:{settings['port']}"}
ALLOWED_ORIGINS |= {f"http://{ip}:{settings['port']}" for ip in lan.lan_ips()}  # app opened by IP on WiFi
CORS = {"Access-Control-Allow-Headers": "content-type, x-token", "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE",
        "Access-Control-Allow-Private-Network": "true", "Access-Control-Max-Age": "600", "Vary": "Origin"}
APPS_REFRESH_S = 2.0  # how often the "running" dots are refreshed while someone is watching
OBS_REFRESH_S = 1.0
FPS_GRACE_S = 10  # keep the FPS capture open this long after the last phone stops looking
INTERVAL_MS = (250, 5000)  # allowed range for a phone's own telemetry interval


def lang_of(request: Request) -> str:
    return pick_lang(request.headers.get("x-lang"), LANG)


def ws_lang(ws: WebSocket) -> str:
    return prefs.get(ws, {}).get("lang", LANG)


async def com(fn, *a):
    return await asyncio.get_running_loop().run_in_executor(audio.executor, fn, *a)


async def in_obs(fn, *a):
    return await asyncio.get_running_loop().run_in_executor(obs_executor, fn, *a)


async def broadcast(msg: dict) -> None:
    data = json.dumps(msg, ensure_ascii=False)
    for ws in list(clients):
        try:
            await ws.send_text(data)
        except Exception:
            clients.discard(ws)


async def apps_running_msg() -> dict:
    return {"t": "apps_running", "running": await asyncio.to_thread(apps.running_map)}


async def audio_msg() -> dict:
    return {"t": "audio", **(await com(audio.get_state))}


async def obs_msg() -> dict:
    return {"t": "obs", **(await in_obs(obs_ctl.state))}


async def refresh_running(delay: float = 0) -> None:
    await asyncio.sleep(delay)
    await broadcast(await apps_running_msg())


def _read_hw(fg_pid: int) -> dict:
    out = {**system.read(), **gpu.read(), **fps_meter.read(fg_pid)}
    out.update(cpu.read() if cpu else {"cpu_temp": None, "cpu_power": None})
    out["hw"] = {"gpu": gpu.ok, "gpu_vendor": gpu.vendor, "cpu": out["cpu_temp"] is not None, "fps": fps_meter.running}
    return out


def _active_interval(default: float) -> float:
    """The fastest rate asked for by a phone in use (light devices ask for less), in seconds."""
    asked = [prefs[ws]["interval"] for ws in clients if activity.get(ws, "active") == "active" and prefs.get(ws, {}).get("interval")]
    return min(asked, default=default)


async def telemetry_loop() -> None:
    default_every = settings["telemetry_interval_ms"] / 1000
    idle_every = settings["telemetry_idle_ms"] / 1000
    audio_every = settings["audio_refresh_ms"] / 1000
    last_audio = last_obs = last_apps = 0.0
    unwatched_since = time.monotonic()
    while True:
        start = time.monotonic()
        states = [activity.get(ws, "active") for ws in clients]
        watched = [s for s in states if s != "hidden"]
        interval = _active_interval(default_every) if "active" in watched else idle_every
        if not watched:
            # nobody looking: read nothing, and close the FPS capture after a short grace period
            if fps_meter.running and start - unwatched_since > FPS_GRACE_S:
                await asyncio.to_thread(fps_meter.stop)
        else:
            unwatched_since = start
            if FEATURES["fps"] and not fps_meter.running:
                await asyncio.to_thread(fps_meter.start)
            try:
                fg_pid, fg = await asyncio.to_thread(apps.foreground)
                hw = await asyncio.to_thread(_read_hw, fg_pid)
                await broadcast({"t": "telemetry", "ts": time.time(), **hw, "fg_exe": fg})
                if start - last_audio >= audio_every:
                    last_audio = start
                    await broadcast(await audio_msg())
                if start - last_apps >= APPS_REFRESH_S:
                    last_apps = start
                    await broadcast(await apps_running_msg())
                if start - last_obs >= OBS_REFRESH_S:
                    last_obs = start
                    await broadcast(await obs_msg())
            except Exception:
                log.exception("telemetría")
        await asyncio.sleep(max(0.0, (interval if watched else 1.0) - (time.monotonic() - start)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    global cpu
    if FEATURES["cpu_temp"]:
        cpu = CPU()  # loads .NET + the library once (~1 s); on the main thread, which pythonnet prefers
    tasks = [asyncio.create_task(telemetry_loop())]
    adb_cfg = settings["adb"]
    if adb_cfg["auto_reverse"]:
        adb = find_adb(adb_cfg.get("path", ""))
        adb_state["adb"] = adb
        if adb:
            tasks.append(asyncio.create_task(keep_reverse(adb, settings["port"], adb_state)))
        else:
            log.warning("adb no encontrado: instala platform-tools (ver README) o ejecuta adb reverse a mano")
    yield
    for t in tasks:
        t.cancel()
    await asyncio.to_thread(fps_meter.stop)
    if cpu:
        await asyncio.to_thread(cpu.close)


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def guard(request: Request, call_next):
    """USB (loopback) is trusted. WiFi: private LAN only, and /api needs the pairing token.
    Also blocks other websites open on the PC from changing anything (CSRF)."""
    host = request.client.host if request.client else None
    origin = request.headers.get("origin")
    is_api = request.url.path.startswith("/api")
    cors = {**CORS, "Access-Control-Allow-Origin": origin} if origin in ALLOWED_ORIGINS else {}
    if not lan.is_loopback(host):
        if not lan.is_lan(host):
            return JSONResponse({"detail": tr("solo red local", lang_of(request))}, status_code=403)
        if is_api and request.method == "OPTIONS" and cors:  # CORS preflight from the app served by localhost
            return Response(status_code=204, headers=cors)
        if is_api and not lan.token_ok(request.headers.get("x-token") or request.query_params.get("t")):
            return JSONResponse({"detail": tr("Teléfono no vinculado: conéctalo una vez por USB", lang_of(request))}, status_code=401, headers=cors)
    if request.method not in ("GET", "HEAD") and origin and origin not in ALLOWED_ORIGINS:
        return JSONResponse({"detail": tr("origin no permitido", lang_of(request))}, status_code=403)
    response = await call_next(request)
    response.headers.update(cors)
    if not is_api:
        response.headers["Cache-Control"] = "no-cache"  # always revalidate app shell (ETag keeps it cheap)
    return response


# Errors raised by the modules become client errors in the phone's language: not found = 404, bad input = 400.
@app.exception_handler(Missing)
@app.exception_handler(KeyError)
async def not_found(request: Request, e: KeyError):
    return JSONResponse({"detail": message(e, lang_of(request))}, status_code=404)


@app.exception_handler(ValueError)
@app.exception_handler(TypeError)
async def bad_request(request: Request, e: Exception):
    return JSONResponse({"detail": message(e, lang_of(request))}, status_code=400)


async def _body(request: Request) -> dict:
    body = await request.json()
    if not isinstance(body, dict):
        raise Problem("Formato inválido")
    return body


@app.get("/api/apps")
async def list_apps():
    items = apps.load()
    return {"apps": items, "running": await asyncio.to_thread(apps.running_map, items)}


@app.get("/api/apps/installed")
async def installed_apps():
    return {"installed": await com(apps.scan_installed), "open": await asyncio.to_thread(apps.running_windows)}


@app.post("/api/apps")
async def save_app(request: Request):
    app_ = apps.upsert(await _body(request))
    await broadcast({"t": "apps_changed"})
    return app_


@app.post("/api/apps/order")
async def order_apps(request: Request):
    apps.reorder((await _body(request)).get("ids", []))
    await broadcast({"t": "apps_changed"})
    return {"ok": True}


@app.delete("/api/apps/{app_id}")
async def delete_app(app_id: str):
    apps.remove(app_id)
    await broadcast({"t": "apps_changed"})
    return {"ok": True}


@app.post("/api/apps/{app_id}/image")
async def upload_icon(app_id: str, request: Request):
    data = (await _body(request)).get("data", "")
    apps.save_image(app_id, data)
    library.add(data, "icon")  # also kept in the library for other buttons/apps
    return {"ok": True}


def _png(data: bytes | None) -> Response:
    if not data:
        raise Missing("sin icono")
    return Response(data, media_type="image/png", headers={"Cache-Control": "no-cache"})


@app.get("/api/apps/{app_id}/icon.png")
async def get_app_icon(app_id: str):
    return _png(await asyncio.to_thread(apps.app_icon, app_id))


@app.get("/api/exeicon.png")
async def get_exe_icon(path: str):
    if not path.lower().endswith((".exe", ".ico", ".dll")):
        raise Problem("ruta no válida")
    return _png(await asyncio.to_thread(apps.exe_icon, path))


@app.get("/api/desktops")
def get_desktops():
    return JSONResponse({"desktops": desktops.load()}, headers={"Cache-Control": "no-store"})


@app.put("/api/desktops")
async def put_desktops(request: Request):
    saved = desktops.save((await _body(request)).get("desktops"))
    await broadcast({"t": "desktops_changed"})
    return {"desktops": saved}


@app.post("/api/bg")  # kept for older clients: same as adding a background to the library
async def upload_bg(request: Request):
    return {"name": library.add((await _body(request)).get("data", ""), "bg")["name"]}


def _img(name: str) -> Response:
    data = library.get(name)
    if not data:
        raise Missing("sin imagen")
    mt = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[name.rsplit(".", 1)[1]]
    return Response(data, media_type=mt, headers={"Cache-Control": "public, max-age=31536000, immutable"})


@app.get("/api/bg/{name}")
async def get_bg(name: str):
    return _img(name)


@app.get("/api/library")
def get_library():
    used = library.usage(desktops.load())
    return {"items": [{**i, "used": used.get(i["name"], 0)} for i in library.items()]}


@app.post("/api/library")
async def add_library(request: Request):
    body = await _body(request)
    return library.add(body.get("data", ""), body.get("kind", "icon"))


@app.get("/api/library/{name}")
async def get_library_image(name: str):
    return _img(name)


@app.delete("/api/library/{name}")
def delete_library(name: str):
    library.remove(name, library.usage(desktops.load()).get(name, 0))
    return {"ok": True}


def _weather_on() -> None:
    if not FEATURES["weather"]:
        raise Problem("El clima está desactivado")


@app.get("/api/weather")
async def get_weather(lat: float, lon: float, request: Request):
    _weather_on()
    try:
        return await weather.forecast(lat, lon)
    except Exception as e:
        raise HTTPException(502, tr("Clima no disponible: {error}", lang_of(request), error=type(e).__name__))


@app.get("/api/geocode")
async def get_geocode(q: str, request: Request):
    _weather_on()
    if len(q.strip()) < 2:
        return {"results": []}
    try:
        return {"results": await weather.geocode(q.strip(), lang_of(request))}
    except Exception as e:
        raise HTTPException(502, tr("Búsqueda no disponible: {error}", lang_of(request), error=type(e).__name__))


@app.get("/api/catalog")
def get_catalog(request: Request):
    return JSONResponse(desktops.load_catalog(lang_of(request)), headers={"Cache-Control": "no-store"})


@app.get("/api/config")
def get_config():
    """What this PC offers, so the app hides what is turned off or missing."""
    return {"language": LANG, "wifi": settings["host"] == "0.0.0.0", "device_hint": settings.get("device_hint"), "features": {
        "gpu": gpu.ok, "gpu_name": gpu.name, "gpu_vendor": gpu.vendor, "cpu_temp": bool(cpu and cpu.ok),
        "fps": FEATURES["fps"], "obs": FEATURES["obs"], "weather": FEATURES["weather"]}}


@app.get("/api/devices")
def get_devices():
    return {"devices": devices.load()}


@app.post("/api/devices")
async def save_device(request: Request):
    return devices.upsert(await _body(request))


@app.get("/api/ping")
def ping():
    return {"ok": True}


@app.get("/api/pair")
def pair(request: Request):
    """Hands the WiFi token to the phone. USB/this PC only: never answered over WiFi."""
    if not lan.is_loopback(request.client.host if request.client else None):
        raise HTTPException(403, tr("Solo por USB", lang_of(request)))
    return {"token": lan.TOKEN, "hosts": [f"{ip}:{settings['port']}" for ip in lan.lan_ips()],
            "name": socket.gethostname(), "lan": settings.get("host") == "0.0.0.0"}


@app.get("/api/status")
def get_status():
    return {"clients": len(clients), "adb": adb_state,
            "hw": {"gpu": gpu.name if gpu.ok else None, "cpu": cpu.name if cpu and cpu.ok else None,
                   "fps": fps_meter.running, "fps_error": fps_meter.error}}


async def run_action(action: dict, lang: str, target: list[str] | None = None, label: str = "") -> str | None:
    typ = action.get("type")
    if typ in ("keys", "text") and target:
        await asyncio.to_thread(apps.ensure_foreground, target, label or tr("El programa", lang))
    if typ == "keys":
        await asyncio.to_thread(keys.send_keys, action["keys"])
    elif typ == "text":
        await asyncio.to_thread(keys.send_text, action["text"])
        if action.get("enter"):
            await asyncio.to_thread(keys.send_combo, "enter")
    elif typ == "media":
        await asyncio.to_thread(keys.send_combo, action["key"])
    elif typ == "obs":
        if not FEATURES["obs"]:
            raise Problem("OBS está desactivado")
        await in_obs(lambda: obs_ctl.do(**{k: v for k, v in action.items() if k != "type"}))
        await broadcast(await obs_msg())
    elif typ == "audio":
        op = action.get("op")
        if op == "output_cycle":
            name = await com(audio.cycle_output, settings.get("output_cycle", []))
            await broadcast(await audio_msg())
            return tr("Salida: {name}", lang, name=name)
        if op == "mic_mute_toggle":
            await com(audio.toggle_mute, "mic")
        elif op == "master_mute_toggle":
            await com(audio.toggle_mute, "master")
        else:
            raise Problem("Operación de audio desconocida: {op}", op=op)
        await broadcast(await audio_msg())
    else:
        raise Problem("Tipo de acción desconocido: {type}", type=typ)
    return None


async def handle(msg: dict, ws: WebSocket) -> None:
    action = msg.get("action")
    lang = ws_lang(ws)
    if action == "deck.press":
        w = desktops.find_widget(msg.get("desk", ""), msg.get("id", ""))
        if not w or w.get("type") != "button":
            raise Problem("Botón no encontrado")
        note = await run_action(w["action"], lang, w.get("target"), w.get("target_name", ""))
        await ws.send_json({"t": "ack", "id": msg.get("id"), "msg": note})
    elif action == "audio.set":
        await com(audio.set_volume, str(msg["target"]), msg["value"])
    elif action == "audio.mute":
        await com(audio.toggle_mute, str(msg["target"]))
        await broadcast(await audio_msg())
    elif action == "audio.output":
        await com(audio.set_output, msg["id"])
        await broadcast(await audio_msg())
    elif action == "obs.scene":
        await run_action({"type": "obs", "op": "scene", "scene": msg["scene"]}, lang)
    elif action in ("app.open", "app.close", "app.focus"):
        app_ = apps.get(msg["id"])
        if action == "app.open":
            await asyncio.to_thread(apps.launch, app_)
            note = tr("Abriendo {name}", lang, name=app_["name"])
        elif action == "app.focus":
            ok = await asyncio.to_thread(apps.focus, app_)
            note = tr("{name} al frente", lang, name=app_["name"]) if ok else tr("No se encontró su ventana", lang)
        else:
            note = tr(await asyncio.to_thread(apps.close, app_, bool(msg.get("force"))), lang)
        await ws.send_json({"t": "ack", "id": msg["id"], "msg": note})
        asyncio.create_task(refresh_running(1.5))
    elif action == "activity":
        if msg.get("state") in ("active", "idle", "hidden"):
            activity[ws] = msg["state"]
    elif action == "prefs":  # from the phone's device profile
        p = prefs.setdefault(ws, {})
        p["lang"] = pick_lang(msg.get("lang"), p.get("lang", LANG))
        if msg.get("interval_ms"):
            p["interval"] = max(INTERVAL_MS[0], min(INTERVAL_MS[1], int(msg["interval_ms"]))) / 1000
    elif action == "ping":
        await ws.send_json({"t": "pong", "ts": msg.get("ts")})
    else:
        raise Problem("Acción desconocida: {action}", action=action)


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    origin = ws.headers.get("origin")
    host = ws.client.host if ws.client else None
    via_lan = not lan.is_loopback(host)
    if (origin and origin not in ALLOWED_ORIGINS) or (via_lan and not (lan.is_lan(host) and lan.token_ok(ws.query_params.get("t")))):
        await ws.close(code=1008)
        log.warning("WS rechazado, origin=%s ip=%s", origin, host)
        return
    await ws.accept()
    clients.add(ws)
    prefs[ws] = {"lang": pick_lang(ws.query_params.get("lang"), LANG)}
    log.info("Cliente conectado por %s (%d)", "WiFi " + str(host) if via_lan else "USB", len(clients))
    try:
        await ws.send_text(json.dumps(await audio_msg(), ensure_ascii=False))
        await ws.send_json(await obs_msg())
        while True:
            msg = await ws.receive_json()
            try:
                await handle(msg, ws)
            except Exception as e:
                log.warning("acción %s: %s", msg.get("action"), e)
                await ws.send_json({"t": "error", "msg": message(e, ws_lang(ws))})
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        clients.discard(ws)
        activity.pop(ws, None)
        prefs.pop(ws, None)
        log.info("Cliente desconectado (%d)", len(clients))


app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
