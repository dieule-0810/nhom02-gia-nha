"""Đọc và kiểm tra tệp cấu hình YAML của dự án."""
from dataclasses import dataclass
from pathlib import Path
import yaml

class CauHinhLoi(Exception):
    """Ngoại lệ phát sinh khi tệp cấu hình thiếu khóa, sai kiểu hoặc sai giá trị"""

@dataclass(frozen=True)
class CauHinh:
    """Lưu trữ và kiểm tra toàn bộ tham số cấu hình từ tệp cau_hinh.yaml"""

    thu_muc_du_lieu: Path
    thu_muc_du_lieu_mau: Path
    nguon: dict[str, str]
    dau_ra: dict[str, Path]
    cot_tin_rao: list[str]
    loai_nha_o: list[str]
    gia_toi_thieu: float
    gia_toi_da: float
    dien_tich_toi_thieu: float
    dien_tich_toi_da: float
    cot_bat_buoc: list[str]
    cot_trung: list[str]
    bi_danh_tinh: dict[str, str]
    nam_thu_nhap: int
    so_tin_toi_thieu: int
    ti_le_khong_khop_toi_da: float
    dpi: int
    seed: int

    @classmethod
    def tu_tep(cls, duong_dan: str | Path | None = None) -> "CauHinh":
        """Đọc tệp YAML và khởi tạo đối tượng CauHinh đã kiểm tra"""
        tep = cls._tim_tep(duong_dan)
        du_lieu = cls._doc_yaml(tep)
        cls._kiem_tra_khoa(du_lieu)
        cls._kiem_tra_logic(du_lieu)
        return cls._tao_doi_tuong(du_lieu)

    @staticmethod
    def _tim_tep(duong_dan: str | Path | None) -> Path:
        """Xác định đường dẫn tệp cấu hình mặc định hoặc theo tham số truyền vào"""
        if duong_dan is None:
            goc = Path(__file__).resolve().parents[2]
            tep = goc / "cau_hinh.yaml"
        else:
            tep = Path(duong_dan)
        if not tep.is_file():
            raise CauHinhLoi(f"Không tìm thấy tệp cấu hình: {tep}")
        return tep

    @staticmethod
    def _doc_yaml(tep: Path) -> dict:
        """Phân tích nội dung YAML và đảm bảo kết quả là từ điển"""
        try:
            noi_dung = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhLoi(f"Tệp {tep} sai cú pháp YAML: {loi}") from loi
        if not isinstance(noi_dung, dict):
            raise CauHinhLoi(f"Tệp {tep} phải có cấu trúc khóa: giá trị")
        return noi_dung

    @classmethod
    def _kiem_tra_khoa(cls, du_lieu: dict) -> None:
        """Kiểm tra sự đầy đủ của các khóa bắt buộc trong cấu hình"""
        thieu = [k for k in cls.__dataclass_fields__ if k not in du_lieu]
        if thieu:
            raise CauHinhLoi("Cấu hình thiếu khóa: " + ", ".join(thieu))

    @staticmethod
    def _kiem_tra_logic(du_lieu: dict) -> None:
        """Kiểm tra kiểu dữ liệu, khóa con của nguồn và tính hợp lệ của ngưỡng"""
        if not isinstance(du_lieu["nguon"], dict):
            raise CauHinhLoi("Khóa nguon phải là từ điển")
        thieu_nguon = {"tin_rao", "thu_nhap", "bang_tra"} - set(du_lieu["nguon"])
        if thieu_nguon:
            raise CauHinhLoi("Khóa nguon thiếu mục: " + ", ".join(sorted(thieu_nguon)))

        if not isinstance(du_lieu["dau_ra"], dict):
            raise CauHinhLoi("Khóa dau_ra phải là từ điển")

        for ten in ("cot_tin_rao", "loai_nha_o", "cot_bat_buoc", "cot_trung"):
            if not isinstance(du_lieu[ten], list):
                raise CauHinhLoi(f"Khóa {ten} phải là danh sách")

        tap_cot = set(du_lieu["cot_tin_rao"])
        if not set(du_lieu["cot_bat_buoc"]).issubset(tap_cot):
            raise CauHinhLoi("cot_bat_buoc chứa cột không có trong cot_tin_rao")

        for ten in ("gia", "dien_tich"):
            nho = du_lieu[f"{ten}_toi_thieu"]
            lon = du_lieu[f"{ten}_toi_da"]
            if (
                isinstance(nho, bool)
                or isinstance(lon, bool)
                or not isinstance(nho, (int, float))
                or not isinstance(lon, (int, float))
            ):
                raise CauHinhLoi(f"Ngưỡng {ten} phải là kiểu số")
            if nho > lon:
                raise CauHinhLoi(f"{ten}_toi_thieu không được lớn hơn {ten}_toi_da")

    @classmethod
    def _tao_doi_tuong(cls, du_lieu: dict) -> "CauHinh":
        """Ép kiểu đường dẫn và khởi tạo thực thể CauHinh"""
        dau_ra_path = {k: Path(v) for k, v in du_lieu["dau_ra"].items()}
        return cls(
            thu_muc_du_lieu=Path(du_lieu["thu_muc_du_lieu"]),
            thu_muc_du_lieu_mau=Path(du_lieu["thu_muc_du_lieu_mau"]),
            nguon=dict(du_lieu["nguon"]),
            dau_ra=dau_ra_path,
            cot_tin_rao=list(du_lieu["cot_tin_rao"]),
            loai_nha_o=list(du_lieu["loai_nha_o"]),
            gia_toi_thieu=du_lieu["gia_toi_thieu"],
            gia_toi_da=du_lieu["gia_toi_da"],
            dien_tich_toi_thieu=du_lieu["dien_tich_toi_thieu"],
            dien_tich_toi_da=du_lieu["dien_tich_toi_da"],
            cot_bat_buoc=list(du_lieu["cot_bat_buoc"]),
            cot_trung=list(du_lieu["cot_trung"]),
            bi_danh_tinh=dict(du_lieu["bi_danh_tinh"]),
            nam_thu_nhap=int(du_lieu["nam_thu_nhap"]),
            so_tin_toi_thieu=int(du_lieu["so_tin_toi_thieu"]),
            ti_le_khong_khop_toi_da=float(du_lieu["ti_le_khong_khop_toi_da"]),
            dpi=int(du_lieu["dpi"]),
            seed=int(du_lieu["seed"]),
        )
