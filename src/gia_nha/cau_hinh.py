"""Đọc và kiểm tra tệp cấu hình YAML của dự án."""
from dataclasses import dataclass
from pathlib import Path
import yaml

class CauHinhLoi(Exception):
    """Ngoại lệ phát sinh khi tệp cấu hình thiếu khóa, sai kiểu hoặc sai giá trị."""

# Các vai trò cột mà mã làm sạch dùng; ten_cot trong cấu hình phải có đủ
VAI_TRO_COT = (
    "tieu_de", "mo_ta", "loai_nha", "tinh", "duong", "du_an", "gia", "dien_tich", "ngay",
    "so_tang", "so_phong_ngu", "so_phong_tam", "mat_tien", "chieu_sau", "duong_vao",
    "huong_nha", "huong_ban_cong",
)

# Các khóa con bắt buộc của khối phan_tich (chốt ở notebooks 2.0, 2.1)
KHOA_PHAN_TICH = (
    "so_tin_toi_thieu_loai", "so_tin_toi_thieu_thang", "nguong_lech", "tinh_lon", "can_chuan",
)

@dataclass(frozen=True)
class CauHinh:
    """Lưu trữ và kiểm tra toàn bộ tham số cấu hình từ tệp cau_hinh.yaml."""

    thu_muc_du_lieu: Path
    thu_muc_du_lieu_mau: Path
    nguon: dict[str, str]
    dau_ra: dict[str, Path]
    cot_tin_rao: list[str]
    doi_ten_cot: dict[str, str]
    ten_cot: dict[str, str]
    loai_nha_o: list[str]
    gia_toi_thieu: dict[str, float]
    gia_toi_da: dict[str, float]
    dien_tich_toi_thieu: dict[str, float]
    dien_tich_toi_da: dict[str, float]
    thuoc_tinh_toi_da: dict[str, dict[str, float]]
    gia_tri_thieu_gia: list[object]
    cot_bat_buoc: list[str]
    cot_trung: list[str]
    dong_tong_hop: list[str]
    tien_to_tinh: list[str]
    huong_ghep: list[str]
    bi_danh_tinh: dict[str, str]
    nam_thu_nhap: int
    ti_le_khong_khop_toi_da: float
    so_tin_toi_thieu: int
    dpi: int
    seed: int
    phan_tich: dict[str, object]

    @property
    def cot_thu_nhap(self) -> str:
        """Tên cột thu nhập gắn vào tin rao, ví dụ thu_nhap_2025_nghin_dong_thang.

        Trả về:
            Tên cột thu nhập.
        """
        return f"thu_nhap_{self.nam_thu_nhap}_nghin_dong_thang"

    @classmethod
    def tu_tep(cls, duong_dan: str | Path | None = None) -> "CauHinh":
        """Đọc tệp YAML, kiểm tra tính hợp lệ và khởi tạo đối tượng CauHinh.

        Tham số:
            duong_dan: tệp YAML; bỏ trống thì dùng cau_hinh.yaml ở thư mục gốc.

        Trả về:
            Đối tượng CauHinh đã kiểm tra.
        """
        tep = cls._tim_tep(duong_dan)
        du_lieu = cls._doc_yaml(tep)
        cls._kiem_tra_khoa(du_lieu)
        cls._kiem_tra_logic(du_lieu)
        return cls._tao_doi_tuong(du_lieu)

    @staticmethod
    def _tim_tep(duong_dan: str | Path | None) -> Path:
        """Xác định đường dẫn tệp cấu hình mặc định hoặc theo tham số truyền vào."""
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
        """Phân tích nội dung tệp YAML và đảm bảo kết quả là từ điển."""
        try:
            noi_dung = yaml.safe_load(tep.read_text(encoding="utf-8"))
        except yaml.YAMLError as loi:
            raise CauHinhLoi(f"Tệp {tep} sai cú pháp YAML: {loi}") from loi
        if not isinstance(noi_dung, dict):
            raise CauHinhLoi(f"Tệp {tep} phải có cấu trúc khóa: giá trị")
        return noi_dung

    @classmethod
    def _kiem_tra_khoa(cls, du_lieu: dict) -> None:
        """Kiểm tra sự đầy đủ của toàn bộ các khóa bắt buộc trong cấu hình."""
        thieu = [k for k in cls.__dataclass_fields__ if k not in du_lieu]
        if thieu:
            raise CauHinhLoi("Cấu hình thiếu khóa: " + ", ".join(thieu))

    @staticmethod
    def _kiem_tra_logic(du_lieu: dict) -> None:
        """Kiểm tra kiểu dữ liệu, khóa con và tính hợp lệ của ngưỡng theo loại."""
        if not isinstance(du_lieu["nguon"], dict):
            raise CauHinhLoi("Khóa nguon phải là từ điển")
        thieu_nguon = {"tin_rao", "thu_nhap", "bang_tra"} - set(du_lieu["nguon"])
        if thieu_nguon:
            raise CauHinhLoi("Khóa nguon thiếu mục: " + ", ".join(sorted(thieu_nguon)))

        phan_tich = du_lieu["phan_tich"]
        if not isinstance(phan_tich, dict):
            raise CauHinhLoi("Khóa phan_tich phải là từ điển")
        thieu_pt = [k for k in KHOA_PHAN_TICH if k not in phan_tich]
        if thieu_pt:
            raise CauHinhLoi("Khóa phan_tich thiếu mục: " + ", ".join(thieu_pt))
        if not isinstance(phan_tich["can_chuan"], dict):
            raise CauHinhLoi("Khóa phan_tich.can_chuan phải là từ điển")

        if not isinstance(du_lieu["dau_ra"], dict):
            raise CauHinhLoi("Khóa dau_ra phải là từ điển")

        cac_ds = (
            "cot_tin_rao", "loai_nha_o", "gia_tri_thieu_gia",
            "cot_bat_buoc", "cot_trung", "dong_tong_hop",
            "tien_to_tinh", "huong_ghep",
        )
        for ten in cac_ds:
            if not isinstance(du_lieu[ten], list):
                raise CauHinhLoi(f"Khóa {ten} phải là danh sách")

        for ten in ("doi_ten_cot", "ten_cot"):
            if not isinstance(du_lieu[ten], dict):
                raise CauHinhLoi(f"Khóa {ten} phải là từ điển")
        doi_ten = du_lieu["doi_ten_cot"]
        if not set(doi_ten).issubset(du_lieu["cot_tin_rao"]):
            raise CauHinhLoi("doi_ten_cot chứa cột không có trong cot_tin_rao")
        thieu_vai_tro = [v for v in VAI_TRO_COT if v not in du_lieu["ten_cot"]]
        if thieu_vai_tro:
            raise CauHinhLoi("ten_cot thiếu vai trò: " + ", ".join(thieu_vai_tro))

        # Tên cột trong bảng sạch: cột có trong doi_ten_cot lấy tên mới, cột khác giữ tên gốc
        tap_cot = {doi_ten.get(cot, cot) for cot in du_lieu["cot_tin_rao"]}
        if not set(du_lieu["ten_cot"].values()).issubset(tap_cot):
            raise CauHinhLoi("ten_cot chứa cột không có trong bảng sau khi đổi tên")
        for ten in ("cot_bat_buoc", "cot_trung"):
            if not set(du_lieu[ten]).issubset(tap_cot):
                raise CauHinhLoi(f"{ten} chứa cột không có trong bảng sau khi đổi tên")

        cac_loai = set(du_lieu["loai_nha_o"])
        for ten in ("gia", "dien_tich"):
            nguong_nho = du_lieu[f"{ten}_toi_thieu"]
            nguong_lon = du_lieu[f"{ten}_toi_da"]
            if not isinstance(nguong_nho, dict) or not isinstance(nguong_lon, dict):
                raise CauHinhLoi(f"Ngưỡng {ten} phải là từ điển theo loại nhà ở")
            if not cac_loai.issubset(nguong_nho) or not cac_loai.issubset(nguong_lon):
                raise CauHinhLoi(f"Ngưỡng {ten} thiếu định nghĩa cho một số loại nhà ở")
            for loai in cac_loai:
                nho, lon = nguong_nho[loai], nguong_lon[loai]
                if (
                    isinstance(nho, bool)
                    or isinstance(lon, bool)
                    or not isinstance(nho, (int, float))
                    or not isinstance(lon, (int, float))
                ):
                    raise CauHinhLoi(f"Ngưỡng {ten} của {loai} phải là kiểu số")
                if nho > lon:
                    raise CauHinhLoi(f"{ten}_toi_thieu của {loai} lớn hơn {ten}_toi_da")

    @classmethod
    def _tao_doi_tuong(cls, du_lieu: dict) -> "CauHinh":
        """Ép kiểu đường dẫn và khởi tạo thực thể CauHinh bất biến."""
        return cls(
            thu_muc_du_lieu=Path(du_lieu["thu_muc_du_lieu"]),
            thu_muc_du_lieu_mau=Path(du_lieu["thu_muc_du_lieu_mau"]),
            nguon=dict(du_lieu["nguon"]),
            dau_ra={k: Path(v) for k, v in du_lieu["dau_ra"].items()},
            cot_tin_rao=list(du_lieu["cot_tin_rao"]),
            doi_ten_cot=dict(du_lieu["doi_ten_cot"]),
            ten_cot=dict(du_lieu["ten_cot"]),
            loai_nha_o=list(du_lieu["loai_nha_o"]),
            gia_toi_thieu=dict(du_lieu["gia_toi_thieu"]),
            gia_toi_da=dict(du_lieu["gia_toi_da"]),
            dien_tich_toi_thieu=dict(du_lieu["dien_tich_toi_thieu"]),
            dien_tich_toi_da=dict(du_lieu["dien_tich_toi_da"]),
            thuoc_tinh_toi_da={k: dict(v) for k, v in du_lieu["thuoc_tinh_toi_da"].items()},
            gia_tri_thieu_gia=list(du_lieu["gia_tri_thieu_gia"]),
            cot_bat_buoc=list(du_lieu["cot_bat_buoc"]),
            cot_trung=list(du_lieu["cot_trung"]),
            dong_tong_hop=list(du_lieu["dong_tong_hop"]),
            tien_to_tinh=list(du_lieu["tien_to_tinh"]),
            huong_ghep=list(du_lieu["huong_ghep"]),
            bi_danh_tinh=dict(du_lieu["bi_danh_tinh"]),
            nam_thu_nhap=int(du_lieu["nam_thu_nhap"]),
            ti_le_khong_khop_toi_da=float(du_lieu["ti_le_khong_khop_toi_da"]),
            so_tin_toi_thieu=int(du_lieu["so_tin_toi_thieu"]),
            dpi=int(du_lieu["dpi"]),
            seed=int(du_lieu["seed"]),
            phan_tich=dict(du_lieu["phan_tich"]),
        )