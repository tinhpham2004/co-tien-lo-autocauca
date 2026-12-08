"""Auto câu cá Cổ Tiên Lộ: nhìn màu trên màn hình, bấm phím F / R / A / D như người chơi.

Không đọc bộ nhớ game, không sửa gói tin, không đụng tới mạng. Tool chỉ chụp phần cửa sổ game
đang ở trước rồi gửi phím bằng SendInput của Windows. Game không ở trước thì tool tạm dừng và nhả hết phím.

Vòng câu:
  1. Bấm F thả câu (phải đứng sát mép nước, đã có mồi).
  2. Chờ nút GIẬT đổi sang hình vàng chói (cá cắn) rồi bấm F.
  3. Khung "Kéo cá" hiện bên phải: giữ R để cuốn dây.
     - Thanh lực căng đỏ, hoặc chữ đỏ "Cá vùng! Nhả dây!": nhả R.
     - Chữ vàng nâu "Cá sắp vùng…": nhả R nếu dây đã căng.
     - Chữ xanh dương "Cá lao sang …": giữ A hoặc D, tùy bóng cá nghiêng bên nào.
  4. Khung kéo tắt thì nghỉ vài giây rồi thả câu lại.

Chạy:  python autocauca.py                 (F8 bật/tắt, F9 chụp ảnh chẩn đoán, F10 thoát)
       python autocauca.py --chan-doan     (chỉ nhìn và ghi log, không bấm phím nào)
       python autocauca.py --phan-tich anh.png   (phân tích một ảnh F9 đã chụp)
"""
import argparse
import ctypes
import json
import logging
import random
import struct
import sys
import time
import zlib
from ctypes import wintypes
from logging.handlers import RotatingFileHandler
from pathlib import Path

import numpy as np

if sys.platform != "win32":
    sys.exit("Chỉ chạy trên Windows.")

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
try:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))  # PER_MONITOR_AWARE_V2
except Exception:
    pass

# ---------------------------------------------------------------- SendInput
ULONG_PTR = ctypes.c_size_t
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP, KEYEVENTF_SCANCODE = 0x0002, 0x0008


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wintypes.DWORD), ("wParamL", wintypes.WORD), ("wParamH", wintypes.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
user32.SendInput.restype = wintypes.UINT
user32.MapVirtualKeyW.argtypes = (wintypes.UINT, wintypes.UINT)
user32.MapVirtualKeyW.restype = wintypes.UINT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.OpenInputDesktop.restype = wintypes.HANDLE
user32.OpenInputDesktop.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
user32.SwitchDesktop.argtypes = (wintypes.HANDLE,)
user32.CloseDesktop.argtypes = (wintypes.HANDLE,)
user32.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
user32.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
user32.GetClientRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
user32.ClientToScreen.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.POINT))
user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.IsIconic.argtypes = (wintypes.HWND,)
user32.GetDC.argtypes = (wintypes.HWND,)
user32.GetDC.restype = ctypes.c_void_p
user32.ReleaseDC.argtypes = (wintypes.HWND, ctypes.c_void_p)
gdi32.CreateCompatibleDC.argtypes = (ctypes.c_void_p,)
gdi32.CreateCompatibleDC.restype = ctypes.c_void_p
gdi32.CreateCompatibleBitmap.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
gdi32.CreateCompatibleBitmap.restype = ctypes.c_void_p
gdi32.SelectObject.argtypes = (ctypes.c_void_p, ctypes.c_void_p)
gdi32.SelectObject.restype = ctypes.c_void_p
gdi32.BitBlt.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         ctypes.c_void_p, ctypes.c_int, ctypes.c_int, wintypes.DWORD)
gdi32.GetDIBits.argtypes = (ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT, wintypes.UINT,
                            ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT)
gdi32.DeleteObject.argtypes = (ctypes.c_void_p,)
gdi32.DeleteDC.argtypes = (ctypes.c_void_p,)

VK = {"F": 0x46, "R": 0x52, "A": 0x41, "D": 0x44, "SPACE": 0x20, "BACK": 0x08, "ESC": 0x1B, "ENTER": 0x0D}
for _i in range(1, 13):
    VK[f"F{_i}"] = 0x70 + _i - 1


def vk_cua(ten):
    t = str(ten).strip().upper()
    if t in VK:
        return VK[t]
    if len(t) == 1 and (t.isdigit() or "A" <= t <= "Z"):
        return ord(t)
    raise ValueError(f"Không hiểu tên phím: {ten!r}")


def _gui_phim(vk, len_):
    inp = INPUT(type=INPUT_KEYBOARD)
    scan = user32.MapVirtualKeyW(vk, 0)
    inp.ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if len_ else 0),
                        time=0, dwExtraInfo=0)
    if user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)) != 1:
        raise OSError(f"SendInput lỗi {ctypes.get_last_error()}")


class BanPhim:
    """Giữ / nhả phím, nhớ phím nào đang giữ để nhả hết khi cần."""

    def __init__(self, that=True):
        self.that = that  # False: chế độ chẩn đoán, không gửi gì
        self.dang_giu = set()

    def giu(self, ten, co):
        if co and ten not in self.dang_giu:
            self.dang_giu.add(ten)
            if self.that:
                _gui_phim(vk_cua(ten), False)
        elif not co and ten in self.dang_giu:
            self.dang_giu.discard(ten)
            if self.that:
                _gui_phim(vk_cua(ten), True)

    def bam(self, ten, giu_ms=(50, 100)):
        if self.that:
            _gui_phim(vk_cua(ten), False)
            time.sleep(random.uniform(*giu_ms) / 1000)
            _gui_phim(vk_cua(ten), True)

    def nha_het(self):
        for t in list(self.dang_giu):
            self.giu(t, False)


class NutNhan:
    def __init__(self, ten):
        self.ten, self.vk, self.truoc = ten, vk_cua(ten), False

    def vua_nhan(self):
        dang = bool(user32.GetAsyncKeyState(self.vk) & 0x8000)
        moi = dang and not self.truoc
        self.truoc = dang
        return moi


# ---------------------------------------------------------------- cửa sổ và chụp
def cua_so_truoc():
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None, ""
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return hwnd, buf.value


class DEVMODEW(ctypes.Structure):
    _fields_ = [("dmDeviceName", wintypes.WCHAR * 32), ("dmSpecVersion", wintypes.WORD), ("dmDriverVersion", wintypes.WORD),
                ("dmSize", wintypes.WORD), ("dmDriverExtra", wintypes.WORD), ("dmFields", wintypes.DWORD),
                ("dmPositionX", wintypes.LONG), ("dmPositionY", wintypes.LONG), ("dmDisplayOrientation", wintypes.DWORD),
                ("dmDisplayFixedOutput", wintypes.DWORD), ("dmColor", ctypes.c_short), ("dmDuplex", ctypes.c_short),
                ("dmYResolution", ctypes.c_short), ("dmTTOption", ctypes.c_short), ("dmCollate", ctypes.c_short),
                ("dmFormName", wintypes.WCHAR * 32), ("dmLogPixels", wintypes.WORD), ("dmBitsPerPel", wintypes.DWORD),
                ("dmPelsWidth", wintypes.DWORD), ("dmPelsHeight", wintypes.DWORD), ("dmDisplayFlags", wintypes.DWORD),
                ("dmDisplayFrequency", wintypes.DWORD), ("dmICMMethod", wintypes.DWORD), ("dmICMIntent", wintypes.DWORD),
                ("dmMediaType", wintypes.DWORD), ("dmDitherType", wintypes.DWORD), ("dmReserved1", wintypes.DWORD),
                ("dmReserved2", wintypes.DWORD), ("dmPanningWidth", wintypes.DWORD), ("dmPanningHeight", wintypes.DWORD)]


user32.EnumDisplaySettingsW.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(DEVMODEW))
user32.ChangeDisplaySettingsW.argtypes = (ctypes.POINTER(DEVMODEW), wintypes.DWORD)


def _che_do(i):
    m = DEVMODEW()
    m.dmSize = ctypes.sizeof(DEVMODEW)
    return m if user32.EnumDisplaySettingsW(None, i, ctypes.byref(m)) else None


def dat_do_phan_giai(rong, cao, that=True):
    """Đặt màn hình về chế độ lớn nhất không vượt quá rong x cao (thường chính là rong x cao).
    Dùng khi VPS vừa chuyển về màn hình console (sau tscon): console thường chỉ 1024x768, game co nhỏ, tool nhận sai.
    Trả về chuỗi mô tả việc đã làm, hoặc None nếu màn hình đã đúng cỡ."""
    hien = _che_do(0xFFFFFFFF)  # ENUM_CURRENT_SETTINGS
    if not hien:
        return None
    tot, i = None, 0
    while (m := _che_do(i)) is not None:
        i += 1
        if (m.dmPelsWidth <= rong and m.dmPelsHeight <= cao and m.dmBitsPerPel == hien.dmBitsPerPel
                and (tot is None or m.dmPelsWidth * m.dmPelsHeight > tot.dmPelsWidth * tot.dmPelsHeight)):
            tot = m
    cu = f"{hien.dmPelsWidth}x{hien.dmPelsHeight}"
    if tot is None:
        return f"màn hình {cu}, card màn hình không có chế độ nào vừa {rong}x{cao}"
    if (tot.dmPelsWidth, tot.dmPelsHeight) == (hien.dmPelsWidth, hien.dmPelsHeight):
        return None
    moi = f"{tot.dmPelsWidth}x{tot.dmPelsHeight}"
    if not that:
        return f"(thử) sẽ đổi {cu} -> {moi}"
    tot.dmFields = 0x80000 | 0x100000  # DM_PELSWIDTH | DM_PELSHEIGHT
    kq = user32.ChangeDisplaySettingsW(ctypes.byref(tot), 0)  # 0 = chỉ đổi tạm, không lưu
    return f"đổi độ phân giải {cu} -> {moi}" + ("" if kq == 0 else f" KHÔNG được (mã {kq})")


def man_hinh_khoa():
    """True khi phiên Windows bị khóa hoặc Remote Desktop đã ngắt (không dùng tscon):
    lúc đó chụp màn hình ra đen và SendInput không tới game."""
    h = user32.OpenInputDesktop(0, False, 0x0100)  # DESKTOP_SWITCHDESKTOP
    if not h:
        return True
    try:
        return not user32.SwitchDesktop(h)
    finally:
        user32.CloseDesktop(h)


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                ctypes.POINTER(wintypes.DWORD))
kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)


def ten_chuong_trinh(hwnd):
    """Tên file chương trình sở hữu cửa sổ, vd. 'brave.exe' (chữ thường)."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    hp = kernel32.OpenProcess(0x1000, False, pid.value)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not hp:
        return ""
    try:
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        if not kernel32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n)):
            return ""
        return Path(buf.value).name.lower()
    finally:
        kernel32.CloseHandle(hp)


def khung_client(hwnd):
    """(x, y, rộng, cao) vùng trong cửa sổ, tính theo toạ độ màn hình."""
    r = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(r)):
        return None
    p = wintypes.POINT(0, 0)
    user32.ClientToScreen(hwnd, ctypes.byref(p))
    return p.x, p.y, r.right - r.left, r.bottom - r.top


def tim_cua_so_game(cfg):
    """Cửa sổ game (kể cả khi không ở trước), hoặc None."""
    tu_khoa = [s.lower() for s in cfg["cua_so_game"]]
    bo_qua = [s.lower() for s in cfg["cua_so_bo_qua"]]
    ct = {s.lower() for s in cfg["chuong_trinh_game"]}
    tim = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def duyet(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        td = buf.value.lower()
        if user32.IsWindowVisible(hwnd) and any(k in td for k in tu_khoa) and not any(k in td for k in bo_qua) \
                and ten_chuong_trinh(hwnd) in ct:
            tim.append(hwnd)
        return True

    user32.EnumWindows(duyet, 0)
    return tim[0] if tim else None


def dua_len_truoc(hwnd):
    """Windows chỉ cho đổi cửa sổ trước khi vừa có phím bấm: bấm-nhả F24 rồi mới gọi.
    (Không dùng Alt: Alt làm trình duyệt chuyển focus lên thanh menu, phím sau đó không vào game.)"""
    _gui_phim(0x87, False)
    _gui_phim(0x87, True)
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)


MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP = 0x0002, 0x0004
user32.SetCursorPos.argtypes = (ctypes.c_int, ctypes.c_int)


def bam_chuot(hwnd, x, y):
    """Bấm chuột trái tại (x, y) trong vùng client: tỉ lệ 0..1 hoặc pixel (> 1)."""
    cx, cy, w, h = khung_client(hwnd)
    px = cx + (x * w if x <= 1 else x)
    py = cy + (y * h if y <= 1 else y)
    user32.SetCursorPos(int(px), int(py))
    time.sleep(random.uniform(0.06, 0.12))
    for co in (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP):
        inp = INPUT(type=0)  # INPUT_MOUSE
        inp.mi = MOUSEINPUT(dx=0, dy=0, mouseData=0, dwFlags=co, time=0, dwExtraInfo=0)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(random.uniform(0.04, 0.09))


def go_chu(chu):
    """Gõ chữ thường không dấu (a-z, 0-9, dấu cách)."""
    for ch in chu.upper():
        vk = 0x20 if ch == " " else vk_cua(ch)
        _gui_phim(vk, False)
        time.sleep(random.uniform(0.03, 0.07))
        _gui_phim(vk, True)
        time.sleep(random.uniform(0.04, 0.1))


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def chup(x, y, w, h):
    """Chụp một vùng màn hình, trả về mảng RGB (cao, rộng, 3) uint8."""
    w, h = max(1, int(w)), max(1, int(h))
    hdc = user32.GetDC(None)
    mdc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    cu = gdi32.SelectObject(mdc, bmp)
    try:
        gdi32.BitBlt(mdc, 0, 0, w, h, hdc, int(x), int(y), 0x00CC0020)  # SRCCOPY
        bi = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=w, biHeight=-h,
                              biPlanes=1, biBitCount=32, biCompression=0)
        buf = np.empty((h, w, 4), np.uint8)
        gdi32.GetDIBits(mdc, bmp, 0, h, buf.ctypes.data, ctypes.byref(bi), 0)
    finally:
        gdi32.SelectObject(mdc, cu)
        gdi32.DeleteObject(bmp)
        gdi32.DeleteDC(mdc)
        user32.ReleaseDC(None, hdc)
    return buf[:, :, 2::-1].copy()  # BGRA -> RGB


def luu_png(path, rgb):
    h, w, _ = rgb.shape
    raw = np.concatenate([np.zeros((h, 1), np.uint8), rgb.reshape(h, w * 3)], axis=1).tobytes()

    def khuc(loai, data):
        return struct.pack(">I", len(data)) + loai + data + struct.pack(">I", zlib.crc32(loai + data) & 0xFFFFFFFF)

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + khuc(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                           + khuc(b"IDAT", zlib.compress(raw, 6)) + khuc(b"IEND", b""))


def doc_png(path):
    """Đọc PNG RGB 8 bit (đủ cho ảnh F9 của tool và ảnh chụp màn hình thường)."""
    data = Path(path).read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "Không phải file PNG"
    i, idat, w = 8, b"", 0
    while i < len(data):
        n = struct.unpack(">I", data[i:i + 4])[0]
        loai, d = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        if loai == b"IHDR":
            w, h, bit, mau = struct.unpack(">IIBB", d[:10])
            assert bit == 8 and mau in (2, 6), "Chỉ đọc PNG RGB / RGBA 8 bit"
            kenh = 3 if mau == 2 else 4
        elif loai == b"IDAT":
            idat += d
        i += 12 + n
    raw = np.frombuffer(zlib.decompress(idat), np.uint8).reshape(h, 1 + w * kenh)
    out = np.zeros((h, w * kenh), np.int32)
    for y in range(h):
        f, dong = raw[y, 0], raw[y, 1:].astype(np.int32)
        truoc = out[y - 1] if y else np.zeros(w * kenh, np.int32)
        if f == 0:
            out[y] = dong
        elif f == 2:
            out[y] = (dong + truoc) & 255
        else:  # 1, 3, 4: lọc theo điểm bên trái, phải làm từng điểm
            r = np.zeros(w * kenh, np.int32)
            for x in range(w * kenh):
                a = r[x - kenh] if x >= kenh else 0
                b = truoc[x]
                c = truoc[x - kenh] if x >= kenh else 0
                if f == 1:
                    p = a
                elif f == 3:
                    p = (a + b) // 2
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                r[x] = (dong[x] + p) & 255
            out[y] = r
    return out.reshape(h, w, kenh)[:, :, :3].astype(np.uint8)


# ---------------------------------------------------------------- nhận diện
# Màu lấy từ mã giao diện của game (chữ và thanh đều là màu đặc).
MAU_CANG = {"xanh": (0x4F, 0xC0, 0x8D), "vang": (0xF2, 0xC1, 0x4E), "do": (0xE2, 0x55, 0x3F)}
MAU_CHU = {"vung": (0xB3, 0x26, 0x1E),   # "Cá vùng! Nhả dây!"
           "bao": (0x8A, 0x5A, 0x08),    # "Cá sắp vùng…"
           "lao": (0x1D, 0x57, 0x88),    # "Cá lao sang phải / trái, kéo cần sang …"
           "met": (0x2E, 0x6B, 0x3F)}    # "Cá đã mệt, cuốn nhanh!"


def gan_mau(anh16, rgb, sai):
    return (np.abs(anh16 - np.array(rgb, np.int16)).max(axis=2) <= sai)


def cat_vung(anh, vung):
    """vung = [x0, y0, x1, y1] theo tỉ lệ 0..1 của ảnh."""
    h, w = anh.shape[:2]
    x0, y0, x1, y1 = vung
    return anh[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)], int(x0 * w), int(y0 * h)


def dem_nut_giat(anh):
    """Số điểm vàng chói (tia nắng trên nút GIẬT khi cá cắn). Nút phao lúc chờ không có màu này.
    Đếm trên ảnh thu nửa cho nhanh, rồi nhân 4 để ra số điểm ở ảnh gốc."""
    a = anh[::2, ::2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return 4 * int(((r >= 220) & (g >= 165) & (b <= 120) & (r.astype(np.int16) - b >= 120)).sum())


def _khoang_dai_nhat(mang_bool):
    """(đầu, cuối) của đoạn True liên tiếp dài nhất trong mảng 1 chiều, hoặc None."""
    tot, dau, i = None, None, 0
    for i, v in enumerate(list(mang_bool) + [False]):
        if v and dau is None:
            dau = i
        elif not v and dau is not None:
            if tot is None or i - dau > tot[1] - tot[0] + 1:
                tot = (dau, i - 1)
            dau = None
    return tot


def tim_khung_keo(anh, sai_mau=14):
    """Tìm thanh lực căng trong ảnh. Trả về dict hoặc None nếu không thấy khung kéo cá.
    Dò trên ảnh thu nửa cho nhanh, toạ độ trả về theo ảnh gốc."""
    a = anh[::2, ::2].astype(np.int16)
    mat = {ten: gan_mau(a, rgb, sai_mau) for ten, rgb in MAU_CANG.items()}
    tong = mat["xanh"] | mat["vang"] | mat["do"]
    dong = tong.sum(axis=1)
    if dong.max(initial=0) < 2:
        return None
    # các dòng liền nhau có màu thanh căng
    kq = None
    for y0, y1 in _cac_doan(dong >= 2):
        cao = y1 - y0 + 1
        if not 2 <= cao <= 20:
            continue
        cot = tong[y0:y1 + 1].sum(axis=0) >= max(2, cao // 2)
        doan = _khoang_dai_nhat(cot)
        if not doan:
            continue
        x0, x1 = doan
        diem = int(tong[y0:y1 + 1, x0:x1 + 1].sum())
        if kq is None or diem > kq["diem"]:
            kq = {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "diem": diem}
    if kq is None or kq["diem"] < 4:
        return None
    o = (slice(kq["y0"], kq["y1"] + 1), slice(kq["x0"], kq["x1"] + 1))
    kq["mau"] = max(MAU_CANG, key=lambda t: int(mat[t][o].sum()))
    for k in ("x0", "y0"):
        kq[k] *= 2
    for k in ("x1", "y1"):
        kq[k] = kq[k] * 2 + 1
    kq["cao"] = kq["y1"] - kq["y0"] + 1 + 2  # 2 dòng trên cùng bị vệt sáng che
    return kq


def _cac_doan(mang_bool):
    doan, dau = [], None
    for i, v in enumerate(list(mang_bool) + [False]):
        if v and dau is None:
            dau = i
        elif not v and dau is not None:
            doan.append((dau, i - 1))
            dau = None
    return doan


def do_luc_cang(anh, thanh):
    """Lực căng 0..1 = độ dài phần màu / độ dài cả thanh.

    Màu thanh trong game đổi dần (thử thật 06/12: 54% ra màu vàng chanh), nên không đọc màu mà đo độ dài.
    Thanh có vạch trắng ở mốc 80%; phần trống của thanh màu nâu đen."""
    H, W = anh.shape[:2]
    y = min(H - 1, (thanh["y0"] + thanh["y1"]) // 2 + 1)
    x0 = thanh["x0"]
    dong = anh[y, x0:min(W, x0 + int(14 * thanh["cao"]))].astype(np.int16)
    if len(dong) < 10:
        return None
    toi = (dong[:, 0] < 90) & (dong[:, 1] < 55) & (dong[:, 2] < 30)
    trang = np.nonzero(dong.min(axis=1) > 200)[0]
    trang = trang[trang >= 5]
    if not len(trang):
        return None
    # Thanh thật: vạch trắng cách đầu thanh ~9–10 lần chiều cao thanh. Vệt nhận nhầm cạnh bản đồ nhỏ chỉ ~6 (thử thật 06/12).
    if trang[0] < 7.5 * thanh["cao"]:
        return None
    dai = trang[0] / 0.8
    het_mau = len(dong)
    for i in range(len(toi) - 2):
        if toi[i] and toi[i + 1] and toi[i + 2]:
            het_mau = i
            break
    return float(min(1.0, het_mau / dai))


def doc_khung_keo(anh, thanh, sai_chu=34):
    """Từ vị trí thanh lực căng, đọc chữ trạng thái (dưới thanh) và độ nghiêng bóng cá (trên thanh).

    Kích thước suy ra từ chiều cao thanh h (theo bố cục khung trong game):
      khung rộng ~16h, thanh bắt đầu cách mép trái khung ~2,8h,
      chữ trạng thái nằm dưới thanh từ ~0,9h tới ~2,8h, dải nước có bóng cá ở trên thanh từ ~6,4h tới ~2,5h.
    """
    H, W = anh.shape[:2]
    h = thanh["cao"]
    x_trai = max(0, int(thanh["x0"] - 3.0 * h))
    x_phai = min(W, int(thanh["x0"] + 13.6 * h))

    # chữ trạng thái
    y0, y1 = int(thanh["y1"] + 0.9 * h), int(thanh["y1"] + 2.8 * h)
    vung_chu = anh[max(0, y0):min(H, y1), x_trai:x_phai].astype(np.int16)
    dem = {ten: int(gan_mau(vung_chu, rgb, sai_chu).sum()) if vung_chu.size else 0 for ten, rgb in MAU_CHU.items()}
    chu = max(dem, key=dem.get)
    if dem[chu] < 6:
        chu = "khac"

    # bóng cá: xanh đen, khác nước (xanh sáng) và gỗ (nâu)
    y0, y1 = int(thanh["y0"] - 6.4 * h), int(thanh["y0"] - 2.5 * h)
    nuoc = anh[max(0, y0):max(0, y1), x_trai:x_phai].astype(np.int16)
    tuong_quan, so_diem, vien_br = 0.0, 0, None
    if nuoc.size:
        r, g, b = nuoc[..., 0], nuoc[..., 1], nuoc[..., 2]
        ca = (r <= 45) & (g <= 75) & (b <= 75) & (g - r >= 10) & (b - r >= 10)
        diem = _khoi_lon_nhat(ca)  # bóng cá là khối liền lớn nhất; bỏ các vệt tối lẻ ở mép gỗ
        so_diem = len(diem)
        if so_diem >= 25:
            vien_br = _mau_vien_ca(nuoc, diem, h)
            ys, xs = diem[:, 0] - diem[:, 0].mean(), diem[:, 1] - diem[:, 1].mean()
            mau_so = np.sqrt((xs * xs).mean() * (ys * ys).mean())
            if mau_so > 0:
                tuong_quan = float((xs * ys).mean() / mau_so)
    return {"chu": chu, "dem_chu": dem, "tuong_quan": tuong_quan, "diem_ca": so_diem, "vien_br": vien_br}


def _no_rong(mat, r):
    """Nở vùng True ra r điểm mỗi phía (hình vuông), dùng tổng cộng dồn 2 chiều."""
    H, W = mat.shape
    cs = np.zeros((H + 1, W + 1), np.int32)
    cs[1:, 1:] = np.cumsum(np.cumsum(mat, axis=0, dtype=np.int32), axis=1)
    y0 = np.clip(np.arange(H) - r, 0, H)
    y1 = np.clip(np.arange(H) + r + 1, 0, H)
    x0 = np.clip(np.arange(W) - r, 0, W)
    x1 = np.clip(np.arange(W) + r + 1, 0, W)
    tong = cs[y1][:, x1] - cs[y0][:, x1] - cs[y1][:, x0] + cs[y0][:, x0]
    return tong > 0


def _mau_vien_ca(nuoc, diem, h):
    """B − R trung bình của vòng viền sáng quanh bóng cá (cách bóng ~2–4 điểm ở thanh cao 18).
    Game tô viền theo phẩm cá: nhỏ #d8f4ff, vừa #9be8ff, hiếm (vàng) #ffd84a, huyền thoại (cam) #ff7a3a.
    Thử thật 06/12: cá viền xanh ra 51–67, cá viền vàng ra ~24."""
    mat = np.zeros(nuoc.shape[:2], bool)
    d = diem.astype(int)
    mat[d[:, 0], d[:, 1]] = True
    trong = _no_rong(mat, max(1, round(h * 0.11)))
    ngoai = _no_rong(mat, max(2, round(h * 0.22)))
    vong = ngoai & ~trong
    if vong.sum() < 10:
        return None
    px = nuoc[vong]
    return float((px[:, 2] - px[:, 0]).mean())


def _khoi_lon_nhat(mat):
    """Toạ độ (y, x) của khối điểm liền nhau (8 hướng) lớn nhất trong mặt nạ."""
    ys, xs = np.nonzero(mat)
    con = set(zip(ys.tolist(), xs.tolist()))
    tot = []
    while con:
        dau = con.pop()
        hang, khoi = [dau], [dau]
        while hang:
            y, x = hang.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    p = (y + dy, x + dx)
                    if p in con:
                        con.remove(p)
                        hang.append(p)
                        khoi.append(p)
        if len(khoi) > len(tot):
            tot = khoi
    return np.array(tot, dtype=float).reshape(-1, 2)


NGUONG_KHUNG_CHO = 2000  # khung chờ cá ~4000–5000 điểm ở mọi cỡ cửa sổ; thông báo giấy khác (vd. "cổ đói") ~600


def dem_khung_cho(anh, co=None, goc=(0, 0)):
    """Số điểm màu giấy (#f0cb91) của khung "Đang chờ cá / Cá cắn!" giữa dưới màn hình.
    Thả câu được thì khung này hiện (~5000 điểm ở 1920x1020); hết mồi thì không. Đếm trên ảnh thu nửa, nhân 4.
    anh có thể là một mẩu cắt từ vùng game: co = (cao, rộng) cả vùng game, goc = (x, y) của mẩu trong vùng game."""
    h, w = co or anh.shape[:2]
    gx, gy = goc
    v = anh[int(h * .6) - gy:int(h * .95) - gy:2, int(w * .35) - gx:int(w * .65) - gx:2].astype(np.int16)
    m = (np.abs(v[..., 0] - 240) < 14) & (np.abs(v[..., 1] - 203) < 16) & (np.abs(v[..., 2] - 145) < 20)
    return int(m.sum()) * 4


def tim_o_tim_tui(anh):
    """Ô "Tìm theo tên" trong túi đồ: dải nâu sẫm dài, dày cỡ một ô nhập. Trả (x0, y0, x1, y1) hoặc None.
    Cửa sổ nhỏ thì game dùng bố cục túi khác (ô tìm dài gần hết bề ngang), nên dò gần cả màn hình."""
    h, w = anh.shape[:2]
    y_a, y_b, x_a = int(h * .2), int(h * .85), int(w * .05)
    v = anh[y_a:y_b, x_a:int(w * .95)].astype(np.int16)
    r, g, b = v[..., 0], v[..., 1], v[..., 2]
    m = (r >= 30) & (r <= 95) & (g >= 15) & (g <= 60) & (b <= 45) & (r - b >= 20)
    # chữ gợi ý / chữ đã gõ cắt thanh thành nhiều khúc: lấp các khe hẹp (< 12 điểm)
    cs = np.concatenate([np.zeros((m.shape[0], 1), np.int32), np.cumsum(m, axis=1, dtype=np.int32)], axis=1)
    k = 6
    trai = np.clip(np.arange(m.shape[1]) - k, 0, m.shape[1])
    phai = np.clip(np.arange(m.shape[1]) + k + 1, 0, m.shape[1])
    m = (cs[:, phai] - cs[:, trai]) > 0
    # đoạn True dài nhất mỗi hàng, tính bằng numpy: số True liên tiếp tới mỗi điểm
    dem = np.zeros(m.shape, np.int32)
    dem[:, 0] = m[:, 0]
    for x in range(1, m.shape[1]):
        dem[:, x] = (dem[:, x - 1] + 1) * m[:, x]
    dai = dem.max(axis=1)
    # Gom các hàng có đoạn nâu dài thành từng khối liền nhau. Viền gỗ của túi cũng dài nhưng mỏng:
    # chỉ nhận khối dày cỡ ô nhập (~1,5–8% chiều cao cửa sổ), lấy khối có đoạn dài nhất.
    tot = None
    dai_toi_thieu = w * .2
    y = 0
    while y < len(dai):
        if dai[y] < dai_toi_thieu:
            y += 1
            continue
        tren = y
        while y < len(dai) and dai[y] >= dai_toi_thieu:
            y += 1
        duoi = y - 1
        if max(8, h * .015) <= duoi - tren + 1 <= h * .08:
            giua = (tren + duoi) // 2
            if tot is None or dai[giua] > tot[0]:
                x1 = int(np.argmax(dem[giua]))
                tot = (int(dai[giua]), x1 - int(dai[giua]) + 1, tren, x1, duoi)
    if tot is None:
        return None
    _, x0, tren, x1, duoi = tot
    return x_a + x0, y_a + tren, x_a + x1, y_a + duoi


_MAU_CACHE = {}


def tim_mau(anh, ten_mau, vung):
    """Tìm hình mẫu (thư mục mau/) trong vùng (x0, y0, x1, y1) của ảnh, so trên ảnh xám thu nửa.
    Trả (x tâm, y tâm, độ lệch trung bình 0..255) hoặc None."""
    def thu_nua(a):  # xám, trung bình từng ô 2x2
        g = a.astype(np.float32).mean(axis=2)
        g = g[:g.shape[0] // 2 * 2, :g.shape[1] // 2 * 2]
        return (g[0::2, 0::2] + g[1::2, 0::2] + g[0::2, 1::2] + g[1::2, 1::2]) / 4

    if ten_mau not in _MAU_CACHE:
        _MAU_CACHE[ten_mau] = thu_nua(doc_png(thu_muc_goc() / "mau" / ten_mau))
    mau = _MAU_CACHE[ten_mau]
    h, w = anh.shape[:2]
    x0, y0 = max(0, int(vung[0])), max(0, int(vung[1]))
    x1, y1 = min(w, int(vung[2])), min(h, int(vung[3]))
    xam = thu_nua(anh[y0:y1, x0:x1])
    mh, mw = mau.shape
    if xam.shape[0] < mh or xam.shape[1] < mw:
        return None
    # cộng dồn từng hàng của mẫu để khỏi tốn bộ nhớ khi vùng tìm lớn
    Hn, Wn = xam.shape[0] - mh + 1, xam.shape[1] - mw + 1
    lech = np.zeros((Hn, Wn), np.float32)
    for dy in range(mh):
        cua = np.lib.stride_tricks.sliding_window_view(xam[dy:dy + Hn], mw, axis=1)
        lech += np.abs(cua - mau[dy]).sum(axis=2)
    lech /= mh * mw
    iy, ix = np.unravel_index(int(np.argmin(lech)), lech.shape)
    # tinh chỉnh ở độ phân giải gốc quanh chỗ vừa tìm (ảnh thu nửa lệch chẵn/lẻ 1 điểm làm độ lệch dao động)
    goc = _MAU_CACHE.setdefault(ten_mau + "#goc", doc_png(thu_muc_goc() / "mau" / ten_mau).astype(np.float32).mean(axis=2))
    gh, gw = goc.shape
    xam_goc = anh.astype(np.float32).mean(axis=2) if anh.ndim == 3 else anh
    tot = (float("inf"), 0, 0)
    for yy in range(y0 + 2 * iy - 3, y0 + 2 * iy + 4):
        for xx in range(x0 + 2 * ix - 3, x0 + 2 * ix + 4):
            if 0 <= yy and yy + gh <= h and 0 <= xx and xx + gw <= w:
                d = float(np.abs(xam_goc[yy:yy + gh, xx:xx + gw] - goc).mean())
                if d < tot[0]:
                    tot = (d, xx, yy)
    if tot[0] == float("inf"):
        return x0 + 2 * ix + mw, y0 + 2 * iy + mh, float(lech[iy, ix])
    return tot[1] + gw // 2, tot[2] + gh // 2, tot[0]


def _co_lai(g, k):
    """Phóng / thu ảnh xám g theo tỉ lệ k (nội suy song tuyến, chỉ dùng numpy)."""
    h, w = g.shape
    nh, nw = max(3, round(h * k)), max(3, round(w * k))
    ys = np.clip((np.arange(nh) + .5) * h / nh - .5, 0, h - 1)
    xs = np.clip((np.arange(nw) + .5) * w / nw - .5, 0, w - 1)
    y0, x0 = np.floor(ys).astype(int), np.floor(xs).astype(int)
    y1, x1 = np.minimum(y0 + 1, h - 1), np.minimum(x0 + 1, w - 1)
    fy, fx = (ys - y0)[:, None], (xs - x0)[None, :]
    return (g[y0][:, x0] * (1 - fy) * (1 - fx) + g[y1][:, x0] * fy * (1 - fx)
            + g[y0][:, x1] * (1 - fy) * fx + g[y1][:, x1] * fy * fx).astype(np.float32)


def _lech_ncc(xam, mau):
    """Bản đồ 1 − tương quan chuẩn hoá giữa mẫu và mọi chỗ trong ảnh xám: 0 là khớp hẳn.
    Không phụ thuộc độ sáng / tương phản nên so được mẫu đã đổi cỡ."""
    mh, mw = mau.shape
    Hn, Wn = xam.shape[0] - mh + 1, xam.shape[1] - mw + 1
    if Hn < 1 or Wn < 1:
        return None
    t = mau - mau.mean()
    tn = np.sqrt((t * t).sum()) + 1e-6
    tich = np.zeros((Hn, Wn), np.float64)
    for dy in range(mh):
        tich += np.lib.stride_tricks.sliding_window_view(xam[dy:dy + Hn], mw, axis=1) @ t[dy]
    x = xam.astype(np.float64)
    c1 = np.pad(x.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    c2 = np.pad((x * x).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def tong(c):
        return c[mh:mh + Hn, mw:mw + Wn] - c[:Hn, mw:mw + Wn] - c[mh:mh + Hn, :Wn] + c[:Hn, :Wn]
    s1, s2 = tong(c1), tong(c2)
    n = mh * mw
    xn = np.sqrt(np.maximum(s2 - s1 * s1 / n, 0))
    phang = xn < 3.0 * np.sqrt(n)  # vùng gần như một màu (độ lệch chuẩn < 3): không thể là nút
    kq = 1 - tich / (np.maximum(xn, 1e-6) * tn)
    kq[phang] = 1.0
    return np.clip(kq, 0, 2).astype(np.float32)


def tim_mau_nhieu_co(anh, ten_mau, vung, cac_co=None):
    """Như tim_mau nhưng thử mẫu ở nhiều cỡ (game ở cửa sổ nhỏ vẽ nút nhỏ hơn mẫu).
    Trả (x tâm, y tâm, độ lệch 0..2 theo NCC, tỉ lệ) hoặc None. Khớp tốt thì độ lệch < ~0,35."""
    if cac_co is None:
        cac_co = np.arange(.55, 1.31, .05)
    k_goc = ten_mau + "#goc"
    goc = _MAU_CACHE.setdefault(k_goc, doc_png(thu_muc_goc() / "mau" / ten_mau).astype(np.float32).mean(axis=2))
    h, w = anh.shape[:2]
    x0, y0 = max(0, int(vung[0])), max(0, int(vung[1]))
    x1, y1 = min(w, int(vung[2])), min(h, int(vung[3]))
    xg = anh.astype(np.float32).mean(axis=2)
    v = xg[y0:y1, x0:x1]
    v = v[:v.shape[0] // 2 * 2, :v.shape[1] // 2 * 2]
    nua = (v[0::2, 0::2] + v[1::2, 0::2] + v[0::2, 1::2] + v[1::2, 1::2]) / 4
    ung = []
    for k in cac_co:  # dò thô trên ảnh thu nửa
        l = _lech_ncc(nua, _co_lai(goc, k / 2))
        if l is None:
            continue
        iy, ix = np.unravel_index(int(np.argmin(l)), l.shape)
        ung.append((float(l[iy, ix]), float(k), x0 + 2 * ix, y0 + 2 * iy))
    ung.sort()
    tot = None
    for _, k, bx, by in ung[:5]:  # tinh chỉnh ở độ phân giải gốc quanh 5 chỗ tốt nhất
        for kk in (k - .025, k, k + .025):
            m = _co_lai(goc, kk)
            mh, mw = m.shape
            ya, xa = max(0, by - 5), max(0, bx - 5)
            l = _lech_ncc(xg[ya:min(h, by + mh + 5), xa:min(w, bx + mw + 5)], m)
            if l is None:
                continue
            iy, ix = np.unravel_index(int(np.argmin(l)), l.shape)
            if tot is None or l[iy, ix] < tot[2]:
                tot = (xa + ix + mw // 2, ya + iy + mh // 2, float(l[iy, ix]), kk)
    return tot


def phan_tich(anh, cfg, nho=None):
    """Phân tích một ảnh chụp vùng trong cửa sổ game.

    nho: dict để nhớ vị trí thanh lực căng lần gần nhất thấy rõ. Khi dây chùng (thanh còn một mẩu tròn),
    chiều cao đo được bị thấp đi; lúc đó dùng lại chiều cao / dòng đã nhớ."""
    vung_giat, _, _ = cat_vung(anh, cfg["vung_nut_giat"])
    vung_keo, _, _ = cat_vung(anh, cfg["vung_khung_keo"])
    kq = {"vang": dem_nut_giat(vung_giat), "keo": None, "khung_cho": dem_khung_cho(anh)}
    cu = (nho or {}).get("thanh")
    # Thử chỗ thanh đã nhớ trước (lúc dây chùng / màu thanh đổi, dò theo màu sẽ hụt), rồi mới dò theo màu.
    ung_vien = [dict(cu)] if cu else []
    thanh = tim_khung_keo(vung_keo, cfg["sai_mau_thanh"])
    if thanh:
        ung_vien.append(thanh)
    for thanh in ung_vien:
        keo = {**thanh, **doc_khung_keo(vung_keo, thanh, cfg["sai_mau_chu"])}
        s = do_luc_cang(vung_keo, thanh)
        keo["cang"] = s
        keo.setdefault("mau", "?")
        if s is not None:
            keo["mau"] = "xanh" if s < 0.55 else "vang" if s < 0.8 else "do"
        # Mảng màu vàng / xanh khác trên màn hình (bảng sự kiện, nút...) không có bóng cá phía trên: bỏ.
        # Thanh thật cao ~18–20 điểm ở cửa sổ cao 1020; mảng màu nhỏ ở hàng icon trên cùng chỉ cao ~6 (thử thật 06/12).
        if keo["diem_ca"] >= cfg["diem_ca_toi_thieu"] and s is not None and thanh["cao"] >= 0.009 * anh.shape[0]:
            kq["keo"] = keo
            if nho is not None and (not cu or thanh is not ung_vien[0]) and keo["cao"] >= 8:
                nho["thanh"] = {k: keo[k] for k in ("x0", "y0", "y1", "cao")}
            break
        kq["keo_nghi"] = keo
    return kq


# ---------------------------------------------------------------- cấu hình
def thu_muc_goc():
    return Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent


CONFIG_MAC_DINH = {
    "cua_so_game": ["Cổ Tiên Lộ"],
    "cua_so_bo_qua": ["wiki"],
    "chuong_trinh_game": ["brave.exe", "msedge.exe", "chrome.exe", "firefox.exe", "coccoc.exe", "opera.exe"],
    "phim_bat_tat": "F8",
    "phim_chup": "F9",
    "phim_thoat": "F10",
    "phim_tha_cau": "F",
    "phim_giat": "F",
    "phim_cuon": "R",
    "phim_trai": "A",
    "phim_phai": "D",
    "dao_huong_ad": False,
    "dung_phim_ad": False,  # bật thì lúc cá lao giữ A/D kéo ngược; tắt (mặc định) chỉ dùng R: A/D cũng là phím đi bộ, dễ làm lệch chỗ câu
    "nguong_nghieng_ca": 0.15,
    "nguong_ca_can": 400,
    "phan_ung_ms": [150, 380],
    "nha_khi_sap_vung": True,
    "nha_them_sau_vung_giay": 0.5,
    "nha_khi_cang": 0.55,
    "nha_khi_cang_thap_nhat": 0.10,
    "tang_vot_moi_giay": 0.6,
    "nha_khi_cang_dau": 0.15,
    "nha_khi_cang_dau_ca_manh": 0.10,
    "nha_khi_cang_ca_manh": 0.20,
    "vien_ca_manh": 40,
    "khoang_cuon_lai": 0.15,
    "nghi_giua_lan_giay": [2.5, 4.5],
    "cho_ca_toi_da_giay": 90,
    "dung_sau_lan_hong_lien_tiep": 5,
    "so_lan_cuu_truoc_khi_tat": 10,
    "tu_ve_cho_cau": True,  # thả câu không thấy khung chờ: thử bước ngược lại (A/D bị giữ lúc kéo xong làm lệch chỗ)
    "buoc_ve_giay": [0.15, 0.6],  # một bước về: giữ A/D bấy nhiêu giây (theo ước lượng lúc bị lệch, kẹp trong khoảng này)  # sắp tự tắt thì bấm ESC rồi câu lại, tối đa bấy nhiêu lần
    "dung_sau_phut": 0,
    "vung_nut_giat": [0.30, 0.35, 0.70, 0.97],
    "vung_khung_keo": [0.40, 0.08, 1.00, 0.92],
    "diem_ca_toi_thieu": 60,
    "sai_mau_thanh": 14,
    "sai_mau_chu": 34,
    "file_log": "autocauca.log",
    "kiem_tra_khung_cho": True,
    "tu_thay_moi": True,
    "tu_tang_do_phan_giai": True,
    "luu_anh_chan_doan": False,  # tự lưu ảnh + file CSV lúc kéo để dò lỗi; F9 vẫn chụp khi tự bấm
    "do_phan_giai_console": None,  # None = đúng cỡ lúc đang Remote Desktop; hoặc [rộng, cao]
    "phim_tui": "B",
    "chu_tim_moi": "giun",
    "lech_nut_dung_toi_da": 25,
    "lech_nut_dung_nhieu_co_toi_da": 0.40,
}


def doc_config(path):
    p = Path(path)
    cfg = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    for k, v in CONFIG_MAC_DINH.items():
        cfg.setdefault(k, v)
    return cfg


def tao_log(path):
    log = logging.getLogger("autocauca")
    log.setLevel(logging.INFO)
    log.handlers.clear()
    fh = RotatingFileHandler(path, maxBytes=2_000_000, backupCount=2, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s.%(msecs)03d  %(message)s", "%Y-%m-%d %H:%M:%S"))
    log.addHandler(fh)
    if sys.stdout:
        sh = logging.StreamHandler(sys.stdout)
        sh.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))
        log.addHandler(sh)
    return log


def keu():
    try:
        import winsound
        winsound.MessageBeep(0x30)
    except Exception:
        pass


# ---------------------------------------------------------------- vòng câu
class _BiNgat(Exception):
    pass


class AutoCauCa:
    NGHI, CHO, SAU_GIAT, KEO = "nghỉ", "chờ cá", "vừa giật", "kéo cá"

    def __init__(self, cfg, log, chan_doan=False):
        self.cfg, self.log, self.chan_doan = cfg, log, chan_doan
        self.phim = BanPhim(that=not chan_doan)
        self.tu_khoa = [s.lower() for s in cfg["cua_so_game"]]
        self.bo_qua = [s.lower() for s in cfg["cua_so_bo_qua"]]
        self.chuong_trinh = {s.lower() for s in cfg["chuong_trinh_game"]}
        self.nut_bat = NutNhan(cfg["phim_bat_tat"])
        self.nut_chup = NutNhan(cfg["phim_chup"])
        self.nut_thoat = NutNhan(cfg["phim_thoat"])
        self.dang_bat, self.vua_bat = False, False
        self.thong_ke = {"tha": 0, "giat": 0, "keo": 0, "het_gio": 0}
        self.hong_lien_tiep = 0
        self._ve_nghi(0)
        self.dang_o_game = None
        self.man_khoa = False
        self.anh_den = False
        self.hwnd_da_xet, self.ct_hop_le = None, False
        self.nho = {}
        self.lan_log = 0.0

    # ---- trạng thái
    def _ve_nghi(self, giay=None):
        self.phim.nha_het()
        self.trang_thai = self.NGHI
        if giay is None:
            giay = random.uniform(*self.cfg["nghi_giua_lan_giay"])
        self.het_nghi = time.monotonic() + giay

    def bat_tat(self, bat=None):
        self.dang_bat = (not self.dang_bat) if bat is None else bat
        self.luc_bat = time.monotonic()
        self.vua_bat = True  # lần thả đầu sau khi bật: có thể đang có cần thả sẵn
        self.hong_lien_tiep = self.so_lan_cuu = 0
        self.ve, self.da_thu_ve = None, False
        self._ve_nghi(0.5)
        self.log.info("%s%s", "BẬT" if self.dang_bat else "TẮT", " (chẩn đoán: không bấm phím)" if self.chan_doan else "")

    def _tat_vi(self, ly_do):
        self.log.info("TỰ TẮT: %s", ly_do)
        self.dang_bat = False
        self.phim.nha_het()
        keu()

    def _ghi_hong(self, ly_do):
        self.hong_lien_tiep += 1
        self.log.info("%s (hỏng liên tiếp %d)", ly_do, self.hong_lien_tiep)
        if getattr(self, "so_lan_cuu", 0) or self.hong_lien_tiep >= self.cfg["dung_sau_lan_hong_lien_tiep"]:
            self._cuu_hoac_tat(f"{self.hong_lien_tiep} lần liền không câu được. Kiểm tra mồi, chỗ đứng, hoặc chạy --chan-doan.")

    def _cuu_hoac_tat(self, ly_do):
        """Bước cuối trước khi tự tắt: có thể bảng / thông báo nào đó đang đè lên game. Bấm ESC rồi câu lại;
        vẫn không được thì ESC rồi câu lại nữa, tối đa so_lan_cuu_truoc_khi_tat lần mới tắt hẳn.
        Câu lên được một con thì thôi (so_lan_cuu về 0)."""
        toi_da = self.cfg["so_lan_cuu_truoc_khi_tat"]
        n = getattr(self, "so_lan_cuu", 0) + 1
        if n > toi_da:
            self.so_lan_cuu = 0
            self._tat_vi(f"{ly_do} (đã bấm ESC rồi câu lại {toi_da} lần vẫn không được)")
            return
        self.so_lan_cuu = n
        self.log.info("Sắp tự tắt vì: %s -> cứu lần %d/%d: bấm ESC rồi câu lại", ly_do, n, toi_da)
        self.phim.nha_het()
        time.sleep(0.3)
        self.phim.bam("ESC")
        self._ve_nghi(3.0)

    # ---- một vòng
    def buoc(self):
        now = time.monotonic()
        lenh, self.lenh = getattr(self, "lenh", None), None  # lệnh bật / tắt từ cửa sổ điều khiển
        if lenh is not None and lenh != self.dang_bat:
            self.bat_tat(lenh)
        if self.nut_thoat.vua_nhan():
            return False
        if self.nut_bat.vua_nhan():
            self.bat_tat()
        hwnd, tieu_de = cua_so_truoc()
        td = tieu_de.lower()
        o_game = bool(hwnd and not user32.IsIconic(hwnd) and any(k in td for k in self.tu_khoa)
                      and not any(k in td for k in self.bo_qua))
        if o_game and hwnd != getattr(self, "hwnd_da_xet", None):
            self.hwnd_da_xet = hwnd
            self.ct_hop_le = ten_chuong_trinh(hwnd) in self.chuong_trinh
            if not self.ct_hop_le:
                self.log.info("Cửa sổ %r thuộc %s, không có trong chuong_trinh_game: bỏ qua",
                              tieu_de[:40], ten_chuong_trinh(hwnd) or "?")
        o_game = o_game and self.ct_hop_le
        khoa = man_hinh_khoa()
        if khoa != self.man_khoa:
            self.man_khoa = khoa
            self.log.info("Màn hình bị khóa / Remote Desktop đã ngắt: tạm dừng (dùng ngat_rdp.bat để thoát RDP mà vẫn câu)"
                          if khoa else "Màn hình mở lại")
            # VPS vừa chuyển về màn hình console (tscon): thường chỉ 1024x768, game co nhỏ, tool nhận sai.
            # Đặt về đúng cỡ lúc đang Remote Desktop (game đã câu tốt ở cỡ đó, VPS vẽ cũng nhẹ).
            # Chỉ làm khi lần chạy này đã thấy Remote Desktop: máy thường không bao giờ bị đổi màn hình.
            dich = self.cfg["do_phan_giai_console"] or getattr(self, "do_phan_giai_rdp", None)
            if (not khoa and dich and self.cfg["tu_tang_do_phan_giai"] and getattr(self, "do_phan_giai_rdp", None)
                    and not user32.GetSystemMetrics(0x1000)):  # SM_REMOTESESSION
                viec = dat_do_phan_giai(*dich)
                if viec:
                    self.log.info("Màn hình console: %s", viec)
                    self.cho_ve_lai_den = now + 5.0  # chờ trình duyệt vẽ lại game theo cỡ mới
        o_game = o_game and not khoa
        if o_game and user32.GetSystemMetrics(0x1000):  # đang trong Remote Desktop, game ở trước: nhớ cỡ màn hình
            co_rdp = (user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
            if co_rdp != getattr(self, "do_phan_giai_rdp", None):
                self.do_phan_giai_rdp = co_rdp
                self.log.info("Đang trong Remote Desktop, màn hình %dx%d: tắt Remote Desktop xong sẽ đặt màn hình VPS về cỡ này", *co_rdp)
        if o_game != self.dang_o_game:
            self.dang_o_game = o_game
            if not o_game:
                self.phim.nha_het()
            else:
                self._tiep_tuc(now)
            self.luc_thay_cho = now  # vừa quay lại game: chưa biết khung chờ còn không
            self.log.info("Cửa sổ trước: %r -> %s", tieu_de[:60], "đúng game" if o_game else "không phải game, tạm dừng")
        chup_ngay = self.nut_chup.vua_nhan()
        if not o_game or not (self.dang_bat or chup_ngay):
            return True
        khung = khung_client(hwnd)
        if not khung or khung[2] < 200 or khung[3] < 200:
            return True
        self.hwnd, self.dien_tich = hwnd, khung[2] * khung[3]
        luc_khung = time.monotonic()
        if self.dang_bat and not chup_ngay and self.trang_thai == self.CHO:
            return self._buoc_cho(now, khung, luc_khung)
        if khung[2:] != getattr(self, "co_cu", None):
            self.co_cu = khung[2:]
            self.log.info("Cỡ vùng game: %dx%d%s", khung[2], khung[3],
                          "  (nhỏ hơn 1260x750: chưa thử, có thể nhận sai)" if khung[2] < 1260 or khung[3] < 700 else "")
        anh = chup(*khung)
        den = int(anh[::8, ::8].max()) < 25  # trình duyệt chưa vẽ hình (vừa mở khóa, vừa khôi phục cửa sổ)
        if den != self.anh_den:
            self.anh_den = den
            if den:
                self.phim.nha_het()
                self.log.info("Ảnh chụp game toàn màu đen: tạm dừng tới khi game hiện hình")
            else:
                self.log.info("Game hiện hình lại")
                self._tiep_tuc(now)
        if den:
            return True
        if chup_ngay:
            ten = thu_muc_goc() / "anh_chan_doan" / time.strftime("%Y%m%d_%H%M%S.png")
            ten.parent.mkdir(exist_ok=True)
            luu_png(ten, anh)
            self.log.info("Đã lưu ảnh %s", ten)
        if not self.dang_bat:
            return True
        if self.cfg["dung_sau_phut"] and now - self.luc_bat >= self.cfg["dung_sau_phut"] * 60:
            self._tat_vi(f"đã chạy đủ {self.cfg['dung_sau_phut']} phút")
            return True
        kq = phan_tich(anh, self.cfg, self.nho)
        self.anh_cuoi = anh
        self.dem_khung = getattr(self, "dem_khung", 0) + 1
        self.kq_cuoi = kq  # cho cửa sổ điều khiển xem
        if self.trang_thai == self.KEO and not kq["keo"] and not getattr(self, "da_chup_mat", False):
            self.da_chup_mat = True  # mỗi lần kéo chụp 1 ảnh lúc mất khung (10 lần đầu), để xem vì sao
            ten = thu_muc_goc() / "anh_chan_doan" / time.strftime("mat_khung_%H%M%S.png")
            if self._con_luu("mat_khung", 10):
                luu_png(ten, anh)
            kn = kq.get("keo_nghi")
            self.log.info("Mất khung kéo (%s). Thanh nghi ngờ: %s", ten.name if ten.exists() else "không lưu ảnh",
                          {k: kn[k] for k in ("x0", "y0", "y1", "cao", "mau", "diem_ca")} if kn else "không thấy thanh")
        if kq["keo"]:
            self.da_chup_mat = False
            if self.trang_thai == self.KEO and not getattr(self, "con", None):
                # mỗi con chụp 1 ảnh khung kéo lúc đầu: để sau này nhận phẩm cá qua màu viền bóng cá
                if self._con_luu("dau_keo", 10):
                    luu_png(thu_muc_goc() / "anh_chan_doan" / time.strftime("dau_keo_%H%M%S.png"), anh)
        self._dieu_khien(now, kq)
        if now - self.lan_log >= (0.5 if self.chan_doan or self.trang_thai == self.KEO else 5):
            self.lan_log = now
            self._log_chan_doan(kq)
        return True

    def _buoc_cho(self, now, khung, luc_khung):
        """Lúc chờ cá chỉ cần nút Giật và khung "Đang chờ cá": chụp vùng giữa dưới (~1/4 màn hình),
        bỏ bước tìm khung kéo. VPS yếu (không card đồ họa) nhanh hơn 4-5 lần mỗi khung."""
        X, Y, W, H = khung
        g = self.cfg["vung_nut_giat"]
        vx0, vy0 = min(g[0], .35), min(g[1], .6)
        vx1, vy1 = max(g[2], .65), max(g[3], .95)
        bx0, by0, bx1, by1 = int(vx0 * W), int(vy0 * H), int(vx1 * W), int(vy1 * H)
        anh = chup(X + bx0, Y + by0, bx1 - bx0, by1 - by0)
        den = int(anh[::8, ::8].max()) < 25
        if den != self.anh_den:
            self.anh_den = den
            if den:
                self.phim.nha_het()
                self.log.info("Ảnh chụp game toàn màu đen: tạm dừng tới khi game hiện hình")
            else:
                self.log.info("Game hiện hình lại")
                self._tiep_tuc(now)
        if den:
            return True
        giat = anh[int(g[1] * H) - by0:int(g[3] * H) - by0, int(g[0] * W) - bx0:int(g[2] * W) - bx0]
        kq = {"vang": dem_nut_giat(giat), "keo": None, "khung_cho": dem_khung_cho(anh, (H, W), (bx0, by0)),
              "luc_khung": luc_khung}
        self.kq_cuoi, self.anh_cuoi = kq, anh
        self.dem_khung = getattr(self, "dem_khung", 0) + 1
        self.khung_tu_luc_tha = getattr(self, "khung_tu_luc_tha", 0) + 1
        self._dieu_khien(now, kq)
        if now - self.lan_log >= (0.5 if self.chan_doan else 5):
            self.lan_log = now
            self._log_chan_doan(kq)
        return True

    def _log_chan_doan(self, kq):
        k = kq["keo"]
        if k:
            self.log.info("[%s] khung kéo: căng %s (%s), chữ %s %s, bóng cá nghiêng %+.2f (%d điểm), giữ %s",
                          self.trang_thai, k["mau"], "?" if k.get("cang") is None else f"{k['cang']:.0%}", k["chu"], k["dem_chu"], k["tuong_quan"], k["diem_ca"],
                          "+".join(sorted(self.phim.dang_giu)) or "-")
        else:
            now = time.monotonic()
            moc, dem = getattr(self, "moc_fps", (now, self.dem_khung))
            fps = (self.dem_khung - dem) / (now - moc) if now > moc else 0
            self.moc_fps = (now, self.dem_khung)
            self.log.info("[%s] không thấy khung kéo; điểm vàng nút giật %d; %.1f khung/giây", self.trang_thai, kq["vang"], fps)

    def _dieu_khien(self, now, kq):
        c = self.cfg
        if self.chan_doan:
            return
        if self.trang_thai == self.NGHI:
            if kq["keo"]:  # còn khung kéo (vd. vừa bật tool giữa lúc đang kéo)
                self.trang_thai, self.thay_keo, self.con = self.KEO, now, None
                return
            if self.vua_bat and c["kiem_tra_khung_cho"] and kq.get("khung_cho", 0) >= NGUONG_KHUNG_CHO:
                # đang có cần thả sẵn (khung chờ cá đang hiện): bấm F lúc này là giật sớm, mất mồi
                self.trang_thai, self.luc_tha = self.CHO, now
                self.nen_vang, self.max_khung_cho, self.khung_tu_luc_tha = [], 0, 0
                self.log.info("Đang có cần thả sẵn: chờ cá cắn, không thả lại")
                return
            self.vua_bat = False
            if now >= self.het_nghi:
                self.phim.bam(c["phim_tha_cau"])
                self.thong_ke["tha"] += 1
                self.trang_thai, self.luc_tha = self.CHO, now
                self.nen_vang, self.max_khung_cho, self.khung_tu_luc_tha = [], 0, 0
                self.log.info("Thả câu (lần %d)", self.thong_ke["tha"])
        elif self.trang_thai == self.CHO:
            self.max_khung_cho = max(self.max_khung_cho, kq.get("khung_cho", 0))
            if now - self.luc_tha < 1.0:  # đo nền: màu vàng có sẵn trên màn hình trước khi cá cắn
                self.nen_vang.append(kq["vang"])
                return
            # Thả câu được thì khung "Đang chờ cá" hiện ngay. Không hiện = hết mồi (game chỉ báo một dòng chữ).
            du_nhin = (now - self.luc_tha > 2.5 and getattr(self, "khung_tu_luc_tha", 99) >= 8) or now - self.luc_tha > 10
            if c["kiem_tra_khung_cho"] and du_nhin and self.max_khung_cho < NGUONG_KHUNG_CHO:
                self._het_moi()
                return
            nguong_cho = NGUONG_KHUNG_CHO
            if kq.get("khung_cho", 0) >= nguong_cho:
                self.luc_thay_cho = now
            if self.max_khung_cho >= nguong_cho:
                if getattr(self, "ve", None):
                    self.log.info("Đã về lại chỗ câu (lệch %+.2f giây đi bộ so với lúc hỏng)", self.ve["o"])
                self.ve, self.da_thu_ve, self.troi = None, False, (0, 0.0)
                self.vua_thay_moi = False
                self.so_thay_moi_hong = 0
                # khung chờ đã hiện rồi tắt mà không có cá cắn (cá bỏ đi, bị ngắt): thả lại, khỏi chờ đủ 90 giây
                if c["kiem_tra_khung_cho"] and now - getattr(self, "luc_thay_cho", now) > 3.0:
                    self._ghi_hong("Khung chờ cá đã tắt mà không thấy cá cắn")
                    self._ve_nghi()
                    return
            nen = sorted(self.nen_vang)[len(self.nen_vang) // 2] if self.nen_vang else 0
            if kq["vang"] - nen >= c["nguong_ca_can"]:
                tre = time.monotonic() - kq.get("luc_khung", time.monotonic())  # khung hình đã cũ bấy nhiêu
                cho = max(0.0, random.uniform(*c["phan_ung_ms"]) / 1000 - tre)
                time.sleep(cho)
                self.phim.bam(c["phim_giat"])
                self.thong_ke["giat"] += 1
                self.trang_thai, self.luc_giat = self.SAU_GIAT, time.monotonic()
                self.anh_luc_can, self.anh_sau_giat = getattr(self, "anh_cuoi", None), None
                self.log.info("Cá cắn (vàng %d, nền %d) -> giật sau %.0f ms (từ lúc chụp khung %.0f ms)",
                              kq["vang"], nen, cho * 1000, (self.luc_giat - kq.get("luc_khung", now)) * 1000)
            elif now - self.luc_tha > c["cho_ca_toi_da_giay"]:
                self.thong_ke["het_gio"] += 1
                self.phim.bam(c["phim_giat"])  # thu cần lại để thả lần mới
                self._ghi_hong(f"Chờ quá {c['cho_ca_toi_da_giay']} giây không thấy cá cắn")
                self._ve_nghi()
        elif self.trang_thai == self.SAU_GIAT:
            if kq["keo"]:
                self.trang_thai, self.thay_keo, self.con = self.KEO, now, None
                self.log.info("Khung kéo cá hiện ra")
            else:
                if self.anh_sau_giat is None and now - self.luc_giat > 0.6:
                    self.anh_sau_giat = getattr(self, "anh_cuoi", None)
            if self.trang_thai == self.SAU_GIAT and now - self.luc_giat > 3.0:
                self._ghi_hong("Giật xong không thấy khung kéo (giật trễ hoặc khung khác kiểu)")
                self.so_anh_giat_hong = getattr(self, "so_anh_giat_hong", 0) + 1
                if self.so_anh_giat_hong <= 6:  # đủ để xem vì sao, không làm đầy ổ đĩa
                    ten = [self._luu(a, t) for a, t in ((self.anh_luc_can, "giat_hong_luc_can"),
                                                         (self.anh_sau_giat, "giat_hong_sau_giat")) if a is not None]
                    if self.cfg["luu_anh_chan_doan"]:
                        self.log.info("Đã lưu ảnh lúc cá cắn và sau khi giật: %s", ", ".join(ten))
                self._ve_nghi()
        elif self.trang_thai == self.KEO:
            k = kq["keo"]
            if not k:
                giu_ad = [t for t in (c["phim_trai"], c["phim_phai"]) if t in self.phim.dang_giu]
                self.phim.nha_het()
                if giu_ad:
                    # Minigame tắt lúc đang giữ A/D: từ lúc tắt tới lúc nhả, A/D là phím đi bộ -> nhân vật lệch chỗ.
                    giay = time.monotonic() - getattr(self, "luc_khung_keo", now)
                    self.troi = (-1 if giu_ad[0] == c["phim_trai"] else 1, giay)
                    self.log.info("Khung kéo tắt lúc đang giữ %s: nhân vật có thể đã đi lệch tới ~%.2f giây",
                                  giu_ad[0], giay)
                if now - self.thay_keo > 2.0:
                    self.thong_ke["keo"] += 1
                    if getattr(self, "so_lan_cuu", 0):
                        self.log.info("Cứu được: câu lại bình thường sau %d lần bấm ESC", self.so_lan_cuu)
                    self.hong_lien_tiep = self.so_lan_cuu = 0
                    self.log.info("Khung kéo đã tắt (xong lần kéo %d). Thống kê: %s", self.thong_ke["keo"], self.thong_ke)
                    self._ve_nghi()
                return
            self.luc_khung_keo = kq.get("luc_khung", now)
            if not getattr(self, "con", None):  # con cá mới: học lại từ đầu
                self.con = {"bat_dau": now, "lich_su": [], "dot_bien": 0.0, "dinh_vung": None, "so_vung": 0,
                            "vien": [], "manh": None}
                self.dang_nha_cang, self.nha_den = False, 0.0
            self.thay_keo = now
            con = self.con
            s = k.get("cang")
            # Phẩm cá qua màu viền bóng cá, đo trong 1,5 giây đầu (lấy trung vị cho khỏi nhiễu).
            if k.get("vien_br") is not None and now - con["bat_dau"] < 1.5:
                con["vien"].append(k["vien_br"])
            if con["manh"] is None and now - con["bat_dau"] >= 1.5:
                v = sorted(con["vien"])
                con["manh"] = bool(v) and v[len(v) // 2] < c["vien_ca_manh"]
                self.log.info("Phẩm cá: %s (viền B−R %s)", "MẠNH (viền vàng/cam): giữ dây thấp cả trận" if con["manh"]
                              else "thường", f"{v[len(v) // 2]:.0f}" if v else "?")
            # Thấy "sắp vùng" / "vùng" là nhả ngay (cá vùng chỉ 0,55–1 giây sau lời báo), giữ nhả thêm
            # một lúc sau khi chữ tắt. Thử thật 06/12: giữ R lúc "sắp vùng" mà thanh còn xanh vẫn đứt dây.
            if k["chu"] == "vung" or (k["chu"] == "bao" and c["nha_khi_sap_vung"]):
                self.nha_den = now + c["nha_them_sau_vung_giay"]
            if s is not None:
                ls = con["lich_su"]
                ls.append((now, s))
                while ls and now - ls[0][0] > 0.4:
                    ls.pop(0)
                # Lực căng tăng vọt = cá bắt đầu vùng (chữ có thể hiện chậm hơn): nhả ngay.
                cu = [p for p in ls if now - p[0] >= 0.12]
                if cu:
                    t0, s0 = cu[-1]
                    if (s - s0) / (now - t0) >= c["tang_vot_moi_giay"]:
                        self.nha_den = max(self.nha_den, now + c["nha_them_sau_vung_giay"])
                # Học sức vùng: cú vùng đẩy lực căng lên bao nhiêu so với lúc bắt đầu vùng.
                if k["chu"] == "vung":
                    if con["dinh_vung"] is None:  # mốc = mức thấp nhất ngay trước cú vùng
                        con["dinh_vung"] = [min(p[1] for p in ls), s]
                        con["so_vung"] += 1
                    con["dinh_vung"][1] = max(con["dinh_vung"][1], s)
                    con["dot_bien"] = max(con["dot_bien"], con["dinh_vung"][1] - con["dinh_vung"][0])
                elif con["dinh_vung"] is not None:
                    con["dinh_vung"] = None
                # Ngưỡng cuốn. Thử thật 06/12 (20 con): cú vùng có chữ "sắp vùng" báo trước ~1 giây thì nhả kịp,
                # không nguy hiểm. Nguy hiểm là cú vùng ĐẦU TIÊN không báo trước (giây 1–4), đẩy lực căng +34%
                # tới +70% trong 0,1–0,2 giây (cá viền vàng). Nên: trước cú vùng đầu giữ dây rất thấp; cá mạnh
                # (viền vàng/cam, hoặc đã thấy cú vùng > 30%) thì giữ thấp cả trận.
                manh = bool(con["manh"]) or con["dot_bien"] >= 0.3
                if con["so_vung"] == 0 or con["dinh_vung"] is not None or con["manh"] is None:
                    nguong = c["nha_khi_cang_dau_ca_manh"] if manh else c["nha_khi_cang_dau"]
                else:
                    tran = c["nha_khi_cang_ca_manh"] if manh else c["nha_khi_cang"]
                    nguong = max(c["nha_khi_cang_thap_nhat"], min(tran, 0.92 - 1.3 * con["dot_bien"]))
                con["nguong"] = nguong
                if s >= nguong:
                    self.dang_nha_cang = True
                elif s <= nguong - min(c["khoang_cuon_lai"], 0.6 * nguong):
                    self.dang_nha_cang = False
            elif k["mau"] == "do":
                self.dang_nha_cang = True
            cuon = not (self.dang_nha_cang or now < self.nha_den)
            huong = 0
            if c["dung_phim_ad"] and k["chu"] == "lao" and abs(k["tuong_quan"]) >= c["nguong_nghieng_ca"]:
                # bóng cá nghiêng xuống bên phải (tương quan > 0) = cá lao sang phải -> kéo cần sang trái (A)
                huong = -1 if k["tuong_quan"] > 0 else 1
                if c["dao_huong_ad"]:
                    huong = -huong
            self.phim.giu(c["phim_cuon"], cuon)
            self.phim.giu(c["phim_trai"], huong == -1)
            self.phim.giu(c["phim_phai"], huong == 1)
            self._ghi_csv(now, k, cuon, huong)

    # ---- hết mồi: mở túi, tìm hộp mồi, bấm Dùng
    def _tiep_tuc(self, now):
        """Vừa hết tạm dừng: nếu đang chờ cá thì xét lại từ đầu (khung chờ còn thì chờ tiếp, mất thì thả lại),
        để thời gian tạm dừng không bị tính là 'thả câu mà không thấy khung chờ' (= hết mồi)."""
        if self.trang_thai in (self.CHO, self.NGHI):
            # đợi game vẽ lại cho xong rồi mới xét khung chờ: bấm F khi cần còn ngoài nước là giật sớm, mất mồi
            self.trang_thai, self.vua_bat = self.NGHI, True
            self.het_nghi = max(getattr(self, "het_nghi", 0), now + 3.0, getattr(self, "cho_ve_lai_den", 0))

    def _het_moi(self):
        c = self.cfg
        if man_hinh_khoa():
            self._ve_nghi(1.0)
            return
        if (c["tu_ve_cho_cau"] and not getattr(self, "vua_thay_moi", False)
                and not getattr(self, "da_thu_ve", False) and self._buoc_ve_cho_cau()):
            return
        if not c["tu_thay_moi"]:
            self._tat_vi("Thả câu mà không thấy khung chờ cá: có lẽ hết mồi (tu_thay_moi đang tắt).")
            return
        if getattr(self, "vua_thay_moi", False):
            self.vua_thay_moi = False
            self._thay_moi_hong("Vừa dùng hộp mồi mà vẫn không thả câu được")
            return
        self.log.info("Thả câu mà không thấy khung chờ cá: có lẽ hết mồi. Mở túi tìm hộp mồi.")
        try:
            ok = self._thay_moi()
        except _BiNgat as e:
            self.log.info("Dừng thay mồi: %s", e)
            self.phim.nha_het()
            self._ve_nghi(1.0)
            return
        if ok:
            self.thong_ke["thay_moi"] = self.thong_ke.get("thay_moi", 0) + 1
            self.vua_thay_moi = True
            self._ve_nghi(1.0)
        else:
            self._thay_moi_hong("Hết mồi và không dùng được hộp mồi trong túi")

    def _di(self, giay):
        """Đi bộ: giay > 0 sang phải (D), < 0 sang trái (A)."""
        if abs(giay) < 0.03:
            return
        ms = abs(giay) * 1000
        self.phim.bam(self.cfg["phim_phai"] if giay > 0 else self.cfg["phim_trai"], (ms, ms))
        time.sleep(0.4)

    def _buoc_ve_cho_cau(self):
        """Thả câu không thấy khung chờ: có thể nhân vật bị lệch khỏi chỗ câu (A/D còn giữ lúc minigame tắt).
        Thử đứng ở vài chỗ quanh đó, ưu tiên hướng ngược lúc bị lệch; mỗi chỗ thả câu một lần.
        Thử hết mà không được thì về chỗ cũ, trả False để sang bước thay mồi. Trả True nếu vừa bước."""
        lo, hi = self.cfg["buoc_ve_giay"]
        if getattr(self, "ve", None) is None:
            huong, giay = getattr(self, "troi", (0, 0.0))
            if not huong:  # lần kéo trước không giữ A/D lúc tắt: không có lý do bị lệch, khỏi đi lung tung
                return False
            u = min(hi, max(lo, giay))
            dich = [-huong * u, -huong * 2 * u, -huong * 3 * u, huong * u, huong * 2 * u]
            self.ve = {"dich": dich, "o": 0.0}
            self.log.info("Thả câu mà không thấy khung chờ cá: có thể nhân vật đã lệch khỏi chỗ câu (lần kéo trước "
                          "tắt lúc đang giữ %s ~%.2f giây). Thử bước về trước khi thay mồi.",
                          self.cfg["phim_trai"] if huong < 0 else self.cfg["phim_phai"], giay)
        ve = self.ve
        if not ve["dich"]:
            self._di(-ve["o"])
            self.log.info("Bước về các chỗ quanh đó vẫn không thả câu được: về chỗ cũ, chuyển sang thay mồi.")
            self.ve, self.da_thu_ve = None, True
            return False
        dich = ve["dich"].pop(0)
        self.phim.nha_het()
        self._di(dich - ve["o"])
        ve["o"] = dich
        self.log.info("Bước về: đứng ở %+.2f giây đi bộ so với chỗ hỏng (%s = phải), thả câu lại",
                      dich, self.cfg["phim_phai"])
        self._ve_nghi(0.8)
        return True

    def _thay_moi_hong(self, ly_do):
        n = getattr(self, "so_thay_moi_hong", 0) + 1
        self.so_thay_moi_hong = n
        if getattr(self, "so_lan_cuu", 0) or n >= 5:
            self._cuu_hoac_tat(f"{ly_do} ({n} lần liền). Xem ảnh trong thư mục anh_chan_doan; "
                               "nếu hết hộp mồi thì mua thêm ở Thương hội Bến Thương.")
            return
        self.log.info("%s (lần %d/5): nghỉ 60 giây rồi thả câu lại", ly_do, n)
        self._ve_nghi(60.0)

    def _chup_game(self):
        if cua_so_truoc()[0] != self.hwnd:
            raise _BiNgat("game không còn ở trước")
        return chup(*khung_client(self.hwnd))

    def _con_luu(self, loai, toi_da, bat_buoc=False):
        """True nếu được lưu ảnh chẩn đoán (công tắc luu_anh_chan_doan, hoặc bat_buoc cho lỗi quan trọng)
        và loại này chưa đủ toi_da ảnh lần chạy này."""
        if not (self.cfg["luu_anh_chan_doan"] or bat_buoc):
            return False
        dem = self.__dict__.setdefault("so_anh_da_luu", {})
        dem[loai] = dem.get(loai, 0) + 1
        return dem[loai] <= toi_da

    def _luu(self, anh, ten, bat_buoc=False):
        if not self._con_luu(ten, 10 if bat_buoc and not self.cfg["luu_anh_chan_doan"] else 20, bat_buoc):
            return "(không lưu ảnh)"
        p = thu_muc_goc() / "anh_chan_doan" / time.strftime(f"{ten}_%H%M%S.png")
        p.parent.mkdir(parents=True, exist_ok=True)
        luu_png(p, anh)
        return p.name

    def _thay_moi(self):
        c, hwnd = self.cfg, self.hwnd
        o = None
        for lan in range(3):
            if lan:
                # có thể bảng thông báo / hộp thoại đang che, hoặc phím B trước bị nuốt: đóng hết rồi mở lại
                self.phim.bam("ESC")
                time.sleep(1.0)
            self.phim.bam(c["phim_tui"])
            for _ in range(10):
                time.sleep(0.5)
                anh = self._chup_game()
                o = tim_o_tim_tui(anh)
                if o:
                    break
            if o:
                break
            self.log.info("Bấm %s lần %d mà không thấy túi đồ mở (ảnh: %s)", c["phim_tui"], lan + 1,
                          self._luu(anh, f"tui_khong_mo{lan + 1}", True))
        if not o:
            self.phim.bam("ESC")
            return False
        x0, y0, x1, y1 = o
        hb = y1 - y0  # chiều cao ô tìm: mọi khoảng cách trong túi tính theo nó (đúng cả bố cục to lẫn gọn)
        self._chup_game()
        bam_chuot(hwnd, (x0 + x1) / 2, (y0 + y1) / 2)  # ô "Tìm theo tên"
        time.sleep(0.25)
        for _ in range(15):
            self.phim.bam("BACK", (20, 40))
        go_chu(c["chu_tim_moi"])
        time.sleep(0.7)
        self._chup_game()
        o_dau = (x0 + 1.05 * hb, y1 + 1.6 * hb)  # ô đầu tiên trong kết quả tìm
        bam_chuot(hwnd, *o_dau)
        # Cửa sổ to: chi tiết món hiện bên phải ô tìm. Cửa sổ nhỏ (bố cục gọn): chi tiết thay chỗ lưới đồ,
        # nút Dùng to hơn. Thử cả hai mẫu trong vùng từ ô tìm trở xuống / sang phải, lấy chỗ khớp nhất.
        # Máy chậm (VPS) thì kết quả tìm và chi tiết món hiện trễ: chờ tới 6 giây, giữa chừng bấm lại ô đầu.
        # Cửa sổ game nhỏ hơn lúc chụp mẫu (VPS 1280x680) thì nút vẽ nhỏ hơn: khớp đúng cỡ hỏng thì dò nhiều cỡ.
        bat_dau, da_bam_lai, nut, nut_nc, ok = time.monotonic(), False, None, None, False
        while True:
            time.sleep(0.7)
            anh = self._chup_game()
            H, W = anh.shape[:2]
            vung = (x0 - 0.05 * W, y0 - 2 * hb, W, y1 + 0.35 * H)
            nut = nut_nc = None
            for ten_mau in ("nut_dung.png", "nut_dung_gon.png"):
                kq = tim_mau(anh, ten_mau, vung)
                if kq and (nut is None or kq[2] < nut[2]):
                    nut = kq
            if nut and nut[2] <= c["lech_nut_dung_toi_da"]:
                ok, mo_ta = True, f"lệch {nut[2]:.0f}"
                break
            for ten_mau in ("nut_dung.png", "nut_dung_gon.png"):
                kq = tim_mau_nhieu_co(anh, ten_mau, vung)
                if kq and (nut_nc is None or kq[2] < nut_nc[2]):
                    nut_nc = kq
            if nut_nc and nut_nc[2] <= c["lech_nut_dung_nhieu_co_toi_da"]:
                nut, ok, mo_ta = nut_nc, True, f"nhiều cỡ: lệch {nut_nc[2]:.2f}, cỡ {nut_nc[3]:.2f}"
                break
            da_lau = time.monotonic() - bat_dau
            if da_lau > 10.0:
                break
            if da_lau > 2.5 and not da_bam_lai:
                da_bam_lai = True
                bam_chuot(hwnd, *o_dau)
        if not ok:
            self.log.info("Không thấy nút Dùng (lệch %s; nhiều cỡ %s), có lẽ hết hộp mồi. Đã lưu %s",
                          "?" if not nut else f"{nut[2]:.0f}",
                          "?" if not nut_nc else f"{nut_nc[2]:.2f} cỡ {nut_nc[3]:.2f}",
                          self._luu(anh, "tui_khong_dung", True))
            self.phim.bam("ESC")
            return False
        bam_chuot(hwnd, nut[0], nut[1])
        time.sleep(0.8)
        anh = self._chup_game()
        self.log.info("Đã bấm Dùng hộp mồi (%s), lưu %s. Đóng túi, câu tiếp.", mo_ta, self._luu(anh, "da_dung_moi"))
        self.phim.bam("ESC")  # đóng túi (ESC đóng cả túi ở cả hai bố cục)
        time.sleep(0.6)
        return True

    def _ghi_csv(self, now, k, cuon, huong):
        """Mỗi khung hình lúc kéo ghi một dòng: để xem lực căng thay đổi thế nào với từng loại cá."""
        if not self.cfg["luu_anh_chan_doan"]:
            return
        p = thu_muc_goc() / "anh_chan_doan" / time.strftime("keo2_%Y%m%d.csv")
        p.parent.mkdir(exist_ok=True)
        moi = not p.exists()
        with p.open("a", encoding="utf-8") as f:
            if moi:
                f.write("gio,giay_tu_luc_giat,cang,chu,nghieng,giu_R,huong,nguong,dot_bien,vien_br,manh\n")
            s = k.get("cang")
            vb, manh = k.get("vien_br"), self.con.get("manh")
            f.write(f"{time.strftime('%H:%M:%S')},{now - self.con['bat_dau']:.2f},"
                    f"{'' if s is None else f'{s:.3f}'},{k['chu']},{k['tuong_quan']:+.2f},{int(cuon)},{huong},"
                    f"{self.con.get('nguong', 0):.2f},{self.con['dot_bien']:.2f},"
                    f"{'' if vb is None else round(vb)},{'' if manh is None else int(manh)}\n")

    def chay(self, chay_giay=0):
        bat_dau = time.monotonic()
        try:
            while True:
                if not self.buoc():
                    self.log.info("Nhấn %s: thoát.", self.nut_thoat.ten)
                    break
                if chay_giay and time.monotonic() - bat_dau >= chay_giay:
                    self.log.info("Hết %.0f giây chạy thử: thoát.", chay_giay)
                    break
                time.sleep(0.015)
        finally:
            self.phim.nha_het()
            self.log.info("Thống kê: %s", self.thong_ke)


# ---------------------------------------------------------------- dòng lệnh
_KHOA_MOT_BAN = None


def chi_mot_ban():
    """True nếu chưa có bản tool nào khác đang chạy. Hai bản cùng chạy sẽ cùng bấm phím, giật / thả lẫn nhau."""
    global _KHOA_MOT_BAN
    kernel32.CreateMutexW.argtypes = (ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR)
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    _KHOA_MOT_BAN = kernel32.CreateMutexW(None, False, "Local\\autocauca_cotienlo")
    return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS


def main():
    goc = thu_muc_goc()
    ap = argparse.ArgumentParser(description="Auto câu cá Cổ Tiên Lộ")
    ap.add_argument("--config", default=str(goc / "config.json"))
    ap.add_argument("--bat", action="store_true", help="bật ngay khi chạy")
    ap.add_argument("--chan-doan", action="store_true", help="chỉ nhìn và ghi log, không bấm phím")
    ap.add_argument("--chay-giay", type=float, default=0, help="tự thoát sau số giây này (để thử)")
    ap.add_argument("--phan-tich", metavar="ANH.png", help="phân tích một ảnh rồi thoát")
    a = ap.parse_args()
    cfg = doc_config(a.config)
    if a.phan_tich:
        kq = phan_tich(doc_png(a.phan_tich), cfg)
        print(json.dumps(kq, ensure_ascii=False, indent=1))
        return
    if not chi_mot_ban():
        sys.exit("Tool đang chạy ở một cửa sổ khác (dòng lệnh hoặc bảng điều khiển). Tắt bản đó trước.")
    file_log = Path(cfg["file_log"])
    log = tao_log(file_log if file_log.is_absolute() else goc / file_log)
    ac = AutoCauCa(cfg, log, chan_doan=a.chan_doan)
    if a.bat:
        ac.bat_tat(True)
    else:
        log.info("Đứng sát mép nước, chưa thả câu. Click vào trang game rồi nhấn %s để bật, %s để thoát.",
                 cfg["phim_bat_tat"], cfg["phim_thoat"])
    try:
        ac.chay(a.chay_giay)
    except KeyboardInterrupt:
        log.info("Ctrl+C: thoát.")


if __name__ == "__main__":
    main()
