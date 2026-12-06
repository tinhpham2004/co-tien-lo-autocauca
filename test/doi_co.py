"""Đổi cỡ cửa sổ game. Dùng: python test/doi_co.py 1280 760  |  python test/doi_co.py max"""
import sys, ctypes
from ctypes import wintypes
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac
h = ac.tim_cua_so_game(ac.CONFIG_MAC_DINH)
u = ac.user32
if sys.argv[1] == "max":
    u.ShowWindow(h, 3)
else:
    u.ShowWindow(h, 9)
    u.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT)
    u.SetWindowPos(h, None, 40, 40, int(sys.argv[1]), int(sys.argv[2]), 0x0004)
print("client:", ac.khung_client(h))
