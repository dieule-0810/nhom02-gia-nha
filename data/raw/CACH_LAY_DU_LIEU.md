# Cách lấy dữ liệu

Do dung lượng dữ liệu thô vượt quá 200 MB, nhóm nộp dữ liệu thô từ [Google Drive của nhóm](https://drive.google.com/drive/folders/16-W9NsFp2pMplfeROVMK2sbFUrMe6Zkn?hl=vi).

| Dữ liệu | Vị trí trong dự án | Định dạng |
|---|---|---|
| Tin rao bất động sản | `data/raw/tin_rao/shard_*.parquet` | Parquet | 
| Thu nhập theo tỉnh | `data/raw/thu_nhap.json` | JSON-stat |
| Bảng tra tỉnh trước và sau sáp nhập | `data/external/converter_2025.json` | JSON |

## Tải dữ liệu từ Google Drive

Sau khi giải nén, các tệp được sắp xếp như sau.

```text
data/
├── raw/
│   ├── tin_rao/
│   │   ├── shard_0000.parquet
│   │   ├── ...
│   │   └── shard_0009.parquet
│   └── thu_nhap.json
└── external/
    └── converter_2025.json
```

Nếu đã có đủ 12 tệp, có thể chuyển đến [mục 4](#4-kiểm-tra-tính-toàn-vẹn-của-dữ-liệu) để kiểm tra mã SHA-256. Ba mục dưới đây trình bày cách tải lại từng bộ dữ liệu từ nguồn gốc. Các lệnh đều chạy từ thư mục gốc của dự án.

## 1. Dữ liệu tin rao bất động sản

| Thông tin | Nội dung |
|---|---|
| Nguồn | TinixAI – [Vietnam Real Estates](https://huggingface.co/datasets/tinixai/vietnam-real-estates) |
| Giấy phép | CC BY-NC 4.0 (ghi nguồn, sử dụng cho mục đích phi thương mại) |
| Phiên bản | Commit `ca3fedcbb089bf65f7e4cfb03316cce4bd0d779f` |
| Ngày cập nhật | 14/04/2026 |
| Ngày tải | 22/11/2026 |

Nhóm chỉ sử dụng 10 tệp Parquet chứa thông tin tin rao. Trong lệnh tải, `--revision` xác định phiên bản nhóm đã dùng, còn `--include` giới hạn nội dung tải về ở các tệp Parquet, bỏ qua thư mục hình ảnh.

**Windows (CMD)**

```bat
pip install huggingface_hub
hf download tinixai/vietnam-real-estates --repo-type dataset --revision ca3fedcbb089bf65f7e4cfb03316cce4bd0d779f --include "shard_*.parquet" --local-dir data\raw\tin_rao
```

**macOS/Linux**

```bash
pip install huggingface_hub
hf download tinixai/vietnam-real-estates --repo-type dataset \
    --revision ca3fedcbb089bf65f7e4cfb03316cce4bd0d779f \
    --include "shard_*.parquet" --local-dir data/raw/tin_rao
```

Thư viện `huggingface_hub` chỉ dùng để tải dữ liệu nên nhóm không đưa vào `requirements.txt`.

| Tệp | Kích thước | SHA-256 |
|---|---|---|
| `shard_0000.parquet` | 164 MB | `e3fe7e7af9b4b4d01f6a93a3d9ba9dde49f7fc828eaa785a653d35d9d6a42e13` |
| `shard_0001.parquet` | 164 MB | `5c5600cde592f6d13d81898204d67c1bed54523c147e8a65666f436fdaf9c33e` |
| `shard_0002.parquet` | 163 MB | `d731d5785f9d46316c280e1353814f2477e35cef97092ae926e493c29447b2c9` |
| `shard_0003.parquet` | 164 MB | `3e1c5e7453b7e53c19c2f48740c5a23e2bb883f9ecfa813729402ece2d01831c` |
| `shard_0004.parquet` | 166 MB | `64d81f8f02844d95828e735f7a66a1ff0d47b7ea4eae64113f30aaefaba04d15` |
| `shard_0005.parquet` | 169 MB | `142164693dde331476333a7d8be97bd5d6b3bc6d38d0ce5830cfe369979e06c3` |
| `shard_0006.parquet` | 170 MB | `bbf6e44c16ea262f2710dd154d3c7b2a91b0d8cb89bc9a72d3aec52ec621b6a8` |
| `shard_0007.parquet` | 170 MB | `6623c388fdc78a430b8c8b3cc355c1e79c03153f420f6c787b678edf0989ccf5` |
| `shard_0008.parquet` | 172 MB | `2394d62e313a958361be08fbfd636e26c185805862c952e26689389417f74be5` |
| `shard_0009.parquet` | 169 MB | `6858abdac585cf85f33fc238592956c594fe7525d4c733ca31dd5e46dfe5efc0` |

## 2. Dữ liệu thu nhập theo tỉnh

| Thông tin | Nội dung |
|---|---|
| Nguồn | Cục Thống kê – Hệ thống PX-Web |
| Bảng dữ liệu | [V14.36 – Thu nhập bình quân một lao động đang làm việc phân theo địa phương](https://www.nso.gov.vn/px-web-2/?pxid=V1436) |
| Đơn vị | Nghìn đồng/tháng |
| Bản quyền | PX-Web ghi “Bản quyền: Không”. Khi sử dụng cần ghi rõ nguồn Cục Thống kê (www.nso.gov.vn). |
| Ngày cập nhật | 24/08/2026 |
| Ngày tải | 22/11/2026 |

Nhóm xuất dữ liệu từ [PX-Web](https://pxweb.nso.gov.vn/pxweb/vi/Y%20t%E1%BA%BF%2C%20v%C4%83n%20h%C3%B3a%20v%C3%A0%20MSDC/Y%20t%E1%BA%BF%2C%20v%C4%83n%20h%C3%B3a%20v%C3%A0%20MSDC/V14.36.px/) với các lựa chọn sau.

- **Tỉnh/Thành phố** — Toàn bộ 70 dòng, gồm cả nước, 6 vùng và 63 tỉnh, thành phố.
- **Năm** — Tất cả các năm từ 2018 đến “Sơ bộ 2025”.
- **Định dạng xuất** — JSON-stat file (json).

Nhóm lưu tệp tại `data/raw/thu_nhap.json` và loại các dòng tổng hợp của cả nước và 6 vùng khi xử lý dữ liệu. Do Cục Thống kê có thể cập nhật bảng này, nhóm nộp kèm bản đã dùng để người đọc có thể tái lập kết quả.

| Tệp | Kích thước | SHA-256 |
|---|---|---|
| `thu_nhap.json` | 11,6 KB | `cbd7eeb1058f0bb3982dae2a517a646eeb3931d5e82e6766244cb98681350744` |

## 3. Bảng tra tỉnh trước và sau sáp nhập

| Thông tin | Nội dung |
|---|---|
| Nguồn | [vietnamadminunits](https://github.com/tranngocminhhieu/vietnamadminunits) – Trần Ngọc Minh Hiếu |
| Giấy phép | MIT |
| Phiên bản | 1.0.4 trên PyPI |
| Ngày tải | 22/11/2026 |

Nhóm dùng tệp `converter_2025.json` để quy đổi mã tỉnh, thành phố trước và sau sáp nhập, có đối chiếu với Nghị quyết 202/2025/QH15.

Có thể tải trực tiếp tệp từ GitHub bằng các lệnh sau.

**Windows (CMD)**

```bat
if not exist data\external mkdir data\external
curl -fL -o data\external\converter_2025.json "https://raw.githubusercontent.com/tranngocminhhieu/vietnamadminunits/main/vietnamadminunits/data/converter_2025.json"
```

**macOS/Linux**

```bash
mkdir -p data/external
curl -fL -o data/external/converter_2025.json \
    "https://raw.githubusercontent.com/tranngocminhhieu/vietnamadminunits/main/vietnamadminunits/data/converter_2025.json"
```

Tệp trên nhánh `main` có thể thay đổi khi tác giả cập nhật mã nguồn. Bản nhóm nộp kèm trong tệp ZIP trùng khớp với tệp trong gói `vietnamadminunits` phiên bản 1.0.4 trên PyPI.

| Tệp | Kích thước | SHA-256 |
|---|---|---|
| `converter_2025.json` | 582 KB | `84f0848bf401b047775cbb49768c181a9271f77e4a4ec706d293b09bcb4faddd` |

## 4. Kiểm tra tính toàn vẹn của dữ liệu

Để kiểm tra các tệp đã tải có trùng với bản nhóm sử dụng hay không, chạy lệnh tương ứng với hệ điều hành và đối chiếu mã SHA-256 của từng tệp với các bảng trên.

**Windows (CMD)**

```bat
for %f in (data\raw\tin_rao\*.parquet) do @certutil -hashfile "%f" SHA256
certutil -hashfile data\raw\thu_nhap.json SHA256
certutil -hashfile data\external\converter_2025.json SHA256
```

**Linux**

```bash
sha256sum data/raw/tin_rao/*.parquet data/raw/thu_nhap.json data/external/converter_2025.json
```

**macOS**

```bash
shasum -a 256 data/raw/tin_rao/*.parquet data/raw/thu_nhap.json data/external/converter_2025.json
```
