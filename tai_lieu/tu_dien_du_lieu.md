# Từ điển dữ liệu

Phạm vi: dữ liệu **sau khi nạp, chưa làm sạch**, của 3 nguồn trong `data/raw/` và `data/external/`

**Nguồn đối chiếu:**
* **(1)** Notebook `notebooks/1.0-khao-sat-ban-dau.ipynb`
* **(2)** Kết quả chạy `nap_du_lieu` (`src/gia_nha/nap.py`)
* **(3)** Thẻ dữ liệu của bộ `tinixai/vietnam-real-estates` trên Hugging Face
* **(4)** Trang PX-Web của Cục Thống kê, bảng V14.36
* **(5)** Gói `vietnamadminunits` và Nghị quyết 202/2025/QH15

## 1. Tin rao bất động sản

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

## 2. Thu nhập bình quân một lao động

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

## 3. Bảng tra tỉnh cũ - tỉnh mới

* Tệp: `data/external/converter_2025.json`, khoá `DICT_PROVINCE`.
* Sau khi làm phẳng (lớp `NguonBangTra` trong `src/gia_nha/nap.py`) còn **2 cột**.
* Nguồn: gói `vietnamadminunits` (MIT), đối chiếu Nghị quyết 202/2025/QH15.
* Mỗi dòng là một tỉnh cũ.

| Cột | Kiểu | Đơn vị | Miền giá trị **(1)** | Ý nghĩa | Ghi chú |
|---|---|---|---|---|---|
| `khoa_tinh_cu` | `str` | - | 63 tỉnh cũ | Khoá tỉnh cũ - trước 01/7/2025 **(5)** | - Viết không dấu, liền nhau, không có tiền tố "tinh"/"thanhpho", vd "haugiang" **(2)**<br>- Tệp gốc có tiền tố, vd "tinhhaugiang" **(1)** |
| `khoa_tinh_moi` | `str` | - | 34 tỉnh mới | Khoá tỉnh mới - sau 01/7/2025 **(5)** | - Cùng cách viết với `khoa_tinh_cu` **(2)**<br>- Một tỉnh mới gồm 1 đến 3 tỉnh cũ **(1)** |