"""Cửa sổ điều khiển cho tool auto câu cá: bật / tắt, chỉnh thông số, xem thống kê và log.

Chạy: python gui.py   (hoặc bấm đúp chay_giao_dien.bat)
Vòng câu chạy ở một luồng riêng; thông số sửa trên cửa sổ có hiệu lực ngay, bấm "Lưu" để ghi vào config.json.
"""
import json
import logging
import queue
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

import autocauca as ac

GOC = ac.thu_muc_goc()
FILE_CFG = GOC / "config.json"

# (khóa trong config, nhãn, kiểu, tham số)
#   kiểu "pt": phần trăm 0–100 (lưu 0..1) · "so": số · "khoang": [min, max] · "co": bật/tắt · "chu": chữ
NHOM = [
    ("Kéo cá thường (lực căng bắt đầu nhả R)", [
        ("nha_khi_cang_dau", "Trước cú vùng đầu tiên", "pt", (5, 60)),
        ("nha_khi_cang", "Sau cú vùng đầu tiên", "pt", (10, 80)),
    ]),
    ("Kéo cá vàng / cam (cá mạnh)", [
        ("nha_khi_cang_dau_ca_manh", "Trước cú vùng đầu tiên", "pt", (3, 50)),
        ("nha_khi_cang_ca_manh", "Sau cú vùng đầu tiên", "pt", (5, 60)),
        ("vien_ca_manh", "Viền B−R dưới mức này là cá mạnh", "so", (0, 100, 1)),
    ]),
    ("Phản xạ khi cá vùng", [
        ("nha_khi_sap_vung", "Nhả R khi thấy «Cá sắp vùng…»", "co", None),
        ("nha_them_sau_vung_giay", "Nhả thêm sau khi hết vùng (giây)", "so", (0, 3, 0.1)),
        ("tang_vot_moi_giay", "Lực căng tăng nhanh hơn (/giây) thì nhả", "so", (0.1, 5, 0.1)),
        ("nha_khi_cang_thap_nhat", "Ngưỡng nhả thấp nhất", "pt", (3, 50)),
        ("khoang_cuon_lai", "Xuống thêm bao nhiêu mới cuốn lại", "pt", (2, 40)),
        ("dung_phim_ad", "Cá lao thì giữ A / D kéo ngược (tắt = chỉ dùng R, không lo bị lệch chỗ)", "co", None),
        ("dao_huong_ad", "Đảo hướng A / D", "co", None),
    ]),
    ("Chờ cá cắn", [
        ("nguong_ca_can", "Độ nhạy nút Giật (thấp = nhạy)", "so", (50, 2000, 10)),
        ("phan_ung_ms", "Chờ trước khi giật (ms)", "khoang", (0, 1200, 10)),
        ("cho_ca_toi_da_giay", "Chờ tối đa rồi thả lại (giây)", "so", (10, 300, 5)),
        ("nghi_giua_lan_giay", "Nghỉ giữa hai lần thả (giây)", "khoang", (0, 30, 0.5)),
    ]),
    ("Mồi và tự tắt", [
        ("tu_thay_moi", "Hết mồi thì tự dùng hộp mồi trong túi", "co", None),
        ("tu_ve_cho_cau", "Bị lệch khỏi chỗ câu (A/D giữ lúc kéo xong) thì tự bước về", "co", None),
        ("luu_anh_chan_doan", "Tự lưu ảnh chẩn đoán (chỉ bật khi cần gửi lỗi)", "co", None),
        ("tu_tang_do_phan_giai", "VPS: tắt Remote Desktop xong thì đặt màn hình về cỡ lúc đang Remote Desktop", "co", None),
        ("chu_tim_moi", "Chữ gõ vào ô tìm của túi", "chu", None),
        ("dung_sau_lan_hong_lien_tiep", "Tự tắt sau ngần ấy lần hỏng liên tiếp", "so", (1, 50, 1)),
        ("so_lan_cuu_truoc_khi_tat", "Trước khi tắt: bấm ESC rồi câu lại tối đa ngần ấy lần", "so", (0, 50, 1)),
        ("dung_sau_phut", "Tự tắt sau (phút, 0 = không)", "so", (0, 1440, 5)),
    ]),
]


class LogVaoHang(logging.Handler):
    def __init__(self, hang):
        super().__init__()
        self.hang = hang
        self.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))

    def emit(self, record):
        self.hang.put(self.format(record))


class CuaSo:
    def __init__(self, goc):
        self.goc = goc
        self.cfg = ac.doc_config(FILE_CFG)
        file_log = Path(self.cfg["file_log"])
        self.log = ac.tao_log(file_log if file_log.is_absolute() else GOC / file_log)
        self.hang_log = queue.Queue()
        self.log.addHandler(LogVaoHang(self.hang_log))
        self.tool = ac.AutoCauCa(self.cfg, self.log)
        self.dang_chay = True
        self.bien = {}

        goc.title("Auto câu cá · bảng điều khiển")
        goc.minsize(560, 600)
        goc.protocol("WM_DELETE_WINDOW", self.thoat)
        self._ve()
        self._nap_tu_cfg()
        threading.Thread(target=self._vong_cau, daemon=True).start()
        self._cap_nhat()
        self.log.info("Mở cửa sổ điều khiển. Đứng sát mép nước, bấm «Bật», rồi click vào trang game. "
                      "Trong game: %s bật/tắt, %s chụp ảnh, %s thoát.",
                      self.cfg["phim_bat_tat"], self.cfg["phim_chup"], self.cfg["phim_thoat"])

    # ---------------------------------------------------------------- giao diện
    def _ve(self):
        g = self.goc
        st = ttk.Style()
        try:
            st.theme_use("vista")
        except tk.TclError:
            pass
        st.configure("To.TLabel", font=("Segoe UI", 13, "bold"))
        st.configure("Nho.TLabel", foreground="#555")

        tren = ttk.Frame(g, padding=(10, 10, 10, 4))
        tren.pack(fill="x")
        self.nut_bat = tk.Button(tren, text="▶  BẬT", width=10, font=("Segoe UI", 12, "bold"),
                                 bg="#2e7d32", fg="white", activebackground="#1b5e20", activeforeground="white",
                                 relief="flat", command=self.bat_tat)
        self.nut_bat.pack(side="left")
        o = ttk.Frame(tren, padding=(12, 0))
        o.pack(side="left", fill="x", expand=True)
        self.nhan_tt = ttk.Label(o, text="Đang tắt", style="To.TLabel")
        self.nhan_tt.pack(anchor="w")
        self.nhan_phu = ttk.Label(o, text="", style="Nho.TLabel")
        self.nhan_phu.pack(anchor="w")

        tk_ = ttk.Frame(g, padding=(10, 0, 10, 6))
        tk_.pack(fill="x")
        self.nhan_tk = {}
        for i, (khoa, ten) in enumerate([("tha", "Thả câu"), ("giat", "Giật"), ("keo", "Kéo xong"),
                                         ("het_gio", "Chờ quá lâu"), ("thay_moi", "Thay mồi")]):
            f = ttk.Frame(tk_, relief="groove", padding=(8, 2))
            f.grid(row=0, column=i, sticky="ew", padx=2)
            tk_.columnconfigure(i, weight=1)
            ttk.Label(f, text=ten, style="Nho.TLabel").pack()
            self.nhan_tk[khoa] = ttk.Label(f, text="0", font=("Segoe UI", 14, "bold"))
            self.nhan_tk[khoa].pack()

        # thanh lực căng trực tiếp
        lc = ttk.Frame(g, padding=(10, 0, 10, 6))
        lc.pack(fill="x")
        ttk.Label(lc, text="Lực căng").pack(side="left")
        self.ve_cang = tk.Canvas(lc, height=18, bg="#2b2118", highlightthickness=0)
        self.ve_cang.pack(side="left", fill="x", expand=True, padx=8)
        self.nhan_cang = ttk.Label(lc, text="–", width=24)
        self.nhan_cang.pack(side="left")

        so = ttk.Notebook(g)
        so.pack(fill="both", expand=True, padx=10, pady=4)

        # thẻ thông số (cuộn được)
        the_ts = ttk.Frame(so)
        so.add(the_ts, text="Thông số")
        nut = ttk.Frame(the_ts, padding=(0, 4))
        nut.pack(side="bottom", fill="x")
        ttk.Button(nut, text="Lưu vào config.json", command=self.luu).pack(side="right", padx=2)
        ttk.Button(nut, text="Về mặc định", command=self.mac_dinh).pack(side="right", padx=2)
        ttk.Label(nut, text="Sửa xong là tool dùng ngay; bấm Lưu để lần sau vẫn giữ.", style="Nho.TLabel"
                  ).pack(side="left", padx=4)
        canvas = tk.Canvas(the_ts, highlightthickness=0)
        cuon = ttk.Scrollbar(the_ts, orient="vertical", command=canvas.yview)
        trong = ttk.Frame(canvas, padding=6)
        trong.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        cid = canvas.create_window((0, 0), window=trong, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(cid, width=e.width))
        canvas.configure(yscrollcommand=cuon.set)
        canvas.pack(side="left", fill="both", expand=True)
        cuon.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))
        for ten_nhom, muc in NHOM:
            lf = ttk.LabelFrame(trong, text=ten_nhom, padding=(8, 4))
            lf.pack(fill="x", pady=4)
            lf.columnconfigure(0, minsize=300)
            lf.columnconfigure(1, weight=1)
            for r, (khoa, nhan, kieu, tham) in enumerate(muc):
                self._o_nhap(lf, r, khoa, nhan, kieu, tham)


        # thẻ log
        the_log = ttk.Frame(so)
        so.add(the_log, text="Nhật ký")
        self.o_log = tk.Text(the_log, height=12, wrap="word", font=("Consolas", 9), state="disabled")
        sb = ttk.Scrollbar(the_log, command=self.o_log.yview)
        self.o_log.configure(yscrollcommand=sb.set)
        self.o_log.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        duoi = ttk.Frame(g, padding=(10, 2, 10, 8))
        duoi.pack(fill="x")
        self.bien_tren = tk.BooleanVar(value=False)
        ttk.Checkbutton(duoi, text="Luôn nằm trên (đừng để che khung câu trong game)",
                        variable=self.bien_tren, command=lambda: self.goc.attributes("-topmost", self.bien_tren.get())
                        ).pack(side="left")
        ttk.Button(duoi, text="Mở thư mục ảnh", command=self.mo_anh).pack(side="right")

    def _o_nhap(self, cha, r, khoa, nhan, kieu, tham):
        ttk.Label(cha, text=nhan).grid(row=r, column=0, sticky="w", pady=2)
        if kieu == "pt":
            v = tk.DoubleVar()
            nh = ttk.Label(cha, width=5, anchor="e")
            sc = ttk.Scale(cha, from_=tham[0], to=tham[1], variable=v,
                           command=lambda _=None, v=v, nh=nh, k=khoa: self._doi_pt(k, v, nh))
            sc.grid(row=r, column=1, sticky="ew", padx=8)
            nh.grid(row=r, column=2, sticky="e")
            self.bien[khoa] = (kieu, v, nh)
        elif kieu == "so":
            v = tk.StringVar()
            sp = ttk.Spinbox(cha, from_=tham[0], to=tham[1], increment=tham[2], textvariable=v, width=8,
                             command=lambda k=khoa: self._doi_so(k))
            sp.grid(row=r, column=2, sticky="e")
            sp.bind("<FocusOut>", lambda e, k=khoa: self._doi_so(k))
            sp.bind("<Return>", lambda e, k=khoa: self._doi_so(k))
            self.bien[khoa] = (kieu, v, tham)
        elif kieu == "khoang":
            f = ttk.Frame(cha)
            f.grid(row=r, column=2, sticky="e")
            v1, v2 = tk.StringVar(), tk.StringVar()
            for i, v in enumerate((v1, v2)):
                sp = ttk.Spinbox(f, from_=tham[0], to=tham[1], increment=tham[2], textvariable=v, width=6,
                                 command=lambda k=khoa: self._doi_so(k))
                sp.pack(side="left")
                sp.bind("<FocusOut>", lambda e, k=khoa: self._doi_so(k))
                sp.bind("<Return>", lambda e, k=khoa: self._doi_so(k))
                if i == 0:
                    ttk.Label(f, text=" – ").pack(side="left")
            self.bien[khoa] = (kieu, (v1, v2), tham)
        elif kieu == "co":
            v = tk.BooleanVar()
            ttk.Checkbutton(cha, variable=v, command=lambda k=khoa, v=v: self._dat(k, bool(v.get()))
                            ).grid(row=r, column=2, sticky="e")
            self.bien[khoa] = (kieu, v, None)
        elif kieu == "chu":
            v = tk.StringVar()
            e = ttk.Entry(cha, textvariable=v, width=12)
            e.grid(row=r, column=2, sticky="e")
            e.bind("<FocusOut>", lambda _e, k=khoa, v=v: self._dat(k, v.get().strip() or "giun"))
            self.bien[khoa] = (kieu, v, None)

    # ---------------------------------------------------------------- thông số
    def _dat(self, khoa, gia_tri):
        if self.cfg.get(khoa) != gia_tri:
            self.cfg[khoa] = gia_tri  # vòng câu đọc thẳng từ dict này nên có hiệu lực ngay
            self.da_sua = True

    def _doi_pt(self, khoa, v, nh):
        pt = round(v.get())
        nh.configure(text=f"{pt}%")
        self._dat(khoa, round(pt / 100, 2))

    def _doi_so(self, khoa):
        kieu, v, tham = self.bien[khoa]
        try:
            if kieu == "khoang":
                a, b = sorted(float(x.get().replace(",", ".")) for x in v)
                gt = [a, b]
                if tham[2] >= 1:
                    gt = [int(a), int(b)]
            else:
                gt = float(v.get().replace(",", "."))
                gt = min(max(gt, tham[0]), tham[1])
                if tham[2] >= 1:
                    gt = int(gt)
            self._dat(khoa, gt)
        except ValueError:
            self._nap_mot(khoa)

    def _nap_mot(self, khoa):
        kieu, v, tham = self.bien[khoa]
        gt = self.cfg[khoa]
        if kieu == "pt":
            v.set(round(gt * 100))
            tham.configure(text=f"{round(gt * 100)}%")
        elif kieu == "khoang":
            v[0].set(gt[0])
            v[1].set(gt[1])
        else:
            v.set(gt)

    def _nap_tu_cfg(self):
        for khoa in self.bien:
            self._nap_mot(khoa)
        self.da_sua = False

    def luu(self):
        for khoa, (kieu, _, _) in self.bien.items():
            if kieu in ("so", "khoang"):
                self._doi_so(khoa)
        cu = json.loads(FILE_CFG.read_text(encoding="utf-8")) if FILE_CFG.exists() else {}
        cu.update({k: self.cfg[k] for k in ac.CONFIG_MAC_DINH})
        FILE_CFG.write_text(json.dumps(cu, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        self.da_sua = False
        self.log.info("Đã lưu thông số vào %s", FILE_CFG.name)

    def mac_dinh(self):
        if not messagebox.askyesno("Về mặc định", "Đặt mọi thông số trên cửa sổ về giá trị mặc định?\n"
                                   "(Chưa ghi vào config.json cho tới khi bấm Lưu.)"):
            return
        for khoa in self.bien:
            self.cfg[khoa] = ac.CONFIG_MAC_DINH[khoa]
        self._nap_tu_cfg()
        self.da_sua = True
        self.log.info("Đã đặt thông số về mặc định (chưa lưu)")

    # ---------------------------------------------------------------- điều khiển
    def bat_tat(self):
        self.tool.lenh = not self.tool.dang_bat

    def mo_anh(self):
        p = GOC / "anh_chan_doan"
        p.mkdir(exist_ok=True)
        import os
        os.startfile(p)

    def _vong_cau(self):
        loi_lien = 0
        while self.dang_chay:
            try:
                if not self.tool.buoc():
                    self.log.info("Nhấn %s: thoát.", self.cfg["phim_thoat"])
                    self.goc.after(0, self.thoat)
                    break
                loi_lien = 0
                time.sleep(0.015)
            except Exception:
                # một lỗi lẻ (vd. không ghi được ảnh) không được làm chết cả vòng câu
                loi_lien += 1
                self.log.exception("Vòng câu bị lỗi (lần %d liền), thử chạy tiếp", loi_lien)
                self.tool.phim.nha_het()
                if loi_lien >= 20:
                    self.log.error("Lỗi liên tục, dừng vòng câu")
                    self.tool.dang_bat = False
                    break
                time.sleep(1.0)
        self.tool.phim.nha_het()

    def _cap_nhat(self):
        t = self.tool
        while not self.hang_log.empty():
            dong = self.hang_log.get()
            if "khung kéo:" in dong or "không thấy khung kéo" in dong:
                continue  # dòng chẩn đoán dày đặc, chỉ có trong file log
            self.o_log.configure(state="normal")
            self.o_log.insert("end", dong + "\n")
            if int(self.o_log.index("end-1c").split(".")[0]) > 800:
                self.o_log.delete("1.0", "200.0")
            self.o_log.see("end")
            self.o_log.configure(state="disabled")

        if t.dang_bat:
            self.nut_bat.configure(text="■  TẮT", bg="#c62828", activebackground="#8e0000")
            if t.dang_o_game and getattr(t, "anh_den", False):
                self.nhan_tt.configure(text="Tạm dừng: game đang màn hình đen")
            elif t.dang_o_game:
                self.nhan_tt.configure(text=f"Đang chạy · {t.trang_thai}")
            else:
                self.nhan_tt.configure(text="Tạm dừng: màn hình bị khóa / RDP đã ngắt" if getattr(t, "man_khoa", False)
                                       else "Đang chờ: click vào trang game")
        else:
            self.nut_bat.configure(text="▶  BẬT", bg="#2e7d32", activebackground="#1b5e20")
            self.nhan_tt.configure(text="Đang tắt")
        phu = f"Hỏng liên tiếp {t.hong_lien_tiep}/{self.cfg['dung_sau_lan_hong_lien_tiep']}"
        con = getattr(t, "con", None)
        if t.trang_thai == t.KEO and con:
            phu += " · cá " + ("chưa rõ phẩm" if con.get("manh") is None else "MẠNH (vàng/cam)" if con["manh"] else "thường")
            phu += f" · nhả từ {con.get('nguong', 0):.0%}"
        if getattr(self, "da_sua", False):
            phu += " · thông số đã sửa, chưa lưu"
        self.nhan_phu.configure(text=phu)
        for khoa, nh in self.nhan_tk.items():
            nh.configure(text=str(t.thong_ke.get(khoa, 0)))

        c = self.ve_cang
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        k = (getattr(t, "kq_cuoi", None) or {}).get("keo") if t.dang_bat else None
        if k and k.get("cang") is not None and t.trang_thai == t.KEO:
            s = k["cang"]
            mau = "#4fc08d" if s < 0.55 else "#f2c14e" if s < 0.8 else "#e2553f"
            c.create_rectangle(0, 0, w * s, h, fill=mau, width=0)
            if con and con.get("nguong"):
                x = w * con["nguong"]
                c.create_line(x, 0, x, h, fill="#ffffff", dash=(3, 2))
            self.nhan_cang.configure(text=f"{s:.0%} · {k['chu']} · {'giữ R' if 'R' in t.phim.dang_giu else 'nhả'}")
        else:
            self.nhan_cang.configure(text="–")
        self.goc.after(100, self._cap_nhat)

    def thoat(self):
        if getattr(self, "da_sua", False) and self.dang_chay:
            tl = messagebox.askyesnocancel("Thoát", "Thông số đã sửa chưa lưu. Lưu vào config.json trước khi thoát?")
            if tl is None:
                return
            if tl:
                self.luu()
        self.dang_chay = False
        self.tool.dang_bat = False
        self.tool.phim.nha_het()
        self.log.info("Thống kê: %s", self.tool.thong_ke)
        self.goc.destroy()


def main():
    if not ac.chi_mot_ban():
        r = tk.Tk()
        r.withdraw()
        messagebox.showwarning("Auto câu cá", "Tool đang chạy ở một cửa sổ khác. Tắt bản đó trước rồi mở lại.")
        return
    goc = tk.Tk()
    try:
        goc.tk.call("tk", "scaling", goc.winfo_fpixels("1i") / 72)
    except tk.TclError:
        pass
    CuaSo(goc)
    goc.mainloop()


if __name__ == "__main__":
    main()
