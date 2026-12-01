"""Làm sạch bảng tin rao các bất động sản"""
import hashlib
import logging
import unicodedata
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ThieuCotError

logger = logging.getLogger(__name__)

COT_GIA = "price"
COT_DIEN_TICH = "area"
COT_TINH = "province_name"
COT_NGAY = "published_at"
COT_LOAI_NHA = "property_type_name"
COT_TIEU_DE = "name"
TU_KHOA_CHO_THUE = "cho thuê"

class ChuanHoaDiaDanh:
    """Chuẩn hóa tên tỉnh về 1 định dạng: không dấu, không tiền tố, viết liền"""
    TIEN_TO = ("thanhpho", "tinh", "tp")

    def __init__(self) -> None:
        """Khởi tạo số lần sửa bắt đầu từ 0"""
        self._so_lan_sua = 0

    @property
    def so_lan_sua(self) -> int:
        """Số lần tên đã bị đổi trong quá trình chuẩn hóa"""
        return self._so_lan_sua

    @staticmethod
    def khoa(ten: str) -> str:
        """Bỏ dấu, bỏ kí tự lạ, bỏ tiền tố tỉnh/thành phố, và viết thường"""
        ten = str(ten).strip().lower().replace("đ", "d")
        ten = unicodedata.normalize("NFD", ten)
        chu = "".join(c for c in ten if c.isalnum())
        for tien_to in ChuanHoaDiaDanh.TIEN_TO:
            if chu.startswith(tien_to) and len(chu)>len(tien_to):
                return chu[len(tien_to):]
        return chu

    def chuan_hoa(self, ten: str) -> str:
        """Chuẩn hóa một tên, nếu có thay đổi tên gốc thì tăng bộ đếm"""
        ket_qua = self.khoa(ten)
        if ket_qua!=ten:
            self._so_lan_sua += 1
        return ket_qua

    def __repr__(self) -> str:
        """In ra số lần đã sửa"""
        return f"ChuanHoaDiaDanh(so_lan_sua={self._so_lan_sua})"

class LamSachTinRao:
    """Làm sạch bảng tin rao theo các thông số, ngưỡng từ file CauHinh"""
