# Phân tích giá nhà ở và khả năng mua nhà của người lao động tại Việt Nam sau sáp nhập tỉnh, thành


## Câu hỏi phân tích

Sau sáp nhập còn 34 tỉnh, thành, giá rao bán nhà ở trung vị chênh nhau bao nhiêu lần giữa tỉnh cao nhất và thấp nhất, một lao động ở mỗi tỉnh cần bao nhiêu năm thu nhập để mua một căn nhà ở mức giá trung vị, và những yếu tố nào giải thích mức chênh lệch đó?

- **Ý 1:** giá chênh bao nhiêu lần.
- **Ý 2:** căn nhà giá trung vị đắt bằng bao nhiêu năm thu nhập.
- **Ý 3:** vì sao các tỉnh chênh nhau (cơ cấu tin rao, thu nhập, vị trí).

34 tỉnh mới là đối tượng chính. 63 tỉnh cũ dùng để đối chiếu: cùng một dữ liệu nhưng tính theo hai cách chia tỉnh. Phép so sánh này không phải so hai giai đoạn trước và sau sáp nhập.

Nhà ở gồm ba loại: Nhà, Căn hộ chung cư, Biệt thự/Nhà liền kề.


## Nguồn dữ liệu

| Nguồn | Tệp | Nội dung | Giấy phép |
|---|---|---|---|
| TinixAI, `tinixai/vietnam-real-estates` (Hugging Face) | `data/raw/tin_rao/shard_*.parquet` | 3,500,744 tin rao bất động sản, 19 cột, đăng từ 6/2025 đến 3/2026 | CC BY-NC 4.0 |
| Cục Thống kê, bảng V14.36 | `data/raw/thu_nhap.json` | Thu nhập bình quân một lao động theo 63 tỉnh, 2018-2025 (2025 là số sơ bộ) | Công khai, ghi nguồn |
| Gói `vietnamadminunits` (theo Nghị quyết 202/2025/QH15) | `data/external/converter_2025.json` | Bảng tra 63 tỉnh cũ sang 34 tỉnh mới | MIT |

Nơi tải, phiên bản và mã SHA-256 ghi ở `data/raw/CACH_LAY_DU_LIEU.md`. Ý nghĩa từng cột ghi ở `tai_lieu/tu_dien_du_lieu.md`.

Cột `description` (mô tả tin rao) trong dữ liệu thô có chứa số điện thoại và địa chỉ email. Nhóm đã nhận ra và đã xử lý: dữ liệu sạch và các kết quả không chứa thông tin này.


## Cách chạy

**1. Tải kho mã và tạo môi trường ảo**

Nếu chưa có kho trên máy, tải về rồi vào thư mục kho:
```bash
git clone https://github.com/dieule-0810/nhom02-gia-nha.git
cd nhom02-gia-nha
```

Tại thư mục gốc của kho, chọn một khối phù hợp với máy, sao chép rồi dán vào terminal:

### Windows - PowerShell

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned -Force
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Windows - Command Prompt (cmd)

```bat
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**2. Lấy dữ liệu thô**

Tải dữ liệu thô từ [Google Drive của nhóm](https://drive.google.com/drive/folders/16-W9NsFp2pMplfeROVMK2sbFUrMe6Zkn?hl=vi), hoặc làm theo `data/raw/CACH_LAY_DU_LIEU.md` để tải từ nguồn gốc: tải 10 tệp Parquet tin rao vào `data/raw/tin_rao/`, `thu_nhap.json` vào `data/raw/`, `converter_2025.json` vào `data/external/`, rồi kiểm mã SHA-256.

**3. Chạy toàn bộ quy trình**

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Lệnh này chạy bốn giai đoạn `nap`, `lam-sach`, `phan-tich`, `bieu-do`; thời gian chạy ghi ở mục Môi trường. Muốn chạy riêng một giai đoạn thì thay `tat-ca` bằng tên giai đoạn. Kết quả nằm trong `ket_qua/`:
- `bang/`: 15 bảng CSV, `b01`-`b08` (giá trung vị, số năm thu nhập, đối chiếu 63 và 34 tỉnh, diễn biến theo tháng) và `b09`-`b15` (căn nhà chuẩn);
- `hinh/`: 9 hình PNG `h01`-`h09`;
- `tom_tat.json`: các con số chính;
- `nhat_ky.log`: nhật ký chạy.

`h01`-`h07` trả lời câu hỏi phân tích; `h08` (chênh lệch giữa các quận trong một tỉnh) và `h09` (giá/$\mathrm{m}^2$ theo tháng) là hai kết quả bổ sung. Các hình khác nằm trong notebook.

**4. Chạy kiểm thử**

```bash
pytest -q
```

Kiểm thử chỉ dùng dữ liệu mẫu trong `tests/du_lieu_mau/`, không cần `data/` và không cần mạng.

**5. Chạy notebook**

Mở notebook trong VS Code, chọn kernel `.venv`, bấm Restart rồi Run All:
- `notebooks/1.0-khao-sat-ban-dau.ipynb`: khảo sát dữ liệu thô.
- `notebooks/1.1-khao-sat-truoc-lam-sach.ipynb`: chốt các quyết định làm sạch.
- `notebooks/1.2-khao-sat-sau-lam-sach.ipynb`: khảo sát dữ liệu sau làm sạch. Cần chạy bước 3 trước để có `data/processed/`.
- `notebooks/2.0-phan-tich-gia-nha.ipynb`: phân tích bằng giá trung vị thô. Cần chạy bước 3 trước để có `data/processed/`.
- `notebooks/2.1-can-nha-chuan-va-so-nam-thu-nhap.ipynb`: phân tích bằng căn nhà chuẩn. Cũng cần `data/processed/`.


## Cấu trúc thư mục

```
nhom02-gia-nha/
|-- README.md                                    # mô tả dự án (tệp này)
|-- PHAN_CONG.md                                 # bảng phân công thành viên
|-- requirements.txt                             # thư viện và phiên bản đã ghim
|-- cau_hinh.yaml                                # tệp cấu hình: mọi đường dẫn, ngưỡng, danh sách cột, seed
|-- chay.py                                      # điểm vào duy nhất: python chay.py --giai-doan ...
|-- .gitignore                                   # loại data/, .venv/, __pycache__/, ket_qua/ khỏi Git
|-- data/
|   |-- raw/                                     # dữ liệu gốc, không sửa
|   |   |-- CACH_LAY_DU_LIEU.md                  # hướng dẫn lấy dữ liệu: nơi tải, kích thước, SHA-256
|   |   |-- tin_rao/shard_*.parquet              # tin rao bất động sản (10 tệp)
|   |   `-- thu_nhap.json                        # thu nhập bình quân một lao động theo tỉnh
|   |-- external/
|   |   `-- converter_2025.json                  # bảng tra tỉnh cũ -> tỉnh mới
|   |-- interim/                                 # bảng sau khi nạp (giai đoạn nap)
|   |   `-- tin_rao.parquet, thu_nhap.parquet, bang_tra.parquet
|   `-- processed/                               # bảng đã làm sạch và ghép (giai đoạn lam-sach)
|       `-- tin_rao_sach.parquet, thu_nhap_sach.parquet, bang_tra_sach.parquet
|-- src/gia_nha/
|   |-- __init__.py                              # xuất sáu hàm công khai
|   |-- cau_hinh.py                              # đọc và kiểm tra cau_hinh.yaml
|   |-- lop_co_so.py                             # lớp trừu tượng và các lớp ngoại lệ
|   |-- nap.py                                   # đọc ba nguồn dữ liệu
|   |-- lam_sach.py                              # làm sạch tin rao, ghép thu nhập và tỉnh mới
|   |-- phan_tich.py                             # giá, số năm thu nhập, căn nhà chuẩn, giải thích chênh lệch, theo tháng
|   `-- bieu_do.py                               # vẽ hình
|-- notebooks/
|   |-- 1.0-khao-sat-ban-dau.ipynb               # khảo sát dữ liệu thô
|   |-- 1.1-khao-sat-truoc-lam-sach.ipynb        # khảo sát trước làm sạch, chốt các quyết định làm sạch
|   |-- 1.2-khao-sat-sau-lam-sach.ipynb          # khảo sát sau làm sạch
|   |-- 2.0-phan-tich-gia-nha.ipynb              # phân tích bằng giá trung vị thô
|   `-- 2.1-can-nha-chuan-va-so-nam-thu-nhap.ipynb  # phân tích bằng căn nhà chuẩn
|-- tests/
|   |-- conftest.py                              # cấu hình chung cho pytest, đưa src/ vào đường dẫn import
|   |-- du_lieu_mau/                             # dữ liệu mẫu nhỏ cho kiểm thử
|   |-- test_nap.py                              # kiểm thử nap.py
|   |-- test_lam_sach.py                         # kiểm thử lam_sach.py
|   |-- test_phan_tich.py                        # kiểm thử phan_tich.py
|   `-- test_bieu_do.py                          # kiểm thử bieu_do.py
|-- tai_lieu/
|   |-- tu_dien_du_lieu.md                       # từ điển dữ liệu: ý nghĩa, đơn vị, miền giá trị từng cột
|   |-- Tom_tat_phan_tich_va_pipeline.docx       # tóm tắt phân tích và quy trình xử lý
|   |-- BAO_CAO.pdf                              # báo cáo
|   `-- SLIDE.pdf                                # trình chiếu
`-- ket_qua/
    |-- bang/b01_*.csv ... b15_*.csv             # 15 bảng kết quả
    |-- hinh/h01_*.png ... h09_*.png             # 9 hình
    |-- tom_tat.json                             # tệp tóm tắt các con số chính
    `-- nhat_ky.log                              # nhật ký lần chạy gần nhất
```


## Danh sách lớp

| Tên lớp | Tệp chứa | Trách nhiệm |
|---|---|---|
| `CauHinh` | `src/gia_nha/cau_hinh.py` | Đọc `cau_hinh.yaml`, kiểm tra khóa và ngưỡng, giữ mọi tham số ở một chỗ. |
| `CauHinhLoi` | `src/gia_nha/cau_hinh.py` | Báo lỗi khi tệp cấu hình thiếu khóa, sai kiểu hoặc sai giá trị. |
| `DuLieuLoi` và các lớp con (`ThieuCotError`, `BangRongError`, `CotToanThieuError`, `DinhDangLoi`, `KhoaKhongKhopError`) | `src/gia_nha/lop_co_so.py` | Các loại lỗi dữ liệu mà chương trình chủ động báo. |
| `NguonDuLieu` | `src/gia_nha/lop_co_so.py` | Lớp trừu tượng: đọc một nguồn thành bảng và kiểm tra cột, chọn lớp con theo nội dung tệp. |
| `NguonParquet` | `src/gia_nha/nap.py` | Đọc và nối các phần Parquet của tin rao. |
| `NguonJsonStat` | `src/gia_nha/nap.py` | Đọc bảng thu nhập JSON-stat thành bảng dọc, mỗi dòng là một cặp tỉnh-năm. |
| `NguonBangTra` | `src/gia_nha/nap.py` | Đọc bảng tra tỉnh cũ sang tỉnh mới. |
| `ChuanHoaDanhMuc` | `src/gia_nha/lop_co_so.py` | Lớp trừu tượng: chuẩn hóa một cột danh mục và đếm số ô đã sửa. |
| `ChuanHoaHuong` | `src/gia_nha/lam_sach.py` | Đưa cách viết hướng nhà về một dạng ("Đông - Nam" thành "Đông Nam"). |
| `ChuanHoaDiaDanh` | `src/gia_nha/lam_sach.py` | Tạo khóa tỉnh không dấu, bỏ tiền tố, để ghép ba nguồn. |
| `LamSachTinRao` | `src/gia_nha/lam_sach.py` | Làm sạch tin rao theo các bước cố định và thống kê số ô, số dòng đã xử lý. |
| `GhepNguon` | `src/gia_nha/lam_sach.py` | Làm sạch bảng thu nhập và bảng tra, gắn tỉnh mới và thu nhập vào từng tin. |
| `PhanTichGiaNha` | `src/gia_nha/phan_tich.py` | Giá và số năm thu nhập theo 34 tỉnh mới, đối chiếu 63 tỉnh cũ; gom mọi bảng và các con số của `tom_tat.json`. |
| `CanNhaChuan` | `src/gia_nha/phan_tich.py` | Lọc tin nghi nhập sai, học hai mô hình cả nước (nhà phố OLS, căn hộ WLS), quy mọi tin về căn nhà chuẩn rồi tính giá và số năm thu nhập theo tỉnh. |
| `_MaTran` | `src/gia_nha/phan_tich.py` | Lớp nội bộ của `CanNhaChuan`: đổi bảng tin thành ma trận biến cho hồi quy (điền ô thiếu, mã hóa dự án). |
| `GiaiThichChenhLech` | `src/gia_nha/phan_tich.py` | Vì sao các tỉnh chênh nhau: tương quan với thu nhập, phân rã chênh lệch, chênh giữa các quận trong tỉnh. |
| `DienBienThang` | `src/gia_nha/phan_tich.py` | Theo tháng: thứ hạng giá của tỉnh có ổn định không, chỉ số giá/$\mathrm{m}^2$. |
| `VeBieuDo` | `src/gia_nha/bieu_do.py` | Vẽ các hình từ một `PhanTichGiaNha` và lưu PNG. |
| `QuyTrinh` | `chay.py` | Chạy từng giai đoạn, ghi bảng, hình, nhật ký và `tom_tat.json`. |
| `ThieuDauVaoLoi` | `chay.py` | Báo lỗi khi một giai đoạn cần tệp mà giai đoạn trước chưa tạo. |


## Quyết định làm sạch dữ liệu

Các ngưỡng nằm trong `cau_hinh.yaml`. Lý do chọn ghi chi tiết trong `notebooks/1.1-khao-sat-truoc-lam-sach.ipynb`.

| Khuyết tật | Cách xử lý | Lý do |
|---|---|---|
| Có cả tin Đất và Shophouse | Chỉ giữ Nhà, Căn hộ chung cư, Biệt thự/Nhà liền kề (`loai_nha_o`) | Câu hỏi là về nhà ở. Đất và shophouse có cách định giá khác. |
| Giá ghi `0` (từ 01/2026 nguồn bắt đầu ghi `0` thay cho để trống) | Coi là thiếu (`gia_tri_thieu_gia`) | `0` không phải giá thật. Giữ lại thì trung vị bị kéo xuống. |
| Thiếu giá, diện tích, tỉnh, ngày đăng hoặc loại nhà | Bỏ tin (`cot_bat_buoc`) | Không tính được giá, giá/$\mathrm{m}^2$ hay số năm thu nhập, và không gán được tỉnh. |
| Giá hoặc diện tích phi lý (ví dụ diện tích 82 triệu $\mathrm{m}^2$, giá vài chục nghìn đồng, tin cho thuê) | Bỏ tin ngoài ngưỡng riêng của từng loại (`gia_toi_thieu`, `gia_toi_da`, `dien_tich_toi_thieu`, `dien_tich_toi_da`) | Mỗi loại có mặt bằng giá và diện tích khác nhau. Ngưỡng thấp cũng loại luôn tin cho thuê, nên không cần lọc theo chữ "thuê": trong 68,011 tin có chữ này ở tiêu đề và giá trên 1 tỷ, 71.2% có dấu hiệu là tin bán ("đang cho thuê", "dòng tiền"). |
| Tin trùng hoàn toàn | Bỏ bản trùng | Một tin chỉ được đếm một lần. |
| Tin đăng lại (cùng vị trí, loại, giá, diện tích, số phòng; cùng mô tả hoặc tiêu đề) | Giữ tin đăng sớm nhất, ghi số lần đăng vào `so_lan_dang`; gom các mức giá của cùng một căn vào `ma_can` | Căn đăng nhiều lần không có trọng số lớn hơn trong trung vị; số lần đăng vẫn được lưu ở `so_lan_dang`. |
| Số tầng, số phòng, mặt tiền, đường vào vượt mốc (ví dụ 128 phòng tắm) | Đổi ô đó thành thiếu, giữ tin (`thuoc_tinh_toi_da`) | Giá và diện tích của tin vẫn dùng được. Bỏ cả tin thì mất dữ liệu không cần thiết. |
| Cách viết hướng và tên tỉnh không thống nhất giữa các nguồn | Chuẩn hóa hướng; tạo khóa tỉnh không dấu, bỏ tiền tố | Để đếm đúng và ghép được ba nguồn. |
| Chuỗi rỗng ở tên đường, dự án | Coi là thiếu | Chuỗi rỗng không chứa giá trị nào, nên được xử lý như ô trống. |
| Tiêu đề và mô tả là văn bản tự do, chiếm phần lớn bộ nhớ | Chỉ dùng để nhận ra tin đăng lại, sau đó bỏ cột | Không dùng tiêu đề để điền ô thiếu vì dễ sai. |
| Tỉnh có ít tin | Giữ trong bảng, gắn cờ `du_tin` (từ `so_tin_toi_thieu` = 300 tin trở lên), chỉ xếp hạng các tỉnh đủ tin | Trung vị của tỉnh ít tin kém ổn định. Giữ trong bảng để không mất 8 tỉnh ít tin (như Lai Châu, Điện Biên, Cà Mau). |


## Kết quả chính

Các số dưới đây trùng với `ket_qua/tom_tat.json`.

**Ý 1: giá chênh bao nhiêu lần.**
- Trong 26 tỉnh mới có từ 300 tin trở lên, giá rao bán trung vị cao nhất ở Hà Nội (10.5 tỷ đồng), thấp nhất ở Vĩnh Long (1.7 tỷ đồng), chênh **6.18 lần**.
- Tính trên mọi tỉnh, tỷ số này là **10.83** theo 63 tỉnh cũ và **8.08** theo 34 tỉnh mới. Hệ số biến thiên (CV, bằng độ lệch chuẩn chia trung bình) của giá trung vị giữa các tỉnh tương ứng là 0.67 và 0.58.
- Tỷ số giảm do gộp đơn vị: tỉnh đắt nhất và rẻ nhất cũ được gộp chung với tỉnh khác, trong khi tập tin rao không đổi.

**Ý 2: bao nhiêu năm thu nhập.**
- Căn nhà giá trung vị đắt bằng từ **19.5 năm** thu nhập một lao động (Ninh Bình) đến **99.0 năm** (Bắc Ninh), trung vị 40.4 năm.
- **11 trên 35** tỉnh cũ đủ tin bị con số tỉnh mới mô tả lệch quá 30% so với số tính riêng.

**Ý 3: vì sao chênh.**
- Thu nhập và giá có đi cùng nhau, nhưng không chặt: Spearman **0.42** ở 34 tỉnh mới, **0.26** ở 63 tỉnh cũ. Gộp tỉnh làm mối liên hệ trông chặt hơn.

**Căn nhà chuẩn** (notebook 2.1, khóa `can_chuan_*`). Giá trung vị thô phụ thuộc cơ cấu tin rao: tỉnh nhiều biệt thự, nhà rộng có trung vị bị kéo lên. Phương án này quy mọi tin nhà phố về cùng một căn (102.5 $\mathrm{m}^2$ sàn = 29.3 $\mathrm{m}^2$/người $\times$ 3.5 người/hộ; 2 tầng trên 51.2 $\mathrm{m}^2$ đất, mặt tiền 4.1 m, 3 phòng ngủ) bằng hệ số hồi quy, giữ nguyên vị trí thật của tin.
- 28 tỉnh có từ 100 tin nhà phố: giá căn chuẩn cao nhất ở Hà Nội (7.9 tỷ đồng), thấp nhất ở Vĩnh Long (0.68 tỷ), chênh **11.6 lần**. Căn hộ chuẩn chênh ít hơn, 3.1 lần.
- Số năm thu nhập một lao động: từ **8.6 năm** (Vĩnh Long) đến **54.2 năm** (Hà Nội), trung vị 34 tỉnh **17.9 năm**.
- Thu nhập giải thích **34%** chênh lệch giá căn chuẩn giữa các tỉnh, bỏ Hà Nội và TP.HCM còn **9%**.
- Quận/huyện giải thích **56%** phương sai giá nhà phố chuẩn, tỉnh chỉ **31%**. Quận đắt nhất so với quận rẻ nhất chênh 8.4 lần ở Hà Nội và 20.2 lần ở TP.HCM mới. Vì giá còn chênh nhiều giữa các quận trong cùng một tỉnh, giá trung vị cấp tỉnh chưa phản ánh hết mức giá ở từng nơi.
- Mô hình nhà phố có $R^2$ trên tập test 0.57, căn hộ 0.90; chỉ dùng để lấy hệ số quy đổi, không để đoán giá từng căn.

**Theo thời gian.**
- Thứ hạng giá giữa các tỉnh ổn định qua 10 tháng: Spearman giữa hai tháng bất kỳ $\geq$ **0.80**.
- Tháng 3/2026 so với tháng 6/2025, trung vị giá/$\mathrm{m}^2$ của mọi tin giảm còn **87.8** (6/2025 = 100), nhưng so trong cùng quận và cùng loại nhà thì tăng lên **111.7**. Trung vị chung giảm vì tin rao chuyển sang các quận và loại nhà rẻ hơn. Đây là giá rao, mới 10 tháng, có Tết và chưa tách mùa vụ.


## Môi trường

- Python 3.12 trở lên, Windows 11.
- Thư viện ghim phiên bản trong `requirements.txt`.
- `python chay.py --giai-doan tat-ca` chạy xong trong khoảng 130 giây (lần chạy cuối ngày 19/12/2026, Intel Core Ultra 7 155U, 32 GB RAM).
- `pytest -q` qua 56 kiểm thử.
