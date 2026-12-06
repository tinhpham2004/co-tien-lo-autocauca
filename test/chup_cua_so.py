"""Chụp cửa sổ có tiêu đề chứa chữ cho trước (kể cả khi bị cửa sổ khác che), lưu PNG và in phân tích.
Dùng: python test/chup_cua_so.py "Cổ Tiên Lộ" ten_anh"""
import ctypes
import json
import sys
from ctypes import wintypes
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac  # noqa: E402

user32, gdi32 = ac.user32, ac.gdi32
tu_khoa, ten = sys.argv[1].lower(), sys.argv[2]
tim = []


@ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
def _duyet(hwnd, _):
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    if user32.IsWindowVisible(hwnd) and tu_khoa in buf.value.lower() \
            and ac.ten_chuong_trinh(hwnd) in ac.CONFIG_MAC_DINH["chuong_trinh_game"]:
        tim.append((hwnd, buf.value))
    return True


user32.EnumWindows(_duyet, 0)
if not tim:
    sys.exit("Không thấy cửa sổ game")
hwnd, td = tim[0]


def chup_pw():
    x, y, w, h = ac.khung_client(hwnd)
    return _chup(w, h)


def _chup(w, h):
    hdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    cu = gdi32.SelectObject(mdc, bmp)
    user32.PrintWindow.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.UINT)
    user32.PrintWindow(hwnd, mdc, 1 | 2)
    bi = ac.BITMAPINFOHEADER(biSize=ctypes.sizeof(ac.BITMAPINFOHEADER), biWidth=w, biHeight=-h, biPlanes=1, biBitCount=32)
    buf = np.empty((h, w, 4), np.uint8)
    gdi32.GetDIBits(mdc, bmp, 0, h, buf.ctypes.data, ctypes.byref(bi), 0)
    gdi32.SelectObject(mdc, cu)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mdc)
    user32.ReleaseDC(None, hdc)
    return buf[:, :, 2::-1].copy()


if len(sys.argv) > 3:  # chụp liên tục: số giây, mỗi bao nhiêu giây
    import time
    tong, moi = float(sys.argv[3]), float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
    thu = Path(__file__).resolve().parent / "anh" / ten
    thu.mkdir(parents=True, exist_ok=True)
    t0, i = time.monotonic(), 0
    while time.monotonic() - t0 < tong:
        anh = chup_pw()
        kq = ac.phan_tich(anh, ac.CONFIG_MAC_DINH)
        ac.luu_png(thu / f"{i:03d}.png", anh[::2, ::2])
        k = kq["keo"]
        print(f"{i:03d} t={time.monotonic()-t0:5.1f} vang={kq['vang']} keo=" +
              (f"{k['mau']} {k['chu']} {k['dem_chu']} nghieng={k['tuong_quan']:+.2f} @({k['x0']},{k['y0']})" if k else "-"),
              flush=True)
        i += 1
        time.sleep(max(0, moi - 0.15))
    sys.exit()
x, y, w, h = ac.khung_client(hwnd)
hdc = user32.GetDC(None)
mdc = gdi32.CreateCompatibleDC(hdc)
bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
cu = gdi32.SelectObject(mdc, bmp)
user32.PrintWindow.argtypes = (wintypes.HWND, ctypes.c_void_p, wintypes.UINT)
user32.PrintWindow(hwnd, mdc, 1 | 2)  # chỉ vùng client, vẽ cả nội dung GPU
bi = ac.BITMAPINFOHEADER(biSize=ctypes.sizeof(ac.BITMAPINFOHEADER), biWidth=w, biHeight=-h, biPlanes=1, biBitCount=32)
buf = np.empty((h, w, 4), np.uint8)
gdi32.GetDIBits(mdc, bmp, 0, h, buf.ctypes.data, ctypes.byref(bi), 0)
gdi32.SelectObject(mdc, cu)
gdi32.DeleteObject(bmp)
gdi32.DeleteDC(mdc)
user32.ReleaseDC(None, hdc)
anh = buf[:, :, 2::-1].copy()
out = Path(__file__).resolve().parent / "anh" / f"{ten}.png"
out.parent.mkdir(exist_ok=True)
ac.luu_png(out, anh)
kq = ac.phan_tich(anh, ac.CONFIG_MAC_DINH)
print(td, anh.shape, "->", out)
print(json.dumps(kq, ensure_ascii=False))
