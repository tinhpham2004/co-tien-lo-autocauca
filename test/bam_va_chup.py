"""Đưa cửa sổ game lên trước, làm một chuỗi thao tác rồi chụp.
Dùng: python test/bam_va_chup.py ten_anh  phim:B  cho:0.8  click:0.5,0.4  go:giun  chup
  phim:X    bấm phím X
  click:x,y bấm chuột trái ở toạ độ tỉ lệ (0..1) trong vùng client, hoặc pixel nếu > 1
  go:chu    gõ chữ (a-z, 0-9, dấu cách)
  cho:giay  chờ
  chup      chụp, lưu test/anh/ten_anh_N.png"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import autocauca as ac  # noqa: E402

ten = sys.argv[1]
hwnd = ac.tim_cua_so_game(ac.CONFIG_MAC_DINH)
if not hwnd:
    sys.exit("Không thấy cửa sổ game")
ac.dua_len_truoc(hwnd)
time.sleep(0.4)
phim = ac.BanPhim()
n = 0
for lenh in sys.argv[2:]:
    loai, _, gt = lenh.partition(":")
    if loai == "phim":
        phim.bam(gt)
    elif loai == "cho":
        time.sleep(float(gt))
    elif loai == "click":
        x, y = (float(v) for v in gt.split(","))
        ac.bam_chuot(hwnd, x, y)
    elif loai == "go":
        ac.go_chu(gt)
    elif loai == "chup":
        anh = ac.chup(*ac.khung_client(hwnd))
        out = Path(__file__).resolve().parent / "anh" / f"{ten}_{n}.png"
        ac.luu_png(out, anh)
        print("->", out)
        n += 1
