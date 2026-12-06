"""Frames per second of the foreground app, measured from the frames Windows sees it present (ETW).

Same source PresentMon uses: DXGI / D3D9 Present_Start (DirectX games) and the kernel's
PresentHistoryDetailed_Start (any API: DirectX, Vulkan, OpenGL). The kernel filters by event id, so only a few
events per frame reach Python. Needs administrator rights.
"""
import collections
import ctypes
import logging
import threading
import time

import psutil

from . import etw

log = logging.getLogger("avpcdeck.fps")
EMPTY = {"fps": None, "frametime": None, "fps_app": None, "fps_ok": False}
SESSION = "AVPcDeckFps"
DXGI = ("CA11C036-0102-4A2D-A6AD-F03CFED5D3C9", 4, 0xFFFFFFFFFFFFFFFF, (42,))  # Present_Start
D3D9 = ("783ACA0A-790E-4D7F-8451-AA850511C6B9", 4, 0xFFFFFFFFFFFFFFFF, (1,))  # Present_Start
DXGKRNL = ("802EC45A-1E99-4B83-9920-87C98277BA9D", 4, 0x8000000, (215,))  # Present keyword, PresentHistoryDetailed_Start
_SRC = {etw.GUID.of(g).Data1: i for i, (g, *_) in enumerate((DXGI, D3D9, DXGKRNL))}

k32 = ctypes.windll.kernel32


def _qpc() -> int:
    v = ctypes.c_int64()
    k32.QueryPerformanceCounter(ctypes.byref(v))
    return v.value


_freq = ctypes.c_int64()
k32.QueryPerformanceFrequency(ctypes.byref(_freq))
FREQ = _freq.value


class FPS:
    """start() when someone is watching, stop() when nobody is: no ETW session runs in between."""

    def __init__(self):
        self._frames: dict[tuple[int, int], collections.deque] = {}
        self._session: etw.Session | None = None
        self._names: dict[int, str] = {}
        self._lock = threading.Lock()
        self.error = None
        self._retry_at = 0.0

    @property
    def running(self) -> bool:
        return self._session is not None

    def _on_event(self, h) -> None:
        src = _SRC.get(h.ProviderId.Data1)
        if src is None:
            return
        q = self._frames.get((h.ProcessId, src))
        if q is None:
            q = self._frames[(h.ProcessId, src)] = collections.deque(maxlen=1000)
        q.append(h.TimeStamp)

    def start(self) -> None:
        with self._lock:
            if self._session or time.monotonic() < self._retry_at:
                return
            s = etw.Session(SESSION, [DXGI, D3D9, DXGKRNL], self._on_event)
            try:
                s.start()
            except OSError as e:
                if self.error != str(e):
                    log.warning("FPS no disponible: %s", e)
                self.error = str(e)
                self._retry_at = time.monotonic() + 30  # e.g. no admin rights: do not retry every tick
                return
            self._session, self.error = s, None
            log.info("FPS: sesión ETW iniciada")

    def stop(self) -> None:
        with self._lock:
            if self._session:
                self._session.stop()
                self._session = None
                self._frames.clear()
                log.info("FPS: sesión ETW detenida")

    def _name(self, pid: int) -> str | None:
        if pid not in self._names:
            try:
                self._names[pid] = psutil.Process(pid).name()
            except Exception:
                self._names[pid] = None
            if len(self._names) > 256:
                self._names.clear()
        return self._names.get(pid)

    def read(self, fg_pid: int) -> dict:
        if not self._session:
            return {**EMPTY, "fps_ok": False}
        now = _qpc()
        best = None  # (fps, frametime) of the foreground app, from whichever source saw the most frames
        for (pid, _src), q in list(self._frames.items()):
            ts = list(q)
            if not ts or now - ts[-1] > 3 * FREQ:  # app closed or stopped drawing
                self._frames.pop((pid, _src), None)
                continue
            if pid != fg_pid:
                continue
            recent = [t for t in ts if now - t <= FREQ]
            if len(recent) < 2:
                continue
            span = (recent[-1] - recent[0]) / FREQ
            fps = (len(recent) - 1) / span if span > 0 else 0.0
            if best is None or fps > best[0]:
                best = (fps, 1000.0 / fps if fps else None)
        if not best:
            return {**EMPTY, "fps_ok": True}
        return {"fps": round(best[0], 1), "frametime": round(best[1], 2) if best[1] else None,
                "fps_app": self._name(fg_pid), "fps_ok": True}


if __name__ == "__main__":
    import json
    import sys
    import time
    u32 = ctypes.windll.user32
    f = FPS()
    f.start()
    out = []
    for _ in range(4):
        time.sleep(1)
        pid = ctypes.c_ulong()
        u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), ctypes.byref(pid))
        r = f.read(pid.value)
        # also the busiest presenter, to check the counting when the foreground app is idle
        now = _qpc()
        top = sorted(((sum(1 for t in q if now - t <= FREQ), f._name(p), s) for (p, s), q in list(f._frames.items())), reverse=True)[:5]
        out.append({"fg": r, "top": top, "error": f.error})
    f.stop()
    open(sys.argv[1], "w").write(json.dumps(out, indent=1)) if len(sys.argv) > 1 else print(json.dumps(out, indent=1))
