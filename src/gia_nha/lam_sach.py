# Tạo stub để kiểm thử nap.py
import re
import unicodedata


class ChuanHoaDiaDanh:

    @staticmethod
    def khoa(ten):
        ten = ten.lower().strip()

        # Loại bỏ dấu tiếng Việt
        ten = unicodedata.normalize("NFD", ten)
        ten = "".join(
            ky_tu for ky_tu in ten
            if unicodedata.category(ky_tu) != "Mn"
        )

        # Chuyển đ thành d
        ten = ten.replace("đ", "d")

        # Loại bỏ khoảng trắng và ký tự đặc biệt
        ten = re.sub(r"[^a-z0-9]", "", ten)

        # Loại bỏ tiền tố hành chính
        ten = re.sub(r"^(tinh|thanhpho)", "", ten)

        return ten