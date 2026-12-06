"""Keeps `adb reverse tcp:PORT tcp:PORT` alive across cable replugs."""
import asyncio
import logging
import shutil
import subprocess
from pathlib import Path

from .config import ROOT

log = logging.getLogger("adb")


def find_adb(configured: str) -> str | None:
    for c in (configured, ROOT / "tools" / "platform-tools" / "adb.exe"):
        if c and Path(c).is_file():
            return str(c)
    return shutil.which("adb")


async def _run(*args: str) -> str:
    p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
                                             creationflags=subprocess.CREATE_NO_WINDOW)
    out, _ = await p.communicate()
    return out.decode(errors="replace")


async def keep_reverse(adb: str, port: int, state: dict) -> None:
    done: set[str] = set()
    while True:
        try:
            lines = (await _run(adb, "devices")).splitlines()[1:]
            serials = {l.split()[0] for l in lines if l.strip().endswith("device")}
            for s in serials - done:
                out = await _run(adb, "-s", s, "reverse", f"tcp:{port}", f"tcp:{port}")
                if "error" in out.lower():
                    log.warning("adb reverse %s: %s", s, out.strip())
                else:
                    log.info("adb reverse activo en %s -> localhost:%d", s, port)
                    done.add(s)
            done &= serials
            state["devices"] = sorted(serials)
        except Exception as e:
            log.warning("adb: %s", e)
        await asyncio.sleep(3)
