"""Chụp cửa sổ đang ở trước, lưu PNG vào test/anh/<ten>.png. Dùng: python test/do_anh.py ten"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac  # noqa: E402

ten = sys.argv[1]
time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 0)
hwnd, td = ac.cua_so_truoc()
anh = ac.chup(*ac.khung_client(hwnd))
out = Path(__file__).resolve().parent / "anh" / f"{ten}.png"
out.parent.mkdir(exist_ok=True)
ac.luu_png(out, anh)
print(td, anh.shape, "->", out)
