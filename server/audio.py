"""Windows Core Audio via pycaw. All calls must run on the single COM thread (see `executor`)."""
from concurrent.futures import ThreadPoolExecutor

import comtypes
from pycaw.constants import CLSID_MMDeviceEnumerator, DEVICE_STATE, EDataFlow, ERole
from .i18n import Problem
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume, IMMDeviceEnumerator

executor = ThreadPoolExecutor(max_workers=1, initializer=comtypes.CoInitialize, thread_name_prefix="com")
SESSION_EXPIRED = 2  # AudioSessionStateExpired
DEVICE_FLOWS = {"master": EDataFlow.eRender.value, "mic": EDataFlow.eCapture.value}  # whole-device targets


def _enumerator():
    return comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, comtypes.CLSCTX_INPROC_SERVER)


def _endpoint_volume(flow: int):
    dev = _enumerator().GetDefaultAudioEndpoint(flow, ERole.eMultimedia.value)
    iface = dev.Activate(IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
    return iface.QueryInterface(IAudioEndpointVolume), dev.GetId()


def _session_key(s) -> str:
    if s.ProcessId == 0:
        return "system"
    p = s.Process
    return p.name().lower() if p else f"pid{s.ProcessId}"


def _session_name(s) -> str:
    if s.ProcessId == 0:
        return "Sonidos del sistema"
    p = s.Process
    if p:
        return p.name().removesuffix(".exe").removesuffix(".EXE")
    return s.DisplayName or f"PID {s.ProcessId}"


def get_state() -> dict:
    master, default_id = _endpoint_volume(EDataFlow.eRender.value)
    sessions: dict[str, dict] = {}
    for s in AudioUtilities.GetAllSessions():
        try:
            if s.State == SESSION_EXPIRED:
                continue
            key = _session_key(s)
            if key in sessions:
                continue
            vol = s.SimpleAudioVolume
            sessions[key] = {
                "key": key,
                "name": _session_name(s),
                "volume": round(vol.GetMasterVolume() * 100),
                "muted": bool(vol.GetMute()),
            }
        except Exception:
            continue
    devices = [
        {"id": d.id, "name": d.FriendlyName or d.id, "default": d.id == default_id}
        for d in AudioUtilities.GetAllDevices(EDataFlow.eRender.value, DEVICE_STATE.ACTIVE.value)
    ]
    mic_muted = None
    try:
        mic, _ = _endpoint_volume(EDataFlow.eCapture.value)
        mic_muted = bool(mic.GetMute())
    except Exception:
        pass
    return {
        "master": {"volume": round(master.GetMasterVolumeLevelScalar() * 100), "muted": bool(master.GetMute())},
        "mic_muted": mic_muted,
        "sessions": sorted(sessions.values(), key=lambda x: (x["key"] == "system", x["name"].lower())),
        "devices": devices,
    }


def set_volume(target: str, value: float) -> None:
    v = max(0.0, min(100.0, float(value))) / 100
    if target == "master":
        _endpoint_volume(EDataFlow.eRender.value)[0].SetMasterVolumeLevelScalar(v, None)
        return
    for s in AudioUtilities.GetAllSessions():
        try:
            if _session_key(s) == target:
                s.SimpleAudioVolume.SetMasterVolume(v, None)
        except Exception:
            continue


def toggle_mute(target: str) -> None:
    if target in DEVICE_FLOWS:
        ev = _endpoint_volume(DEVICE_FLOWS[target])[0]
        ev.SetMute(not ev.GetMute(), None)
        return
    new = None
    for s in AudioUtilities.GetAllSessions():
        try:
            if _session_key(s) == target:
                vol = s.SimpleAudioVolume
                if new is None:
                    new = not vol.GetMute()
                vol.SetMute(new, None)
        except Exception:
            continue


def set_output(device_id: str) -> None:
    AudioUtilities.SetDefaultDevice(device_id, [ERole.eConsole, ERole.eMultimedia, ERole.eCommunications])


def cycle_output(name_filters: list[str]) -> str:
    devs = AudioUtilities.GetAllDevices(EDataFlow.eRender.value, DEVICE_STATE.ACTIVE.value)
    if name_filters:
        ordered = []
        for f in name_filters:
            ordered += [d for d in devs if f.lower() in (d.FriendlyName or "").lower() and d not in ordered]
        devs = ordered
    if not devs:
        raise Problem("No hay dispositivos de salida")
    _, current = _endpoint_volume(EDataFlow.eRender.value)
    ids = [d.id for d in devs]
    nxt = devs[(ids.index(current) + 1) % len(devs)] if current in ids else devs[0]
    set_output(nxt.id)
    return nxt.FriendlyName or nxt.id
