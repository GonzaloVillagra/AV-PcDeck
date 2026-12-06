"""Keyboard shortcuts via Win32 SendInput."""
import ctypes
import struct
import time
from ctypes import wintypes

from .i18n import Problem

user32 = ctypes.WinDLL("user32", use_last_error=True)

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _U(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _U)]


VK = {
    "ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B,
    "enter": 0x0D, "return": 0x0D, "esc": 0x1B, "escape": 0x1B, "space": 0x20, "tab": 0x09,
    "backspace": 0x08, "delete": 0x2E, "del": 0x2E, "insert": 0x2D, "home": 0x24, "end": 0x23,
    "printscreen": 0x2C, "prtsc": 0x2C, "pageup": 0x21, "pagedown": 0x22, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
    "numpad0": 0x60, "numpad1": 0x61, "numpad2": 0x62, "numpad3": 0x63, "numpad4": 0x64,
    "numpad5": 0x65, "numpad6": 0x66, "numpad7": 0x67, "numpad8": 0x68, "numpad9": 0x69,
    "multiply": 0x6A, "add": 0x6B, "subtract": 0x6D, "decimal": 0x6E, "divide": 0x6F,
    "play_pause": 0xB3, "next": 0xB0, "prev": 0xB1, "stop": 0xB2,
    "vol_mute": 0xAD, "vol_down": 0xAE, "vol_up": 0xAF,
    "oem_1": 0xBA, "oem_2": 0xBF, "oem_3": 0xC0, "oem_4": 0xDB, "oem_5": 0xDC, "oem_6": 0xDD, "oem_7": 0xDE,
    ",": 0xBC, ".": 0xBE, "-": 0xBD, "+": 0xBB, "=": 0xBB, ";": 0xBA, "/": 0xBF, "[": 0xDB, "]": 0xDD,
}
VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})
EXTENDED = {0x2E, 0x2D, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0x6F, 0x5B,
            0xB3, 0xB0, 0xB1, 0xB2, 0xAD, 0xAE, 0xAF}


def _vk(name: str) -> int:
    n = name.strip().lower()
    if n in VK:
        return VK[n]
    if len(n) == 1 and (n.isalpha() or n.isdigit()):
        return ord(n.upper())
    raise Problem("Tecla desconocida: {key}", key=repr(name))


def validate_keys(spec: str | list[str]) -> None:
    """Raises ValueError if any key in a combo (or list of combos) is unknown."""
    for combo in [spec] if isinstance(spec, str) else spec:
        for k in str(combo).split("+"):
            if k.strip():
                _vk(k)


def _event(vk: int, up: bool) -> INPUT:
    flags = (KEYEVENTF_KEYUP if up else 0) | (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0)
    scan = user32.MapVirtualKeyW(vk, 0)
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0))


def send_combo(combo: str) -> None:
    """'ctrl+shift+r' -> press all in order, release in reverse."""
    vks = [_vk(k) for k in combo.split("+") if k.strip()] if combo.strip() != "+" else [VK["+"]]
    seq = [_event(v, False) for v in vks] + [_event(v, True) for v in reversed(vks)]
    arr = (INPUT * len(seq))(*seq)
    if user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT)) != len(seq):
        raise OSError(ctypes.get_last_error(), "SendInput falló")


KEYEVENTF_UNICODE = 0x0004


def send_text(text: str) -> None:
    """Types text exactly as given, independent of the keyboard layout."""
    seq = []
    for ch in text:
        for unit in struct.unpack(f"<{len(ch.encode('utf-16-le')) // 2}H", ch.encode("utf-16-le")):
            for up in (False, True):
                seq.append(INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=0, wScan=unit,
                                 dwFlags=KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0), time=0, dwExtraInfo=0)))
    if seq:
        arr = (INPUT * len(seq))(*seq)
        user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))


def send_keys(keys: str | list[str]) -> None:
    """A single combo, or a list of combos sent in sequence."""
    for i, combo in enumerate([keys] if isinstance(keys, str) else keys):
        if i:
            time.sleep(0.03)
        send_combo(combo)
