# Tên đề tài


## Câu hỏi phân tích

(Đang cập nhật)


## Nguồn dữ liệu

(Đang cập nhật)


## Cách chạy

**1. Tải kho mã và tạo môi trường ảo**

Nếu chưa có kho trên máy, tải về rồi vào thư mục kho:
```bash
git clone <đường dẫn kho GitHub> nhom02
cd nhom02
```

Tại thư mục gốc của kho, chọn một khối (tùy từng máy), copy cả khối rồi dán vào terminal:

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

Làm theo `data/raw/CACH_LAY_DU_LIEU.md`: tải 10 tệp Parquet tin rao vào `data/raw/tin_rao/`, `thu_nhap.json` vào `data/raw/`, `converter_2025.json` vào `data/external/`, rồi kiểm mã SHA-256.

**3. Chạy notebook khảo sát**

Mở `notebooks/1.0-khao-sat-ban-dau.ipynb` trong VS Code, chọn kernel `.venv`, bấm Restart rồi Run All (khoảng 2 phút, cần khoảng 4-7 GB RAM).


## Cấu trúc thư mục

(Đang cập nhật)


## Danh sách lớp

| Tên lớp | Tệp chứa | Trách nhiệm |

|---|---|---|


## Quyết định làm sạch dữ liệu

| Khuyết tật | Cách xử lý | Lý do |

|---|---|---|


## Kết quả chính

(Đang cập nhật)



## Môi trường

(Đang cập nhật)

