"""Chạy thử cửa sổ điều khiển: bấm Bật, đưa game lên trước, chạy N giây, chụp cửa sổ điều khiển, rồi thoát."""
import subprocess, sys, threading, time, tkinter as tk
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac, gui
giay = float(sys.argv[1]) if len(sys.argv) > 1 else 60
goc = tk.Tk(); cs = gui.CuaSo(goc)
def kich_ban():
    time.sleep(1.5)
    cs.goc.after(0, cs.bat_tat)
    time.sleep(0.5)
    ac.dua_len_truoc(ac.tim_cua_so_game(ac.CONFIG_MAC_DINH))
    t0 = time.time(); i = 0
    while time.time() - t0 < giay:
        time.sleep(giay / 3)
        subprocess.run([sys.executable, str(Path(__file__).parent / "chup_ui.py"), "bảng điều khiển", f"ui_chay_{i}"])
        i += 1
    cs.dang_chay = False
    cs.goc.after(0, cs.goc.destroy)
threading.Thread(target=kich_ban, daemon=True).start()
goc.mainloop()
print("Thống kê:", cs.tool.thong_ke)
