# Tên đề tài


## Câu hỏi phân tích

(Đang cập nhật)


## Nguồn dữ liệu

(Đang cập nhật)


## Cách chạy

**1. Tải kho mã và tạo môi trường ảo** (Windows PowerShell, chạy từ thư mục gốc của kho)

```powershell
git clone <đường dẫn kho GitHub>
cd nhom02
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu PowerShell báo lỗi "running scripts is disabled", chạy một lần
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` rồi kích hoạt lại.
Trên macOS/Linux dùng `source .venv/bin/activate`.

**2. Lấy dữ liệu thô**

Làm theo `data/raw/CACH_LAY_DU_LIEU.md`: tải 10 tệp Parquet tin rao vào `data/raw/tin_rao/`,
`thu_nhap.json` vào `data/raw/`, `converter_2025.json` vào `data/external/`, rồi kiểm mã SHA-256.

**3. Chạy notebook khảo sát**

Mở `notebooks/1.0-khao-sat-ban-dau.ipynb` trong VS Code, chọn kernel `.venv`,
bấm Restart rồi Run All (khoảng 2 phút, cần khoảng 4-7 GB RAM).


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

