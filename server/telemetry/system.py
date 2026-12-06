import time

import psutil

psutil.cpu_percent(interval=None)
_last_net = (time.monotonic(), psutil.net_io_counters())


def read() -> dict:
    global _last_net
    vm = psutil.virtual_memory()
    now, net = time.monotonic(), psutil.net_io_counters()
    t0, n0 = _last_net
    dt = max(now - t0, 1e-3)
    _last_net = (now, net)
    freq = psutil.cpu_freq()
    return {
        "cpu": round(psutil.cpu_percent(interval=None), 1),
        "cpu_mhz": round(freq.current) if freq else None,
        "ram_used": round(vm.used / 2**30, 1),
        "ram_total": round(vm.total / 2**30, 1),
        "ram_pct": round(vm.percent, 1),
        "net_down": round((net.bytes_recv - n0.bytes_recv) / dt),
        "net_up": round((net.bytes_sent - n0.bytes_sent) / dt),
    }
