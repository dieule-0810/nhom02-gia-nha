"""Đọc và kiểm tra tệp cấu hình .yaml"""
from pathlib import Path
import yaml

class CauHinhLoi(Exception):
    """Lỗi ở tệp cấu hình: đọc không được hoặc thiếu khóa hoặc sai kiểu"""

class CauHinh:
    """Giữ nguyên các tham số trong file cauhinh.yaml và kiểm tra ngay khi vừa tạo"""

    #khóa bắt buộc: kiểu cho phép, thêm khóa mới là thêm dòng
    KHOA_BAT_BUOC = {
        "cot_bat_buoc": list,
        "cot_trung": list,
        "loai_nha_o": list,
        "gia_toi_thieu": (int, float),
        "gia_toi_da": (int, float),
        "dien_tich_toi_thieu": (int, float),
        "dien_tich_toi_da": (int, float),
    }

    def __init__(self, du_lieu: dict) -> None:
        """Nhận dict đầu vào từ yaml, kiểm tra lỗi trước khi lưu"""
        self._kiem_tra_khoa(du_lieu)
        self._kiem_tra_khoang(du_lieu)
        self._du_lieu = dict(du_lieu)

    @classmethod
    def tu_tep(cls, duong_dan: str | Path) -> "CauHinh":
        """Đọc tệp yaml rồi tạo CauHinh, nếu lỗi đọc tệp thì báo lỗi"""
        duong_dan = Path(duong_dan)
        if not duong_dan.is_file():
            raise CauHinhLoi(f"Khong tim thay tep cau hinh: {duong_dan}")
        try:
            noi_dung = yaml.safe_load(duong_dan.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhLoi(f"Tep {duong_dan} sai cu phap yaml: {loi}")
        if not isinstance(noi_dung, dict):
            raise CauHinhLoi(f"{duong_dan} phai gom cac dong khoa: gia tri")
        return cls(noi_dung)

    @classmethod
    def mac_dinh(cls) -> "CauHinh":
        """Đọc cau_hinh.yaml ở thư mục gốc"""
        goc = Path(__file__).resolve().parents[2]
        return cls.tu_tep(goc/"cau_hinh.yaml")

    def lay(self, khoa: str) -> object:
        """Lấy giá trị của một khóa bất kì, không có thì báo CauHinhLoi"""
        if khoa not in self._du_lieu:
            raise CauHinhLoi(f"Cau hinh khong co khoa: {khoa}")
        return self._du_lieu[khoa]

    def __repr__(self) -> str:
        """In ra số các khóa đang tồn tại"""
        return f"CauHinh({len(self._du_lieu)} khoa)"

    def _kiem_tra_khoa(self, du_lieu: dict) -> None:
        """Thông báo lỗi các khóa thiếu và/hoặc khóa sai kiểu"""
        thieu = []
        sai_kieu = []
        for khoa, kieu in self.KHOA_BAT_BUOC.items():
            if khoa not in du_lieu:
                thieu.append(khoa)
            elif not isinstance(du_lieu[khoa], kieu):
                sai_kieu.append(khoa)
        if thieu:
            raise CauHinhLoi("Thieu khoa: " + ", ".join(thieu))
        if sai_kieu:
            raise CauHinhLoi("Sai kieu: " + ", ".join(sai_kieu))

    @staticmethod
    def _kiem_tra_khoang(du_lieu: dict) -> None:
        """Gía trị nhỏ nhất không được lớn hơn giá trị lớn nhất"""
        for ten in ("gia", "dien_tich"):
            nho = du_lieu[ten + "_toi_thieu"]
            lon = du_lieu[ten + "_toi_da"]
            if nho > lon:
                raise CauHinhLoi(f"{ten}_toi_thieu lon hon {ten}_toi_da")
