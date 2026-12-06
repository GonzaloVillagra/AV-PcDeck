"""Extract a program's icon (exe/dll/ico) as RGBA PNG via Win32 GDI."""
import ctypes
from ctypes import wintypes

from .png import encode_rgba

u32 = ctypes.WinDLL("user32", use_last_error=True)
g32 = ctypes.WinDLL("gdi32", use_last_error=True)


class ICONINFO(ctypes.Structure):
    _fields_ = [("fIcon", wintypes.BOOL), ("xHotspot", wintypes.DWORD), ("yHotspot", wintypes.DWORD),
                ("hbmMask", wintypes.HBITMAP), ("hbmColor", wintypes.HBITMAP)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


u32.PrivateExtractIconsW.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                     ctypes.POINTER(wintypes.HICON), ctypes.POINTER(wintypes.UINT), wintypes.UINT, wintypes.UINT]
u32.GetIconInfo.argtypes = [wintypes.HICON, ctypes.POINTER(ICONINFO)]
u32.DestroyIcon.argtypes = [wintypes.HICON]
g32.CreateCompatibleDC.restype = wintypes.HDC
g32.CreateCompatibleDC.argtypes = [wintypes.HDC]
g32.GetDIBits.argtypes = [wintypes.HDC, wintypes.HBITMAP, wintypes.UINT, wintypes.UINT, ctypes.c_void_p,
                          ctypes.POINTER(BITMAPINFOHEADER), wintypes.UINT]
g32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
g32.DeleteDC.argtypes = [wintypes.HDC]


def _bits(hdc, hbm, size: int) -> bytes:
    bmi = BITMAPINFOHEADER(biSize=40, biWidth=size, biHeight=-size, biPlanes=1, biBitCount=32, biCompression=0)
    buf = ctypes.create_string_buffer(size * size * 4)
    if not g32.GetDIBits(hdc, hbm, 0, size, buf, ctypes.byref(bmi), 0):
        raise OSError("GetDIBits falló")
    return buf.raw


def extract_png(path: str, index: int = 0, size: int = 128) -> bytes | None:
    hicon = wintypes.HICON()
    icon_id = wintypes.UINT()
    if u32.PrivateExtractIconsW(path, index, size, size, ctypes.byref(hicon), ctypes.byref(icon_id), 1, 0) < 1 or not hicon:
        return None
    info = ICONINFO()
    hdc = g32.CreateCompatibleDC(None)
    try:
        if not u32.GetIconInfo(hicon, ctypes.byref(info)):
            return None
        bgra = bytearray(_bits(hdc, info.hbmColor, size)) if info.hbmColor else None
        if bgra is None:
            return None
        if not any(bgra[3::4]):  # icon without alpha channel: derive alpha from mask
            mask = _bits(hdc, info.hbmMask, size)
            bgra[3::4] = bytes(0 if m else 255 for m in mask[0::4])
        bgra[0::4], bgra[2::4] = bgra[2::4], bgra[0::4]  # BGRA -> RGBA
        return encode_rgba(size, size, bytes(bgra))
    finally:
        if info.hbmColor:
            g32.DeleteObject(info.hbmColor)
        if info.hbmMask:
            g32.DeleteObject(info.hbmMask)
        g32.DeleteDC(hdc)
        u32.DestroyIcon(hicon)
