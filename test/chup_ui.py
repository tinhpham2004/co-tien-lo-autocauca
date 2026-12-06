"""Chụp cửa sổ có tiêu đề chứa chữ cho trước (không lọc chương trình). Dùng: python test/chup_ui.py "Auto câu cá" ten"""
import ctypes, sys
from ctypes import wintypes
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac
u, g = ac.user32, ac.gdi32
tim = []
@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def duyet(h, _):
    n = u.GetWindowTextLengthW(h); b = ctypes.create_unicode_buffer(n + 1); u.GetWindowTextW(h, b, n + 1)
    if u.IsWindowVisible(h) and sys.argv[1].lower() in b.value.lower(): tim.append(h)
    return True
u.EnumWindows(duyet, 0)
h = tim[0]
r = wintypes.RECT(); u.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT)); u.GetWindowRect(h, ctypes.byref(r))
w, hh = r.right - r.left, r.bottom - r.top
dc = u.GetDC(None); m = g.CreateCompatibleDC(dc); bmp = g.CreateCompatibleBitmap(dc, w, hh); g.SelectObject(m, bmp)
u.PrintWindow.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.UINT); u.PrintWindow(h, m, 2)
bi = ac.BITMAPINFOHEADER(biSize=ctypes.sizeof(ac.BITMAPINFOHEADER), biWidth=w, biHeight=-hh, biPlanes=1, biBitCount=32)
buf = np.empty((hh, w, 4), np.uint8); g.GetDIBits(m, bmp, 0, hh, buf.ctypes.data, ctypes.byref(bi), 0)
out = Path(__file__).resolve().parent / "anh" / f"{sys.argv[2]}.png"; ac.luu_png(out, buf[:, :, 2::-1].copy()); print(out)
