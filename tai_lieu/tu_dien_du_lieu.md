# Từ điển dữ liệu

File gồm hai phần:
- **Phần A** mô tả dữ liệu **sau khi nạp, chưa làm sạch** (`data/raw`, `data/interim`), giữ tên cột gốc.
- **Phần B** mô tả dữ liệu **sau khi làm sạch** (`data/processed`), là đầu vào của notebook phân tích. Bảng đối chiếu tên cột gốc và tên mới ở mục B.7.

## Phần A - Dữ liệu sau khi nạp

Phạm vi: dữ liệu **sau khi nạp, chưa làm sạch**, của 3 nguồn trong `data/raw/` và `data/external/`

**Nguồn đối chiếu:**
* **(1)** Notebook `notebooks/1.0-khao-sat-ban-dau.ipynb`
* **(2)** Kết quả chạy `nap_du_lieu` (`src/gia_nha/nap.py`)
* **(3)** Thẻ dữ liệu của bộ `tinixai/vietnam-real-estates` trên Hugging Face
* **(4)** Trang PX-Web của Cục Thống kê, bảng V14.36
* **(5)** Gói `vietnamadminunits` và Nghị quyết 202/2025/QH15

### A.1. Tin rao bất động sản

* Tệp: `data/raw/tin_rao/shard_*.parquet` (10 phần cùng lược đồ) - **19 cột**.
* Nguồn: TinixAI, bộ dữ liệu `tinixai/vietnam-real-estates` trên Hugging Face.
* Thẻ dữ liệu: trang mô tả bộ dữ liệu do tác giả viết (tab "Dataset card", mục "Data Schema"),
  https://huggingface.co/datasets/tinixai/vietnam-real-estates
* Mỗi dòng là một tin rao bán/cho thuê.

| Cột | Kiểu | Đơn vị | Miền giá trị **(1)** | Ý nghĩa | Ghi chú |
|---|---|---|---|---|---|
| `name` | `str` | - | - | Tiêu đề tin rao do người đăng tự gõ | - Văn bản tự do<br>- Thẻ dữ liệu ghi "phone numbers redacted" (đã xoá số điện thoại) **(3)**, kiểm tra lại |
| `description` | `str` | - | - | Mô tả chi tiết tin rao | - Văn bản tự do<br>- Thẻ dữ liệu ghi "phone numbers redacted" (đã xoá số điện thoại) **(3)**, kiểm tra lại |
| `property_type_name` | `str` | - | 5 giá trị: Nhà, Đất, Căn hộ chung cư, Biệt thự/Nhà liền kề, Shophouse | Loại bất động sản | |
| `province_name` | `str` | - | 63 tỉnh, thành cũ | Tỉnh, thành nơi rao (theo 63 tỉnh cũ) | - TP.HCM ghi "Hồ Chí Minh" (không có "TP.") **(1)** |
| `district_name` | `str` | - | 626 giá trị khác nhau | Quận, huyện | |
| `ward_name` | `str` | - | 4.416 giá trị khác nhau | Phường, xã | |
| `street_name` | `str` | - | 10.200 giá trị khác nhau | Tên đường | |
| `project_name` | `str` | - | 5.092 giá trị khác nhau | Tên dự án, khu đô thị | |
| `price` | `str` (chứa số) | VND **(3)** | 0 - 26.597.191.000.000.000 | Giá rao bán/cho thuê | - Lưu dạng chuỗi dù là số **(2)**<br>- Thẻ dữ liệu ghi `float64` và ghi giá không công bố là `null` **(3)**, nhưng có tin ghi "0" **(1)**<br>- Tới 12/2025 giá thiếu để trống, từ 01/2026 chuyển sang ghi "0" **(1)** |
| `area` | `float64` | m² **(3)** | 1 - 82.000.000 | Diện tích | |
| `floor_count` | `float64` | tầng | 1 - 255 | Số tầng | |
| `frontage_width` | `float64` | m **(3)** | 0,38 - 9.080.000 | Chiều rộng mặt tiền | |
| `house_depth` | `float64` | m **(3)** | 1 - 15.380 | Chiều sâu nhà, đất | |
| `road_width` | `float64` | m **(3)** | 0,5 - 103.000 | Độ rộng đường trước nhà | |
| `bedroom_count` | `float64` | phòng | 1 - 200 | Số phòng ngủ | |
| `bathroom_count` | `float64` | phòng | 1 - 255 | Số phòng tắm, vệ sinh | |
| `house_direction` | `str` | - | 31 giá trị khác nhau | Hướng nhà | - Cùng một hướng có nhiều cách ghi ("Đông Nam" và "Đông - Nam") **(1)**<br>- Có giá trị ghép nhiều hướng ("Đông, Nam") **(1)** |
| `balcony_direction` | `str` | - | 16 giá trị khác nhau | Hướng ban công | |
| `published_at` | `str` (ngày giờ ISO 8601 **(3)**) | ngày giờ | 01/06/2025 - 30/03/2026 | Thời điểm đăng tin | - Lưu dạng chuỗi **(2)**, vd "2025-06-01T05:12:56.941000"<br>- Có giá trị không có phần lẻ giây **(1)**<br>- Ép sang ngày giờ không lỗi ô nào **(1)** |

### A.2. Thu nhập bình quân một lao động

* Tệp: `data/raw/thu_nhap.json` (JSON-stat xuất từ PX-Web, bảng V14.36).
* Sau khi làm phẳng (lớp `NguonJsonStat` trong `src/gia_nha/nap.py`) còn **4 cột**.
* Nguồn: Cục Thống kê.
* Mỗi dòng là một địa danh trong một năm.

| Cột | Kiểu | Đơn vị | Miền giá trị **(1)** | Ý nghĩa | Ghi chú |
|---|---|---|---|---|---|
| `ten_tinh` | `str` | - | 70 địa danh | Địa danh | - Gồm tỉnh, thành (63 tỉnh cũ) và 7 dòng tổng hợp (CẢ NƯỚC và 6 vùng kinh tế) **(1)**<br>- TP.HCM ghi "TP. Hồ Chí Minh" **(1)** |
| `nam` | `int64` | năm | 2018 - 2025 | Năm của số liệu | - Tệp gốc ghi năm 2025 là "Sơ bộ 2025" **(1)** |
| `la_so_bo` | `bool` | - | True (năm 2025)<br>False (năm còn lại) **(2)** | Số liệu của năm là số sơ bộ hay không | |
| `thu_nhap_nghin_dong` | `float64` | nghìn đồng/tháng **(4)** | 2.059,77 - 12.133,15 | Thu nhập bình quân một lao động đang làm việc | |

### A.3. Bảng tra tỉnh cũ - tỉnh mới

* Tệp: `data/external/converter_2025.json`, khoá `DICT_PROVINCE`.
* Sau khi làm phẳng (lớp `NguonBangTra` trong `src/gia_nha/nap.py`) còn **2 cột**.
* Nguồn: gói `vietnamadminunits` (MIT). Nhóm đã kiểm cấu trúc ở notebook 1.1: 63 tỉnh cũ, mỗi tỉnh thuộc đúng một trong 34 tỉnh mới.
* Mỗi dòng là một tỉnh cũ.

| Cột | Kiểu | Đơn vị | Miền giá trị **(1)** | Ý nghĩa | Ghi chú |
|---|---|---|---|---|---|
| `khoa_tinh_cu` | `str` | - | 63 tỉnh cũ | Khoá tỉnh cũ - trước 01/7/2025 **(5)** | - Viết không dấu, liền nhau, không có tiền tố "tinh"/"thanhpho", vd "haugiang" **(2)**<br>- Tệp gốc có tiền tố, vd "tinhhaugiang" **(1)** |
| `khoa_tinh_moi` | `str` | - | 34 tỉnh mới | Khoá tỉnh mới - sau 01/7/2025 **(5)** | - Cùng cách viết với `khoa_tinh_cu` **(2)**<br>- Một tỉnh mới gồm 1 đến 3 tỉnh cũ **(1)** |

## Phần B - Dữ liệu sau khi làm sạch

Tài liệu này mô tả ba bảng đã làm sạch trong `data/processed/`, là dữ liệu đầu vào của khâu phân tích và vẽ biểu đồ.
Cả ba bảng được sinh ra bằng lệnh `python chay.py --giai-doan lam-sach` (hoặc `--giai-doan tat-ca`), không sửa tay.

| Tệp | Số dòng | Số cột | Một dòng là |
|---|---|---|---|
| `tin_rao_sach.parquet` | 1.989.612 | 23 | một tin rao bán nhà ở (đã bỏ các lần đăng lại), đã gắn tỉnh mới và thu nhập của tỉnh |
| `thu_nhap_sach.parquet` | 504 | 5 | thu nhập của một tỉnh (cũ) trong một năm, 63 tỉnh × 8 năm |
| `bang_tra_sach.parquet` | 63 | 3 | một tỉnh cũ và tỉnh mới mà nó thuộc về sau sáp nhập 2025 |

Nguồn (chi tiết tải và giấy phép ở `data/raw/CACH_LAY_DU_LIEU.md`):

- Tin rao: bộ `tinixai/vietnam-real-estates` trên Hugging Face, giấy phép CC BY-NC 4.0.
- Thu nhập: Cục Thống kê, bảng V14.36 "Thu nhập bình quân một lao động đang làm việc phân theo địa phương".
- Bảng tra tỉnh: tệp `converter_2025.json` của gói `vietnamadminunits` (giấy phép MIT). Nhóm kiểm cấu trúc ở notebook 1.1: 63 tỉnh cũ, mỗi tỉnh thuộc đúng một trong 34 tỉnh mới.

Số liệu "miền giá trị" và "thiếu" dưới đây đo trực tiếp trên các bảng trong `data/processed/` của lần chạy hiện tại.
Trung vị viết tắt là TV.

### B.1. `tin_rao_sach.parquet`

#### Cột lấy từ dữ liệu thô

| Cột | Kiểu | Đơn vị | Ý nghĩa | Miền giá trị | Thiếu |
|---|---|---|---|---|---|
| `loai_nha` | chuỗi | | Loại bất động sản | 3 giá trị: Nhà (1.195.511 tin), Căn hộ chung cư (589.650), Biệt thự/Nhà liền kề (204.451) | 0% |
| `tinh_cu` | chuỗi | | Khóa tỉnh theo địa giới **trước** sáp nhập 2025: viết thường, không dấu, bỏ tiền tố "thành phố", "tỉnh", "tp" | 63 khóa, ví dụ `hanoi`, `hochiminh`, `vinhlong` | 0% |
| `quan_huyen` | chuỗi | | Quận, huyện như người đăng ghi | 540 giá trị; khoảng 14% là số, ví dụ "8" là Quận 8 | 3,21% |
| `phuong_xa` | chuỗi | | Phường, xã như người đăng ghi | 2.431 giá trị; có giá trị dạng số, ví dụ "5" là Phường 5 | 15,63% |
| `duong` | chuỗi | | Tên đường | 7.535 giá trị | 35,08% |
| `du_an` | chuỗi | | Tên dự án (chung cư, khu đô thị) | 4.399 giá trị | 65,32% |
| `gia` | số thực | đồng | Giá rao bán | 320 triệu - 530 tỷ; TV 8 tỷ | 0% |
| `dien_tich` | số thực | m² | Diện tích | 10 - 3.300; TV 70 | 0% |
| `so_tang` | số nguyên | tầng | Số tầng | 1 - 45; TV 4 | 71,51% |
| `mat_tien` | số thực | m | Chiều rộng mặt tiền | 1 - 146; TV 5 | 56,50% |
| `chieu_sau` | số thực | m | Chiều sâu lô đất | 1 - 1.125; TV 15 | 98,72% |
| `duong_vao` | số thực | m | Độ rộng đường vào | 0,5 - 120; TV 6 | 85,17% |
| `so_phong_ngu` | số nguyên | phòng | Số phòng ngủ | 1 - 41; TV 3 | 28,36% |
| `so_phong_tam` | số nguyên | phòng | Số phòng tắm | 1 - 39; TV 2 | 32,90% |
| `huong_nha` | chuỗi | | Hướng nhà | 8 hướng: Bắc, Nam, Đông, Tây, Đông Bắc, Đông Nam, Tây Bắc, Tây Nam; vài tin ghi nhiều hướng, nối bằng ", " | 70,94% |
| `huong_ban_cong` | chuỗi | | Hướng ban công | Như `huong_nha` | 78,52% |
| `ngay_dang` | ngày giờ (UTC) | | Thời điểm đăng tin lần đầu (tin đăng lại giữ lần sớm nhất) | 01/06/2025 - 30/03/2026 | 0% |

#### Cột do chương trình tạo

| Cột | Kiểu | Đơn vị | Cách tạo | Miền giá trị | Thiếu |
|---|---|---|---|---|---|
| `ma_tin` | số nguyên | | Mã duy nhất của mỗi tin, đánh số theo ngày đăng. Chỉ có nghĩa trong một lần chạy; không dùng để nối giữa hai lần chạy | 0 - 1.989.611 | 0% |
| `ma_can` | số nguyên | | Mã căn **ước lượng**: gom các tin cùng `cot_trung` trừ `gia` và nối được với nhau qua cùng mô tả hoặc cùng tiêu đề (kể cả qua tin trung gian), nên một căn rao ở nhiều mức giá có nhiều `ma_tin` chung một `ma_can`. Một căn vẫn có thể có nhiều mã (nhiều người rao, sửa cả tiêu đề lẫn mô tả, gõ lệch diện tích) | 1.963.829 mã; 23.731 mã có hơn 1 tin | 0% |
| `so_lan_dang` | số nguyên | lần | Số lần tin được đăng (tính cả các lần đăng lại đã bỏ) | 1 - 121; 82% số tin là 1 | 0% |
| `tinh_moi` | chuỗi | | Tên tỉnh **sau** sáp nhập 2025, tra từ `tinh_cu` qua bảng tra | 34 tỉnh, ví dụ "Hà Nội", "Hồ Chí Minh" | 0% |
| `thu_nhap_2025_nghin_dong_thang` | số thực | nghìn đồng/tháng | Thu nhập bình quân một lao động năm 2025 (số sơ bộ) của tỉnh cũ, tra từ `tinh_cu` | 3.145 - 12.133; 63 giá trị | 0% |
| `don_gia` | số thực | triệu đồng/m² | `gia / dien_tich / 1.000.000` | 0,21 - 14.655; TV 116,9; 98% số tin trong khoảng 17 - 654 | 0% |

Năm thu nhập trong tên cột lấy theo khóa `nam_thu_nhap` của `cau_hinh.yaml`.

### B.2. `thu_nhap_sach.parquet`

| Cột | Kiểu | Đơn vị | Ý nghĩa | Miền giá trị | Thiếu |
|---|---|---|---|---|---|
| `ten_tinh` | chuỗi | | Tên tỉnh như Cục Thống kê ghi, theo địa giới cũ | 63 tỉnh | 0% |
| `nam` | số nguyên | năm | Năm số liệu | 2018 - 2025 | 0% |
| `la_so_bo` | logic | | `True` nếu là số liệu sơ bộ | `True` ở cả 63 dòng năm 2025, `False` ở các năm khác | 0% |
| `thu_nhap_nghin_dong` | số thực | nghìn đồng/tháng | Thu nhập bình quân một lao động đang làm việc | 2.060 - 12.133 | 0% |
| `tinh_cu` | chuỗi | | Khóa tỉnh cũ tạo từ `ten_tinh`, cùng cách tạo với `tinh_cu` của tin rao | 63 khóa | 0% |

Bảng gốc có thêm 56 dòng tổng hợp (cả nước và 6 vùng × 8 năm), đã bỏ khi làm sạch.

### B.3. `bang_tra_sach.parquet`

| Cột | Kiểu | Ý nghĩa | Miền giá trị | Thiếu |
|---|---|---|---|---|
| `khoa_tinh_cu` | chuỗi | Khóa tỉnh cũ, cùng cách tạo với `tinh_cu` | 63 khóa, mỗi khóa một dòng | 0% |
| `khoa_tinh_moi` | chuỗi | Khóa tỉnh mới | 34 khóa | 0% |
| `tinh_moi` | chuỗi | Tên hiển thị của tỉnh mới, lấy theo cách viết tên tỉnh trong tin rao thô | 34 tên | 0% |

### B.4. Cách ghép ba bảng

Khóa ghép là khóa tỉnh cũ, viết thường không dấu. Hai nguồn viết tên tỉnh khác nhau (có hoặc không có "Thành phố", "Tỉnh"),
nên cả ba bảng đều tạo khóa bằng cùng một hàm (`ChuanHoaDiaDanh.khoa` trong `src/gia_nha/lam_sach.py`) rồi mới ghép.

| Ghép | Cột ở tin rao | Cột ở bảng kia | Cột thêm vào tin rao |
|---|---|---|---|
| Tin rao với thu nhập, chỉ năm `nam_thu_nhap` | `tinh_cu` | `tinh_cu` | `thu_nhap_2025_nghin_dong_thang` |
| Tin rao với bảng tra | `tinh_cu` | `khoa_tinh_cu` | `tinh_moi` |

- Ghép bằng tra khóa (mỗi khóa chỉ có một dòng ở bảng kia), nên số tin không bị nhân lên.
- `ten_tinh` không dùng để ghép, chỉ dùng để tạo khóa `tinh_cu`.
- `tinh_cu` và `khoa_tinh_cu` là cùng một loại khóa, chỉ khác tên cột.
- Tin không ghép được bị bỏ; ngưỡng cho phép là `ti_le_khong_khop_toi_da` trong `cau_hinh.yaml`. Lần chạy hiện tại ghép được 100% số tin.

### B.5. Quy tắc làm sạch ảnh hưởng tới miền giá trị

Giá trị các ngưỡng nằm trong `cau_hinh.yaml`, tài liệu này không chép lại để tránh lệch khi ngưỡng thay đổi.

- Chỉ giữ ba loại nhà ở (`loai_nha_o`). Tin Đất và Shophouse đã bị bỏ.
- Bỏ tin thiếu một trong các cột `cot_bat_buoc`: `gia`, `dien_tich`, `tinh_cu`, `ngay_dang`, `loai_nha`. Vì vậy năm cột này không còn giá trị thiếu.
- Giá ghi `0` được coi là thiếu (`gia_tri_thieu_gia`).
- Bỏ tin có giá hoặc diện tích nằm ngoài ngưỡng của loại nhà (`gia_toi_thieu`, `gia_toi_da`, `dien_tich_toi_thieu`, `dien_tich_toi_da`).
- Bỏ tin trùng hoàn toàn và tin đăng lại: cùng các cột `cot_trung` và cùng mô tả hoặc cùng tiêu đề (bỏ theo mô tả trước, rồi theo tiêu đề); giữ tin đăng sớm nhất, số lần đăng ghi ở `so_lan_dang`.
- Số tầng, số phòng, mặt tiền, đường vào vượt mốc `thuoc_tinh_toi_da` của loại nhà bị đổi thành thiếu; tin vẫn được giữ.
- Chuẩn hóa cách viết hướng ("Đông - Nam" thành "Đông Nam") và tên tỉnh (thành khóa `tinh_cu`).
- Chuỗi rỗng hoặc chỉ có khoảng trắng ở `duong`, `du_an` được coi là thiếu.

### B.6. Lưu ý khi dùng

- Hiển thị tên tỉnh: dùng `tinh_moi` (tên có dấu, địa giới mới). `tinh_cu` là khóa kỹ thuật không dấu.
- `quan_huyen` và `phuong_xa` giữ nguyên cách người đăng ghi, chưa chuẩn hóa; tên dạng số ("8", "12") cần đọc kèm tỉnh.
- `chieu_sau` thiếu gần hết (98,72%) và chưa có mốc chặn, giá trị lớn nhất 1.125 m là bất thường; không nên dùng cho phân tích.
- Căn hộ chung cư chỉ có mốc cho số phòng ngủ và phòng tắm, nên `so_tang` (đến 45), `mat_tien` (đến 146 m) và `chieu_sau` của căn hộ chưa được chặn.
- `don_gia` có đuôi rất thấp và rất cao (0,21 và 14.655 triệu/m²); khi so sánh nhóm nên dùng trung vị thay vì trung bình.
- `ngay_dang` lưu ở múi giờ UTC; đổi sang giờ Việt Nam (UTC+7) trước khi tách ngày hoặc giờ.
- Thu nhập năm 2025 là số sơ bộ và theo địa giới tỉnh cũ: các tỉnh cũ gộp vào cùng một tỉnh mới vẫn giữ thu nhập riêng.
- Các cột số nguyên (`so_tang`, `so_phong_ngu`, `so_phong_tam`) dùng kiểu `Int64` của pandas để chứa được giá trị thiếu.

### B.7. Đối chiếu với tên cột trong dữ liệu thô

Dữ liệu thô và `data/interim/tin_rao.parquet` giữ tên gốc tiếng Anh. Bước đầu tiên của `lam_sach` đổi tên theo khóa
`doi_ten_cot` trong `cau_hinh.yaml`.

| Tên gốc | Tên sau làm sạch |
|---|---|
| `property_type_name` | `loai_nha` |
| `province_name` | `tinh_cu` |
| `district_name` | `quan_huyen` |
| `ward_name` | `phuong_xa` |
| `street_name` | `duong` |
| `project_name` | `du_an` |
| `price` | `gia` |
| `area` | `dien_tich` |
| `floor_count` | `so_tang` |
| `frontage_width` | `mat_tien` |
| `house_depth` | `chieu_sau` |
| `road_width` | `duong_vao` |
| `bedroom_count` | `so_phong_ngu` |
| `bathroom_count` | `so_phong_tam` |
| `house_direction` | `huong_nha` |
| `balcony_direction` | `huong_ban_cong` |
| `published_at` | `ngay_dang` |
| `name` | `tieu_de`, dùng để nhận ra tin đăng lại rồi bị bỏ ở bước cuối |
| `description` | `mo_ta`, đổi thành mã để nhận ra tin đăng lại rồi bị bỏ ở bước cuối |
