"""Đọc cau_hinh.yaml thành một đối tượng chỉ đọc và kiểm tra giá trị."""
from __future__ import annotations

from dataclasses import dataclass, fields
from pathlib import Path

import yaml

THU_MUC_GOC = Path(__file__).resolve().parents[2]
NGUON_BAT_BUOC = ["tin_rao", "thu_nhap", "bang_tra"]
COT_TAO_THEM = ["ma_mo_ta"]        # không có trong dữ liệu thô, được tạo khi làm sạch

# Kiểu mong muốn của từng nhóm khóa
KIEU = {
    str: ["thu_muc_du_lieu", "thu_muc_du_lieu_mau"],
    dict: ["nguon", "dau_ra", "gia_toi_thieu", "gia_toi_da", "dien_tich_toi_thieu", "dien_tich_toi_da",
           "thuoc_tinh_toi_da", "bi_danh_tinh"],
    list: ["cot_tin_rao", "loai_nha_o", "gia_tri_thieu_gia", "cot_bat_buoc", "cot_trung",
           "dong_tong_hop", "tien_to_tinh"],
    int: ["nam_thu_nhap", "so_tin_toi_thieu", "dpi", "seed"],
    float: ["ti_le_khong_khop_toi_da"],
}


class CauHinhLoi(Exception):
    """Tệp cấu hình thiếu khóa hoặc có giá trị sai."""


def la_so(gia_tri):
    # Trong Python, True và False cũng là int nên phải loại riêng
    return isinstance(gia_tri, (int, float)) and not isinstance(gia_tri, bool)


@dataclass(frozen=True)
class CauHinh:
    """Toàn bộ đường dẫn, ngưỡng và tham số của một lần chạy."""

    thu_muc_du_lieu: Path
    thu_muc_du_lieu_mau: Path
    nguon: dict[str, str]
    dau_ra: dict[str, Path]
    cot_tin_rao: list[str]
    loai_nha_o: list[str]
    gia_toi_thieu: dict[str, float]
    gia_toi_da: dict[str, float]
    dien_tich_toi_thieu: dict[str, float]
    dien_tich_toi_da: dict[str, float]
    thuoc_tinh_toi_da: dict[str, dict[str, float]]
    gia_tri_thieu_gia: list[float]
    cot_bat_buoc: list[str]
    cot_trung: list[str]
    dong_tong_hop: list[str]
    tien_to_tinh: list[str]
    bi_danh_tinh: dict[str, str]
    nam_thu_nhap: int
    ti_le_khong_khop_toi_da: float
    so_tin_toi_thieu: int
    dpi: int
    seed: int

    @classmethod
    def tu_tep(cls, duong_dan: str | Path = "cau_hinh.yaml") -> CauHinh:
        """Đọc tệp YAML và tạo CauHinh.

        Tham số:
            duong_dan: đường dẫn tệp, nếu là tương đối thì tính từ thư mục gốc kho.
        Trả về:
            Đối tượng CauHinh đã kiểm tra.
        Ngoại lệ:
            CauHinhLoi: khi không thấy tệp, sai cú pháp, thiếu khóa hoặc giá trị sai.
        """
        tep = THU_MUC_GOC / duong_dan
        if not tep.is_file():
            raise CauHinhLoi(f"Không thấy tệp cấu hình: {tep.as_posix()}")
        try:
            du_lieu = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhLoi(f"{tep.name} sai cú pháp YAML: {loi}") from loi
        if not isinstance(du_lieu, dict):
            raise CauHinhLoi(f"{tep.name} phải là một bảng khóa: giá trị")

        ten_khoa = {truong.name for truong in fields(cls)}
        if set(du_lieu) != ten_khoa:
            raise CauHinhLoi(f"{tep.name} thiếu khóa: {sorted(ten_khoa - set(du_lieu))}, "
                             f"khóa lạ: {sorted(set(du_lieu) - ten_khoa)}")

        kiem_tra_kieu(du_lieu)
        kiem_tra_gia_tri(du_lieu)

        # Đổi các thư mục thành đường dẫn tính từ gốc kho
        for khoa in ["thu_muc_du_lieu", "thu_muc_du_lieu_mau"]:
            du_lieu[khoa] = THU_MUC_GOC / du_lieu[khoa]
        du_lieu["dau_ra"] = {ten: THU_MUC_GOC / thu_muc for ten, thu_muc in du_lieu["dau_ra"].items()}
        return cls(**du_lieu)


def kiem_tra_kieu(du_lieu: dict) -> None:
    """Mỗi khóa phải đúng kiểu đã khai báo ở KIEU."""
    for kieu, cac_khoa in KIEU.items():
        for khoa in cac_khoa:
            gia_tri = du_lieu[khoa]
            dung = la_so(gia_tri) if kieu is float else isinstance(gia_tri, kieu)
            if isinstance(gia_tri, bool) or not dung:
                raise CauHinhLoi(f"Khóa {khoa} phải có kiểu {kieu.__name__}, nhận được {gia_tri!r}")


def kiem_tra_gia_tri(du_lieu: dict) -> None:
    """Kiểm tra ràng buộc giữa các khóa."""
    thieu = set(NGUON_BAT_BUOC) - set(du_lieu["nguon"])
    if thieu:
        raise CauHinhLoi(f"nguon thiếu: {sorted(thieu)}")

    # Mọi cột được nhắc tới đều phải có thật
    cot_hop_le = set(du_lieu["cot_tin_rao"])
    for khoa, cot_them in [("cot_bat_buoc", []), ("cot_trung", COT_TAO_THEM)]:
        la = set(du_lieu[khoa]) - cot_hop_le - set(cot_them)
        if la:
            raise CauHinhLoi(f"{khoa} có cột không nằm trong cot_tin_rao: {sorted(la)}")

    # Ngưỡng phải có đủ mọi loại nhà ở
    loai_nha_o = set(du_lieu["loai_nha_o"])
    cac_nguong = ["gia_toi_thieu", "gia_toi_da", "dien_tich_toi_thieu", "dien_tich_toi_da", "thuoc_tinh_toi_da"]
    for khoa in cac_nguong:
        if set(du_lieu[khoa]) != loai_nha_o:
            raise CauHinhLoi(f"{khoa} phải có đúng các loại trong loai_nha_o: {sorted(loai_nha_o)}")

    for ten in ["gia", "dien_tich"]:
        for loai in loai_nha_o:
            duoi, tren = du_lieu[f"{ten}_toi_thieu"][loai], du_lieu[f"{ten}_toi_da"][loai]
            if not (la_so(duoi) and la_so(tren) and duoi < tren):
                raise CauHinhLoi(f"{ten} của {loai}: mức tối thiểu phải là số nhỏ hơn mức tối đa, "
                                 f"nhận được {duoi!r} và {tren!r}")

    for loai, cac_moc in du_lieu["thuoc_tinh_toi_da"].items():
        if not isinstance(cac_moc, dict):
            raise CauHinhLoi(f"thuoc_tinh_toi_da của {loai} phải là bảng cột: mốc")
        for cot, moc in cac_moc.items():
            if cot not in cot_hop_le or not la_so(moc):
                raise CauHinhLoi(f"thuoc_tinh_toi_da của {loai} sai ở {cot}: {moc!r}")

    if not 0 <= du_lieu["ti_le_khong_khop_toi_da"] <= 1:
        raise CauHinhLoi("ti_le_khong_khop_toi_da phải nằm trong [0, 1]")
    if du_lieu["so_tin_toi_thieu"] < 1:
        raise CauHinhLoi("so_tin_toi_thieu phải từ 1 trở lên")
