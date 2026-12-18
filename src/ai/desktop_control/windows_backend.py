"""Windows backend via ctypes/Win32 ONLY (no new third-party deps).
Importable and mock-testable on Linux: all Win32 calls are lazy (inside methods) and go through
`_win32()` which raises on non-Windows. REAL-MACHINE PENDING: screenshot (GDI BitBlt), SendInput
mouse/keyboard have NOT been run on a real Windows machine in this line -- see evidence real-machine list.
"""
from __future__ import annotations
import sys


def _win32():
    if sys.platform != "win32":
        raise RuntimeError("WindowsBackend requires win32 (real-machine pending on Linux)")
    import ctypes
    return ctypes, ctypes.windll.user32, ctypes.windll.gdi32  # type: ignore[attr-defined]


# Win32 constants
VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "enter": 0x0D, "esc": 0x1B, "tab": 0x09, "space": 0x20}
MOUSEEVENTF_MOVE, MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0001, 0x0002, 0x0004
MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, MOUSEEVENTF_WHEEL = 0x0008, 0x0010, 0x0800
KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 0x0002, 0x0004


class WindowsDesktopBackend:
    """Implements DesktopBackend protocol on Windows. All methods REAL-MACHINE PENDING."""

    def mouse_position(self):
        ctypes, user32, _ = _win32()

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        return (int(pt.x), int(pt.y))

    def mouse_move(self, x, y):
        _, user32, _ = _win32()
        user32.SetCursorPos(int(x), int(y))

    def mouse_click(self, x, y, button="left"):
        _, user32, _ = _win32()
        user32.SetCursorPos(int(x), int(y))
        down, up = (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP) if button == "right" else (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP)
        user32.mouse_event(down, 0, 0, 0, 0)
        user32.mouse_event(up, 0, 0, 0, 0)

    def mouse_scroll(self, dx, dy):
        _, user32, _ = _win32()
        user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, int(dy), 0)

    def key_press(self, keys):
        _, user32, _ = _win32()
        codes = [VK[k.lower()] if k.lower() in VK else (ord(k.upper()) if len(k) == 1 else None) for k in keys]
        if any(c is None for c in codes):
            raise ValueError(f"unsupported key in {keys}")
        for c in codes:
            user32.keybd_event(c, 0, 0, 0)
        for c in reversed(codes):
            user32.keybd_event(c, 0, KEYEVENTF_KEYUP, 0)

    def key_text(self, text):
        _, user32, _ = _win32()
        for ch in text:
            user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE, 0)
            user32.keybd_event(0, ord(ch), KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0)

    def screenshot(self) -> bytes:
        """GDI BitBlt of the virtual screen into a BMP byte string. REAL-MACHINE PENDING."""
        ctypes, user32, gdi32 = _win32()
        w, h = user32.GetSystemMetrics(76), user32.GetSystemMetrics(77)  # SM_CXVIRTUALSCREEN/Y
        x, y = user32.GetSystemMetrics(76 + 2), user32.GetSystemMetrics(77 + 2)
        hdc = user32.GetDC(0)
        mem = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
        gdi32.SelectObject(mem, bmp)
        gdi32.BitBlt(mem, 0, 0, w, h, hdc, x, y, 0x00CC0020)  # SRCCOPY
        # Header + pixel buffer via GetDIBits (BITMAPINFO construction kept minimal; real-machine pending).
        buf = ctypes.create_string_buffer(w * h * 4)

        class BIH(ctypes.Structure):
            _fields_ = [("biSize", ctypes.c_ulong), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                        ("biPlanes", ctypes.c_ushort), ("biBitCount", ctypes.c_ushort), ("biCompression", ctypes.c_ulong),
                        ("biSizeImage", ctypes.c_ulong), ("biXPels", ctypes.c_long), ("biYPels", ctypes.c_long),
                        ("biClrUsed", ctypes.c_ulong), ("biClrImportant", ctypes.c_ulong)]
        bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, w * h * 4, 0, 0, 0, 0)
        gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bih), 0)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mem)
        user32.ReleaseDC(0, hdc)
        return b"BMPRAW32:" + bytes(buf)
