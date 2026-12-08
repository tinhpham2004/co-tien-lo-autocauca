# Auto câu cá Cổ Tiên Lộ

Tool tự câu cá bằng cách nhìn màu trên màn hình rồi bấm phím như người chơi. Nhóm phát triển game đã đồng ý cho dùng tool này. Bạn nên giữ lại tin nhắn đồng ý đó, phòng khi bị khóa nhầm.

- Tool chỉ chụp cửa sổ game đang ở trước, rồi gửi phím F / R / A / D bằng `SendInput` của Windows. Chỉ khi hết mồi, tool mới bấm thêm B, ESC, gõ chữ và bấm chuột trong túi đồ.
- Không đọc bộ nhớ game, không sửa gói tin, không đụng tới mạng.
- Game không ở trước, hoặc bị thu nhỏ, thì tool tạm dừng và nhả hết phím.
- Tool chỉ gửi phím vào cửa sổ của trình duyệt (`chuong_trinh_game`), không bao giờ gửi vào app khác dù tiêu đề cửa sổ có chữ "Cổ Tiên Lộ".
- Cần Python 3.13 và numpy (máy này đã có sẵn cả hai).

## Cách dùng bằng bảng điều khiển (dễ nhất)

1. Mua mồi, đứng sát mép nước (chỗ hiện chữ «F · Câu cá»). **Đừng thả câu sẵn.**
2. Bấm đúp `chay_giao_dien.bat`. Hoặc chạy lệnh:
   ```powershell
   python gui.py
   ```
3. Bấm **▶ BẬT**, rồi click vào chỗ trống trong trang game. Tool chỉ chạy khi cửa sổ game đang ở trước.
4. Bảng điều khiển có:
   - **Trạng thái**: đang chờ cá / kéo cá, phẩm cá đang kéo (thường hay MẠNH), lực căng bắt đầu nhả.
   - **Thống kê**: số lần thả câu, giật, kéo xong, chờ quá lâu, thay mồi.
   - **Thanh lực căng**: lực căng lúc đang kéo. Vạch trắng đứt là mức tool sẽ nhả R.
   - **Thẻ Thông số**: kéo thanh trượt hoặc sửa số. Sửa xong tool dùng ngay. Bấm **Lưu vào config.json** để lần sau vẫn giữ.
   - **Thẻ Nhật ký**: việc tool vừa làm.
5. Trong game vẫn dùng được F8 (bật/tắt), F9 (chụp ảnh), F10 (thoát).

Đừng bật «Luôn nằm trên» khi bảng điều khiển đè lên khung câu trong game. Tool nhìn màn hình, nên nếu bảng che mất khung kéo thì tool sẽ đọc sai. Mỗi lúc chỉ chạy được một bản tool. Mở bản thứ hai thì tool báo lỗi, để hai bản không cùng bấm phím.

## Cách dùng bằng dòng lệnh

1. Mua mồi ở chợ Thương hội Bến Thương, rồi đứng sát mép nước (chỗ hiện chữ «F · Câu cá»). **Đừng thả câu sẵn.**
2. Mở PowerShell trong thư mục này và chạy:
   ```powershell
   python autocauca.py
   ```
3. Click một lần vào chỗ trống trong trang game (đừng click vào ô chat), rồi nhấn **F8** để bật.
4. Tool tự lặp vòng: thả câu (F), chờ cá cắn, giật (F), kéo (giữ R, nhả khi dây căng hoặc cá vùng, giữ A/D khi cá lao), nghỉ 2,5–4,5 giây rồi thả lại.
5. Nhấn **F8** để tắt, **F10** để thoát.

Mọi việc tool làm được ghi vào `autocauca.log`. Có 5 lần liền không câu được (đứng sai chỗ, không nhận ra khung) thì tool tự tắt và kêu "bíp".

### Hết mồi: tool tự dùng hộp mồi

Thả câu được thì game hiện khung giấy "Đang chờ cá" ở giữa dưới màn hình. Bấm F mà 2,5 giây sau khung này vẫn chưa hiện, tool coi là hết mồi và tự làm như sau:

1. Bấm **B** mở túi đồ.
2. Bấm vào ô "Tìm theo tên", gõ `giun`.
3. Bấm ô đầu tiên trong kết quả (Hộp mồi giun).
4. Tìm nút **Dùng** trong khung bên phải (so với hình mẫu `mau/nut_dung.png`) rồi bấm.
5. Bấm ESC đóng túi, rồi thả câu tiếp.

Trong lúc làm, tool có di chuột và bấm chuột. Đừng động vào chuột vài giây đó. Nếu bạn chuyển sang cửa sổ khác thì tool dừng việc thay mồi.

Tool tự tắt và kêu "bíp" khi:
- túi không mở,
- không thấy nút Dùng (túi hết hộp mồi),
- hoặc vừa dùng hộp mồi mà vẫn không thả câu được.

Mỗi lần thay mồi, tool lưu ảnh `anh_chan_doan/da_dung_moi_*.png`. Khi gặp lỗi thì lưu `tui_khong_mo_*.png` hoặc `tui_khong_dung_*.png`.

Lưu ý: đừng bấm Alt khi focus đang ở trang game. Brave sẽ chuyển focus lên thanh menu, và mọi phím sau đó không vào game nữa. Lỡ bấm rồi thì click lại vào trang game.

## Tool nhận biết những gì

Màu lấy từ mã giao diện của game:

| Lúc | Tool nhìn | Tool làm |
|---|---|---|
| Chờ cá | Nút GIẬT đổi từ hình phao sang hình vàng chói (tia nắng) | Chờ 150–380 ms rồi bấm F |
| Kéo cá | Độ dài phần màu trên thanh lực căng, so với vạch trắng ở mốc 80% (màu thanh trong game đổi dần nên không dựa vào màu) | Trước cú vùng đầu tiên: nhả R từ 15%. Sau đó: nhả từ 55% (cá thường) hoặc 20% (cá mạnh) |
| | Màu viền quanh bóng cá trong 1,5 giây đầu (xanh = cá thường, vàng/cam = cá hiếm/huyền thoại) | Cá viền vàng/cam: giữ lực căng thấp cả trận (10% trước cú vùng đầu, 20% sau đó) |
| | Chữ đỏ "Cá vùng! Nhả dây!" | Nhả R |
| | Chữ vàng nâu "Cá sắp vùng…" | Nhả R nếu thanh không còn xanh |
| | Chữ xanh dương "Cá lao sang …" và bóng cá nghiêng | Đầu cá ngóc lên (cá lao phải) thì giữ A; chúc xuống thì giữ D |
| | Còn lại | Giữ R để cuốn |

## Kết quả thử với game thật (06/12/2026, Khê Cốc)

7 lần kéo: 5 con chắc chắn lên bờ, 1 lần đứt dây (cá vùng ngay lúc đang cuốn ở mức căng 70%), 1 lần không rõ. Sau lần đó, ngưỡng nhả hạ từ 70% xuống 55%, nhưng mức mới chưa được thử lại.

### Cá vàng, cá cam (sức vùng cao)

Thử thật 06/12 sau khi sửa: tool nhận ra cá viền cam (B−R 21), giữ lực căng dưới 28% suốt trận. Câu được **Kim Lý huyền thoại 192 cm**, kéo mất 25 giây.

Đo 20 con ở Khê Cốc tối 06/12 (file `anh_chan_doan/keo_20261206.csv`):
- Cú vùng có chữ "Cá sắp vùng…" báo trước khoảng 1 giây (17 lần): tool nhả kịp, lực căng chỉ còn 1–10%. Không nguy hiểm.
- Cú vùng **không báo trước** (3 lần, đều là cú đầu tiên, ở giây 1–4): lực căng tăng thêm 34–70% chỉ trong 0,1–0,2 giây. Đây là lúc đứt dây. Lần +70% là cá viền vàng.

Vì vậy:
- Trước cú vùng đầu tiên, tool giữ lực căng dưới 15%.
- Cá viền vàng/cam thì giữ dưới 10–20% suốt trận, vì 20% + 70% vẫn dưới mức đứt.
- Thấy một cú vùng đẩy lực căng hơn 30% thì tool cũng coi con đó là cá mạnh.

Mỗi con, log ghi một dòng "Phẩm cá: …". Tool cũng ghi từng khung hình vào `anh_chan_doan/keo2_YYYYMMDD.csv` (thêm cột `vien_br`, `manh`).

Nếu vẫn đứt dây với cá cam, hạ `nha_khi_cang_ca_manh` và `nha_khi_cang_dau_ca_manh` trong `config.json` xuống, rồi gửi file csv để chỉnh tiếp.

## Cỡ cửa sổ game

Đã thử thật ở 2 cỡ (06/12): cửa sổ phóng to 1920×1020 và cửa sổ nhỏ 1262×751.
- Cửa sổ nhỏ thì game đổi sang **bố cục gọn**: thanh nút góc phải gom lại thành nút "Menu", túi đồ hiện khác, nút Dùng to hơn. Tool có mẫu cho cả hai bố cục (`mau/nut_dung.png`, `mau/nut_dung_gon.png`) và tự chọn mẫu khớp hơn.
- Ở 1262×751, tool câu được 3/3 con (có 1 con cá mạnh). Thay mồi chạy khô (không bấm Dùng) thì tìm đúng nút.
- Nhỏ hơn khoảng 1260×750 thì chưa thử. Nên để cửa sổ từ 1280×720 trở lên.
- Không đổi zoom của trình duyệt (Ctrl + / Ctrl −). Hình mẫu nút Dùng được chụp ở zoom 100%.
- Cửa sổ game phải hiện ra và ở trước. Không được thu nhỏ xuống thanh tác vụ, không để cửa sổ khác che lên.

## Ảnh chẩn đoán

Mặc định tool **không tự lưu ảnh** và không ghi file CSV lực căng (từ v1.8). Khi cần gửi lỗi để dò, bật "Tự lưu ảnh chẩn đoán" trên bảng điều khiển (`luu_anh_chan_doan`). Lúc đó tool lưu ảnh vào `anh_chan_doan/`, mỗi loại tối đa 10–20 ảnh mỗi lần chạy. Phím F9 vẫn chụp một ảnh khi bạn tự bấm. Riêng lúc thay mồi bị lỗi (không mở được túi, không thấy nút Dùng) tool **luôn** lưu vài ảnh `tui_khong_mo*` / `tui_khong_dung*` để biết lý do. Từ v1.9, thay mồi lỗi thì tool nghỉ 60 giây rồi thả câu lại, 5 lần liền mới tự tắt. Từ v1.12, đến lúc sắp tự tắt vì không câu được, tool thử bước cuối: bấm ESC (đóng bảng/thông báo có thể đang đè lên) rồi câu lại; không được thì ESC rồi câu lại nữa, tối đa 10 lần (`so_lan_cuu_truoc_khi_tat`) mới tắt hẳn. Câu lên được một con là thôi. Từ v1.13, nếu minigame kéo cá tắt đúng lúc tool đang giữ A/D thì nhân vật có thể bước lệch khỏi chỗ câu (A/D cũng là phím đi bộ). Khi thả câu mà không thấy khung chờ cá, tool thử bước ngược lại vài chỗ quanh đó (`tu_ve_cho_cau`, `buoc_ve_giay`) trước khi coi là hết mồi; không được mới quay về chỗ cũ và thay mồi. Từ v1.10, nếu cửa sổ game nhỏ (ví dụ VPS 1280x680) làm nút Dùng nhỏ hơn mẫu, tool tự dò nút ở nhiều cỡ. File nhật ký tự xoay vòng, tổng tối đa khoảng 6 MB.

## Treo trên VPS (Remote Desktop)

Bình thường, bấm X đóng Remote Desktop thì Windows khóa phiên làm việc: game ngừng vẽ hình, phím không tới game.

**Cách nên dùng: chạy `cai_giu_game.bat` một lần trên VPS** (bấm Yes khi Windows hỏi quyền admin). File này cài một tác vụ vào Task Scheduler (Trình lập lịch tác vụ), chạy bằng tài khoản SYSTEM. Mỗi khi Remote Desktop bị ngắt, tác vụ đợi 2 giây rồi chuyển phiên của bạn về màn hình console bằng `tscon`. Từ đó cứ bấm X bình thường: game bị khóa khoảng 2–3 giây, tool tạm dừng rồi câu tiếp. Muốn gỡ thì chạy `cai_giu_game.bat go`.

Cách khác, không cần cài gì: muốn thoát thì chạy **`ngat_rdp.bat`** thay cho bấm X. (nằm cạnh file exe). File này tự xin quyền admin, rồi chuyển phiên đang dùng về màn hình console của VPS bằng `tscon`. Remote Desktop tự ngắt nhưng Windows không khóa phiên, game vẫn được vẽ và vẫn nhận phím. Lần sau kết nối RDP lại như bình thường.

- Chuyển về console xong, màn hình VPS thường chỉ còn 1024×768. Game co nhỏ lại, tool nhận sai rồi tự tắt (gặp thật 06/12). Vì vậy lúc bạn đang trong Remote Desktop, tool ghi lại cỡ màn hình. Tắt Remote Desktop xong, tool đặt màn hình VPS về đúng cỡ đó (chỉ đổi tạm), rồi đợi 5 giây cho game vẽ lại mới câu tiếp. Không đặt 1920×1080: VPS không có card đồ họa, ở cỡ đó chỉ còn 1–2 khung/giây, tool giật trễ. Ở cỡ 1280×720 lúc dùng Remote Desktop thì câu tốt. Muốn ép một cỡ khác thì sửa `do_phan_giai_console` thành `[rộng, cao]`. Muốn tắt hẳn việc đổi màn hình thì sửa `tu_tang_do_phan_giai` thành `false`.
- Nếu chưa cài `cai_giu_game.bat` mà lỡ bấm X, chỉ cần kết nối lại. Tool chờ game hiện hình rồi tự câu tiếp, không cần bấm Bật lại. Nếu bảng báo "Đang tắt" thì bấm Bật.

## Khi chạy với game thật lần đầu

Tool mới chỉ được thử trên trang giả lập (`test/gia_lap.html`). Trang này dùng đúng hình, màu và bố cục khung câu của game, còn luật cá cắn / dây căng là tự đặt. Lần đầu vào game thật:

1. Chạy **chế độ chẩn đoán**. Tool chỉ nhìn và ghi log, không bấm phím nào:
   ```powershell
   python autocauca.py --chan-doan
   ```
   Nhấn F8, rồi tự câu một con bằng tay. Xem log có ghi "khung kéo: căng …, chữ …" lúc kéo, và "điểm vàng nút giật" tăng vọt lúc cá cắn hay không.
2. Lúc khung kéo đang hiện, nhấn **F9** để chụp ảnh vào thư mục `anh_chan_doan/`. Gửi ảnh đó (và `autocauca.log`) để chỉnh tool nếu cần.
3. Ổn rồi thì chạy bình thường và thử vài con.

## Sửa `config.json`

| Mục | Ý nghĩa |
|---|---|
| `cua_so_game` | Chữ có trong tiêu đề cửa sổ game. |
| `chuong_trinh_game` | Chỉ gửi phím vào cửa sổ của các chương trình này. |
| `dung_phim_ad` | Mặc định `false` (từ v1.14): lúc kéo chỉ dùng R, không bấm A/D, vì A/D cũng là phím đi bộ, minigame tắt lúc đang giữ thì nhân vật lệch khỏi chỗ câu. Bật `true` nếu thấy cá lao hay làm đứt dây. |
| `dao_huong_ad` | Đổi thành `true` nếu thấy tool giữ A/D ngược (cá lao mà dây vẫn căng nhanh). |
| `nguong_ca_can` | Số điểm vàng chói tăng thêm bao nhiêu thì coi là cá cắn. Giật nhầm khi cá chưa cắn thì tăng lên; không giật thì giảm xuống. Xem log "Cá cắn (vàng …, nền …)". |
| `phan_ung_ms` | Chờ bao lâu (ngẫu nhiên trong khoảng) sau khi thấy cá cắn rồi mới giật. Game cho khoảng 1,3 giây. |
| `nha_khi_cang`, `nha_khi_cang_dau` | Lực căng (0–1) bắt đầu nhả R với cá thường: sau cú vùng đầu / trước cú vùng đầu. |
| `nha_khi_cang_ca_manh`, `nha_khi_cang_dau_ca_manh` | Như trên, cho cá viền vàng/cam. |
| `vien_ca_manh` | Viền cá có B−R dưới số này thì coi là cá mạnh. Cá viền xanh đo được 51–78, cá viền vàng khoảng 24. |
| `nha_khi_sap_vung` | `true`: thấy "Cá sắp vùng…" thì nhả R sớm (khi thanh đã vàng / đỏ). |
| `nghi_giua_lan_giay` | Nghỉ bao lâu giữa hai lần thả câu. |
| `cho_ca_toi_da_giay` | Chờ quá lâu không có cá cắn thì thu cần, thả lại. |
| `dung_sau_phut` | Tự tắt sau bấy nhiêu phút (`0` = không tự tắt). |
| `vung_nut_giat`, `vung_khung_keo` | Vùng tìm nút giật và khung kéo, theo tỉ lệ cửa sổ `[trái, trên, phải, dưới]`. |
| `tu_thay_moi` | `true`: hết mồi thì tự mở túi dùng hộp mồi. `false`: hết mồi thì tự tắt. |
| `kiem_tra_khung_cho` | `true`: dựa vào khung "Đang chờ cá" để biết đã thả được câu chưa (để nhận ra hết mồi), và để thả lại ngay khi cá bỏ đi. |
| `phim_tui`, `chu_tim_moi` | Phím mở túi (`B`) và chữ gõ vào ô tìm (`giun`). |
| `lech_nut_dung_toi_da` | Ảnh nút Dùng khác hình mẫu tối đa bao nhiêu thì vẫn coi là nút Dùng. Thử thật: đúng nút thì độ lệch 0–5, không có nút thì từ 40 trở lên. |

## Thử lại trên trang giả lập

```powershell
Start-Process msedge "--app=file:///D:/IT/co-tien-lo-autocauca/test/gia_lap.html"
```

```powershell
python autocauca.py --config test\config_gia_lap.json --bat --chay-giay 120
```

Kết quả hiện trên tiêu đề cửa sổ giả lập (`ca=… dut=… tre=…`). Lần thử ngày 06/12/2026: 4/4 con câu được, không đứt dây, không giật trễ.

Phân tích một ảnh F9 đã chụp (không cần mở game):

```powershell
python autocauca.py --phan-tich anh_chan_doan\ten_anh.png
```

## Chưa làm

- Khung kéo kiểu cũ "giữ kim trong vùng sáng". Lịch sử cập nhật cho thấy game đã bỏ kiểu này. Gặp thì tool ghi "Giật xong không thấy khung kéo" và thả câu lại.
- Thiên Trì Điếu Hội (ao câu chung, Cá Vương) chưa thử.
- Bản `.exe`: cần cài numpy vào `.venv` để PyInstaller đóng gói.
- Hình mẫu nút Dùng (`mau/nut_dung.png`) được chụp ở cửa sổ 1920×1020, zoom trình duyệt 100%. Đổi cỡ cửa sổ hay zoom thì có thể phải chụp lại mẫu: mở túi, chọn Hộp mồi giun, nhấn F9, rồi cắt lấy nút Dùng.
