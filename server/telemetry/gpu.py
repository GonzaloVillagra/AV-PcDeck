"""GPU metrics straight from the graphics driver, no extra apps:
- AMD: ADLX (amdadlx64.dll ships with Adrenalin).
- NVIDIA: NVML (nvml.dll ships with the GeForce / Studio driver).
`open_gpu()` returns the first one that works, or a reader that reports nothing.

ADLX objects are C structs whose first field points to a table of functions, so they are called by slot index
(slots from the public ADLX SDK headers: ISystem.h and IPerformanceMonitoring.h).
"""
import os
import ctypes
import logging
import threading

log = logging.getLogger("avpcdeck.gpu")
EMPTY = {"gpu_temp": None, "gpu_hotspot": None, "gpu_load": None, "gpu_vram": None, "gpu_vram_gb": None,
         "gpu_power": None, "gpu_fps": None}

_P = ctypes.c_void_p
_RES = ctypes.c_int  # ADLX_RESULT, 0 = ADLX_OK

# vtable slots
SYS_GET_GPUS, SYS_GET_PERF = 1, 9
LIST_SIZE, LIST_AT_GPU = 3, 11
GPU_NAME, GPU_TOTAL_VRAM = 7, 11
PERF_GPU_METRICS, PERF_FPS = 18, 20
M_USAGE, M_TEMP, M_HOTSPOT, M_POWER, M_BOARD_POWER, M_VRAM = 4, 7, 8, 9, 10, 12
FPS_VALUE = 4
RELEASE = 1


def _call(obj, slot, restype, *args):
    """Calls function number `slot` of an ADLX object: obj -> vtable -> fn(obj, *args)."""
    vtbl = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(_P))[0], ctypes.POINTER(_P))
    proto = ctypes.WINFUNCTYPE(restype, _P, *[type(a) if not isinstance(a, ctypes._Pointer) else _P for a in args])
    return proto(vtbl[slot])(obj, *[ctypes.cast(a, _P) if isinstance(a, ctypes._Pointer) else a for a in args])


def _get(obj, slot, ctype):
    v = ctype()
    return v.value if _call(obj, slot, _RES, ctypes.pointer(v)) == 0 else None


def _release(obj):
    if obj:
        _call(obj, RELEASE, ctypes.c_long)


class AmdGpu:
    """One AMD GPU (the one with most VRAM). read() is cheap: the driver keeps the counters."""
    vendor = "AMD"

    def __init__(self):
        self.ok = False
        self.name = None
        self._lock = threading.Lock()
        self._dll = self._sys = self._perf = self._gpu = None
        self._vram_total = None
        try:
            self._open()
        except Exception as e:  # no AMD driver, old driver, other vendor
            log.info("ADLX no disponible: %s", e)

    def _open(self):
        dll = ctypes.CDLL("amdadlx64.dll")
        ver = ctypes.c_uint64()
        dll.ADLXQueryFullVersion.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
        if dll.ADLXQueryFullVersion(ctypes.byref(ver)) != 0:
            raise OSError("ADLXQueryFullVersion")
        sys_ = _P()
        dll.ADLXInitialize.argtypes = [ctypes.c_uint64, ctypes.POINTER(_P)]
        if dll.ADLXInitialize(ver, ctypes.byref(sys_)) != 0 or not sys_:
            raise OSError("ADLXInitialize")
        self._dll, self._sys = dll, sys_
        gpus, perf = _P(), _P()
        if _call(sys_, SYS_GET_GPUS, _RES, ctypes.pointer(gpus)) != 0 or not gpus:
            raise OSError("GetGPUs")
        try:
            for i in range(_call(gpus, LIST_SIZE, ctypes.c_uint)):
                g = _P()
                if _call(gpus, LIST_AT_GPU, _RES, ctypes.c_uint(i), ctypes.pointer(g)) == 0 and g:
                    vram = _get(g, GPU_TOTAL_VRAM, ctypes.c_uint)
                    if self._gpu is None or (vram or 0) > (self._vram_total or 0):  # biggest VRAM = discrete card
                        _release(self._gpu)
                        self._gpu, self._vram_total = g, vram
                    else:
                        _release(g)
        finally:
            _release(gpus)
        if not self._gpu:
            raise OSError("sin GPU AMD")
        if _call(sys_, SYS_GET_PERF, _RES, ctypes.pointer(perf)) != 0 or not perf:
            raise OSError("GetPerformanceMonitoringServices")
        self._perf = perf
        name = ctypes.c_char_p()
        if _call(self._gpu, GPU_NAME, _RES, ctypes.pointer(name)) == 0 and name.value:
            self.name = name.value.decode(errors="replace")
        self.ok = True
        log.info("ADLX: %s, %s MB VRAM", self.name, self._vram_total)

    def read(self) -> dict:
        if not self.ok:
            return dict(EMPTY)
        with self._lock:
            out = dict(EMPTY)
            m = _P()
            if _call(self._perf, PERF_GPU_METRICS, _RES, self._gpu, ctypes.pointer(m)) == 0 and m:
                try:
                    out["gpu_load"] = _get(m, M_USAGE, ctypes.c_double)
                    out["gpu_temp"] = _get(m, M_TEMP, ctypes.c_double)
                    out["gpu_hotspot"] = _get(m, M_HOTSPOT, ctypes.c_double)
                    power = _get(m, M_BOARD_POWER, ctypes.c_double)
                    out["gpu_power"] = power if power else _get(m, M_POWER, ctypes.c_double)
                    used = _get(m, M_VRAM, ctypes.c_int)
                    if used is not None:
                        out["gpu_vram_gb"] = round(used / 1024, 1)
                        if self._vram_total:
                            out["gpu_vram"] = round(used / self._vram_total * 100, 1)
                finally:
                    _release(m)
            f = _P()
            if _call(self._perf, PERF_FPS, _RES, ctypes.pointer(f)) == 0 and f:
                try:
                    fps = _get(f, FPS_VALUE, ctypes.c_int)
                    out["gpu_fps"] = fps if fps and fps > 0 else None
                finally:
                    _release(f)
            for k in ("gpu_load", "gpu_temp", "gpu_hotspot", "gpu_power"):
                if out[k] is not None:
                    out[k] = round(out[k], 1)
            return out


# ---------------------------------------------------------------- NVIDIA (NVML)
class _NvUtil(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class _NvMemory(ctypes.Structure):
    _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]


NVML_TEMPERATURE_GPU = 0
NVML_PATHS = ("nvml.dll", os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "NVIDIA Corporation", "NVSMI", "nvml.dll"))


class NvidiaGpu:
    """One NVIDIA GPU (the one with most VRAM). NVML has no hotspot or FPS counters."""
    vendor = "NVIDIA"

    def __init__(self):
        self.ok = False
        self.name = None
        self._lock = threading.Lock()
        self._nv = self._dev = None
        try:
            self._open()
        except Exception as e:  # no NVIDIA driver
            log.info("NVML no disponible: %s", e)

    def _open(self):
        nv = None
        for path in NVML_PATHS:
            try:
                nv = ctypes.CDLL(path)
                break
            except OSError:
                continue
        if nv is None:
            raise OSError("nvml.dll")
        if nv.nvmlInit_v2() != 0:
            raise OSError("nvmlInit")
        self._nv = nv
        count = ctypes.c_uint()
        if nv.nvmlDeviceGetCount_v2(ctypes.byref(count)) != 0 or not count.value:
            raise OSError("sin GPU NVIDIA")
        best = 0
        for i in range(count.value):
            dev, mem = ctypes.c_void_p(), _NvMemory()
            if nv.nvmlDeviceGetHandleByIndex_v2(i, ctypes.byref(dev)) == 0 and nv.nvmlDeviceGetMemoryInfo(dev, ctypes.byref(mem)) == 0:
                if mem.total > best:
                    best, self._dev = mem.total, dev
        if self._dev is None:
            raise OSError("sin GPU NVIDIA")
        name = ctypes.create_string_buffer(96)
        if nv.nvmlDeviceGetName(self._dev, name, 96) == 0:
            self.name = name.value.decode(errors="replace")
        self.ok = True
        log.info("NVML: %s, %d MB VRAM", self.name, best // 2**20)

    def read(self) -> dict:
        if not self.ok:
            return dict(EMPTY)
        out = dict(EMPTY)
        nv, dev = self._nv, self._dev
        with self._lock:
            temp, util, mem, mw = ctypes.c_uint(), _NvUtil(), _NvMemory(), ctypes.c_uint()
            if nv.nvmlDeviceGetTemperature(dev, NVML_TEMPERATURE_GPU, ctypes.byref(temp)) == 0:
                out["gpu_temp"] = float(temp.value)
            if nv.nvmlDeviceGetUtilizationRates(dev, ctypes.byref(util)) == 0:
                out["gpu_load"] = float(util.gpu)
            if nv.nvmlDeviceGetMemoryInfo(dev, ctypes.byref(mem)) == 0 and mem.total:
                out["gpu_vram_gb"] = round(mem.used / 2**30, 1)
                out["gpu_vram"] = round(mem.used / mem.total * 100, 1)
            if nv.nvmlDeviceGetPowerUsage(dev, ctypes.byref(mw)) == 0:
                out["gpu_power"] = round(mw.value / 1000, 1)
        return out


class NoGpu:
    """Turned off in settings, or no supported GPU: always reports nothing."""
    ok, name, vendor = False, None, None

    def read(self) -> dict:
        return dict(EMPTY)


def open_gpu(enabled: bool = True):
    if not enabled:
        return NoGpu()
    for cls in (AmdGpu, NvidiaGpu):
        g = cls()
        if g.ok:
            return g
    return NoGpu()


if __name__ == "__main__":
    import json
    import time
    logging.basicConfig(level=logging.INFO)
    g = open_gpu()
    for _ in range(3):
        print(json.dumps(g.read()))
        time.sleep(1)
