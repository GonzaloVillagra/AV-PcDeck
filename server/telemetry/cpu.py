"""CPU temperature and power, read in-process with LibreHardwareMonitorLib (tools/lhm) through pythonnet.

Only the CPU is opened (no GPU, disks, RAM, motherboard, network...): it is the one thing Windows does not expose
to normal programs on Ryzen, and LibreHardwareMonitorLib reads it with its driver. Needs administrator rights,
which the AVPcDeck task already has.
"""
import logging
import sys
import threading
from pathlib import Path

log = logging.getLogger("avpcdeck.cpu")
LIB_DIR = Path(__file__).resolve().parents[2] / "tools" / "lhm"
EMPTY = {"cpu_temp": None, "cpu_power": None}
TEMP_PREFER = ("Core (Tctl/Tdie)", "Tctl/Tdie", "CPU Package", "Package", "Core Average", "CCD1 (Tdie)")
POWER_PREFER = ("Package", "CPU Package", "Core (SVI2 TFN)")


def _first(sensors: dict, prefer) -> float | None:
    for name in prefer:
        for n, v in sensors.items():
            if name.lower() in n.lower() and v:  # 0 = not read (no admin rights / no driver)
                return v
    return None


class CPU:
    def __init__(self):
        self.ok = False
        self.name = None
        self._lock = threading.Lock()
        self._pc = self._hw = None
        try:
            self._open()
        except Exception as e:
            log.warning("CPU (LibreHardwareMonitorLib) no disponible: %s", e)

    def _open(self):
        if not (LIB_DIR / "LibreHardwareMonitorLib.dll").exists():
            raise FileNotFoundError(LIB_DIR / "LibreHardwareMonitorLib.dll")
        from pythonnet import load
        load("netfx")
        import clr  # noqa: E402  (available after load)

        sys.path.append(str(LIB_DIR))
        clr.AddReference(str(LIB_DIR / "LibreHardwareMonitorLib.dll"))
        from LibreHardwareMonitor.Hardware import Computer, HardwareType  # type: ignore

        pc = Computer()
        pc.IsCpuEnabled = True  # everything else stays off
        pc.Open()
        self._pc = pc
        self._hw = next((h for h in pc.Hardware if h.HardwareType == HardwareType.Cpu), None)
        if self._hw is None:
            raise OSError("CPU no encontrado")
        self.name = str(self._hw.Name)
        self.ok = True
        log.info("CPU: %s", self.name)

    def read(self) -> dict:
        if not self.ok:
            return dict(EMPTY)
        with self._lock:
            self._hw.Update()
            temps, power = {}, {}
            for s in self._hw.Sensors:
                kind = str(s.SensorType)
                v = None if s.Value is None else float(s.Value)
                if kind == "Temperature":
                    temps[str(s.Name)] = v
                elif kind == "Power":
                    power[str(s.Name)] = v
        t = _first(temps, TEMP_PREFER)
        if t is None:
            t = max((v for v in temps.values() if v), default=None)
        p = _first(power, POWER_PREFER)
        return {"cpu_temp": None if t is None else round(t, 1), "cpu_power": None if p is None else round(p, 1)}

    def close(self):
        if self._pc is not None:
            try:
                self._pc.Close()
            except Exception:
                pass
            self._pc = None
            self.ok = False


if __name__ == "__main__":
    import json
    import time
    logging.basicConfig(level=logging.INFO)
    c = CPU()
    out = []
    for _ in range(3):
        out.append(c.read())
        time.sleep(1)
    if c.ok:
        out.append({s.Name: (str(s.SensorType), s.Value) for s in c._hw.Sensors})
    c.close()
    print(json.dumps(out, default=str))
