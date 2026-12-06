"""Làm sạch bảng tin rao bất động sản và thống kê chất lượng xử lý."""
import logging
import re
import unicodedata
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import BangRongError, ChuanHoaDanhMuc, ThieuCotError

logger = logging.getLogger(__name__)

COT_GIA = "price"
COT_DIEN_TICH = "area"
COT_TINH = "province_name"
COT_NGAY = "published_at"
COT_LOAI_NHA = "property_type_name"
COT_TIEU_DE = "name"
COT_MO_TA = "description"

class ChuanHoaHuong(ChuanHoaDanhMuc):
    """Chuẩn hóa cách viết hướng nhà và hướng ban công về định dạng thống nhất."""

    def __init__(self, huong_ghep: list[str] | None = None) -> None:
        super().__init__()
        self._huong_ghep = tuple(huong_ghep) if huong_ghep else (
            "Đông Nam", "Đông Bắc", "Tây Nam", "Tây Bắc"
        )

    def _chuan_hoa_gia_tri(self, gia_tri: str) -> str:
        chuoi = str(gia_tri).strip()
        for huong in self._huong_ghep:
            chuoi = chuoi.replace(huong.replace(" ", " - "), huong)
        cac_huong = chuoi.replace(" - ", ", ").split(", ")
        return ", ".join(sorted({h.strip() for h in cac_huong if h.strip()}))

class ChuanHoaDiaDanh(ChuanHoaDanhMuc):
    """Chuẩn hóa tên tỉnh thành về dạng khóa không dấu, không tiền tố, viết liền."""

    def __init__(
        self,
        bi_danh: dict[str, str] | None = None,
        tien_to: list[str] | None = None,
    ) -> None:
        super().__init__()
        self._bi_danh = dict(bi_danh) if bi_danh else {}
        self._tien_to = tuple(tien_to) if tien_to else ("thanhpho", "tinh", "tp")

    @staticmethod
    def khoa(ten: str, tien_to: tuple[str, ...] = ("thanhpho", "tinh", "tp")) -> str:
        chuoi = str(ten).strip().lower().replace("đ", "d")
        chuoi = unicodedata.normalize("NFD", chuoi)
        chuoi = "".join(c for c in chuoi if not unicodedata.combining(c))
        chuoi = re.sub(r"[^a-z0-9]", "", chuoi)
        for tt in tien_to:
            if chuoi.startswith(tt) and len(chuoi) > len(tt):
                return chuoi[len(tt):]
        return chuoi

    def _chuan_hoa_gia_tri(self, gia_tri: str) -> str:
        ten_goc = str(gia_tri).strip()
        ten_thay = self._bi_danh.get(ten_goc, ten_goc)
        return self.khoa(ten_thay, self._tien_to)

class LamSachTinRao:
    """Thực hiện quy trình làm sạch 12 bước trên bảng tin rao theo CauHinh."""

    def __init__(
        self,
        cau_hinh: CauHinh,
        chuan_hoa_dia_danh: ChuanHoaDiaDanh,
        chuan_hoa_huong: ChuanHoaHuong,
    ) -> None:
        self.cau_hinh = cau_hinh
        self.chuan_hoa_dia_danh = chuan_hoa_dia_danh
        self.chuan_hoa_huong = chuan_hoa_huong
        self._so_o_vuot_moc = 0

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        self._kiem_tra_dau_vao(df)
        self._so_o_vuot_moc = 0
        bang = df.copy()
        bang = self._bo_trung_toan_bo(bang)
        bang = self._ma_hoa_mo_ta(bang)
        bang = self._lam_sach_chuoi_rong(bang)
        bang = self._ep_kieu(bang)
        bang = self._chuan_hoa_danh_muc(bang)
        bang = self._loc_nha_o_va_thieu(bang)
        bang = self._loc_nguong_theo_loai(bang)
        bang = self._bo_tin_dang_lai(bang)
        return self._xu_ly_vuot_moc(bang)

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        self._kiem_tra_dau_vao(truoc)
        gia_so = pd.to_numeric(truoc[COT_GIA], errors="coerce")
        thieu_gia = int(
            (truoc[COT_GIA].notna() & gia_so.isin(self.cau_hinh.gia_tri_thieu_gia)).sum()
        )
        chuoi_rong = self._dem_chuoi_rong(truoc)
        trung_toan_bo = int(truoc.duplicated().sum())
        tam = self._chuan_bi_kiem_trung(truoc.copy())
        trung_khoa = int(tam.duplicated(subset=self.cau_hinh.cot_trung).sum())
        return {
            "gia_tri_thieu": thieu_gia + chuoi_rong + self._so_o_vuot_moc,
            "ban_ghi_trung": trung_toan_bo + trung_khoa,
            "kieu_sai": self._dem_kieu_sai(truoc),
            "danh_muc_chuan_hoa": self._dem_danh_muc_doi(truoc, sau),
        }

    @staticmethod
    def _kiem_tra_cot(df: pd.DataFrame, cac_cot: list[str]) -> None:
        thieu = [cot for cot in cac_cot if cot not in df.columns]
        if thieu:
            raise ThieuCotError("Bảng thiếu cột: " + ", ".join(thieu))

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        if len(df) == 0:
            raise BangRongError("Bảng đầu vào không có dòng nào")
        cot_can = [COT_GIA, COT_DIEN_TICH, COT_TINH, COT_NGAY, COT_LOAI_NHA]
        cot_can += self.cau_hinh.cot_bat_buoc
        cot_trung_goc = [c for c in self.cau_hinh.cot_trung if c != "ma_mo_ta"]
        cot_can += cot_trung_goc
        self._kiem_tra_cot(df, cot_can)

    @staticmethod
    def _bo_trung_toan_bo(bang: pd.DataFrame) -> pd.DataFrame:
        ket_qua = bang.drop_duplicates(keep="first")
        logger.info("Bỏ trùng hoàn toàn: vào %d, ra %d, loại %d",
                    len(bang), len(ket_qua), len(bang) - len(ket_qua))
        return ket_qua

    @staticmethod
    def _ma_hoa_mo_ta(bang: pd.DataFrame) -> pd.DataFrame:
        if COT_MO_TA in bang.columns:
            bang["ma_mo_ta"] = bang[COT_MO_TA].groupby(
                bang[COT_MO_TA], dropna=False
            ).ngroup()
            bang = bang.drop(columns=[COT_MO_TA])
        return bang

    @staticmethod
    def _lam_sach_chuoi_rong(bang: pd.DataFrame) -> pd.DataFrame:
        for cot in (COT_TIEU_DE, "street_name", "project_name"):
            if cot in bang.columns:
                bang[cot] = bang[cot].astype("string").str.strip().replace("", pd.NA)
        return bang

    def _ep_kieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        gia = pd.to_numeric(bang[COT_GIA], errors="coerce").astype("float64")
        bang[COT_GIA] = gia.where(~gia.isin(self.cau_hinh.gia_tri_thieu_gia), pd.NA)
        bang[COT_NGAY] = pd.to_datetime(
            bang[COT_NGAY], format="ISO8601", utc=True, errors="coerce"
        )
        for cot in ("floor_count", "bedroom_count", "bathroom_count"):
            if cot in bang.columns:
                bang[cot] = pd.to_numeric(bang[cot], errors="coerce").astype("Int64")
        return bang

    def _chuan_hoa_danh_muc(self, bang: pd.DataFrame) -> pd.DataFrame:
        for cot in ("house_direction", "balcony_direction"):
            if cot in bang.columns:
                bang[cot] = self.chuan_hoa_huong.chuan_hoa(bang[cot])
        bang[COT_TINH] = self.chuan_hoa_dia_danh.chuan_hoa(bang[COT_TINH])
        return bang

    def _loc_nha_o_va_thieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        truoc = len(bang)
        bang = bang[bang[COT_LOAI_NHA].isin(self.cau_hinh.loai_nha_o)]
        sau_loai = len(bang)
        logger.info("Lọc loại nhà ở: vào %d, ra %d, loại %d",
                    truoc, sau_loai, truoc - sau_loai)
        bang = bang.dropna(subset=self.cau_hinh.cot_bat_buoc)
        logger.info("Bỏ thiếu cột bắt buộc: vào %d, ra %d, loại %d",
                    sau_loai, len(bang), sau_loai - len(bang))
        return bang

    def _loc_nguong_theo_loai(self, bang: pd.DataFrame) -> pd.DataFrame:
        if bang.empty:
            return bang
        truoc = len(bang)
        loai = bang[COT_LOAI_NHA]
        gia_min = loai.map(self.cau_hinh.gia_toi_thieu)
        gia_max = loai.map(self.cau_hinh.gia_toi_da)
        dt_min = loai.map(self.cau_hinh.dien_tich_toi_thieu)
        dt_max = loai.map(self.cau_hinh.dien_tich_toi_da)

        dung_gia = (bang[COT_GIA] >= gia_min) & (bang[COT_GIA] <= gia_max)
        dung_dt = (bang[COT_DIEN_TICH] >= dt_min) & (bang[COT_DIEN_TICH] <= dt_max)
        ket_qua = bang[dung_gia & dung_dt]
        logger.info("Lọc ngưỡng giá và diện tích: vào %d, ra %d, loại %d",
                    truoc, len(ket_qua), truoc - len(ket_qua))
        return ket_qua

    def _bo_tin_dang_lai(self, bang: pd.DataFrame) -> pd.DataFrame:
        truoc = len(bang)
        cot_trung = [c for c in self.cau_hinh.cot_trung if c in bang.columns]
        ket_qua = bang.drop_duplicates(subset=cot_trung, keep="first")
        logger.info("Bỏ tin đăng lại: vào %d, ra %d, loại %d",
                    truoc, len(ket_qua), truoc - len(ket_qua))
        return ket_qua

    def _xu_ly_vuot_moc(self, bang: pd.DataFrame) -> pd.DataFrame:
        bang = bang.copy()
        for loai, cac_moc in self.cau_hinh.thuoc_tinh_toi_da.items():
            la_loai = bang[COT_LOAI_NHA] == loai
            for cot, moc in cac_moc.items():
                if cot in bang.columns:
                    vuot = la_loai & bang[cot].notna() & (bang[cot] > moc)
                    so_vuot = int(vuot.sum())
                    if so_vuot > 0:
                        self._so_o_vuot_moc += so_vuot
                        bang.loc[vuot, cot] = pd.NA
        if COT_TIEU_DE in bang.columns:
            bang = bang.drop(columns=[COT_TIEU_DE])
        return bang

    @staticmethod
    def _dem_chuoi_rong(truoc: pd.DataFrame) -> int:
        tong = 0
        for cot in (COT_TIEU_DE, COT_MO_TA, "street_name", "project_name"):
            if cot in truoc.columns:
                tong += int((truoc[cot].dropna().astype(str).str.strip() == "").sum())
        return tong

    def _chuan_bi_kiem_trung(self, bang: pd.DataFrame) -> pd.DataFrame:
        if COT_MO_TA in bang.columns and "ma_mo_ta" not in bang.columns:
            bang["ma_mo_ta"] = bang[COT_MO_TA].groupby(
                bang[COT_MO_TA], dropna=False
            ).ngroup()
        return bang
    
    @staticmethod
    def _dem_kieu_sai(truoc: pd.DataFrame) -> int:
        """Đếm số ô ở các cột giá, ngày và cột đếm chưa đúng kiểu dữ liệu."""
        tong = 0
        if not pd.api.types.is_numeric_dtype(truoc[COT_GIA]):
            tong += int(truoc[COT_GIA].notna().sum())
        if not pd.api.types.is_datetime64_any_dtype(truoc[COT_NGAY]):
            tong += int(truoc[COT_NGAY].notna().sum())
        for cot in ("floor_count", "bedroom_count", "bathroom_count"):
            if cot in truoc.columns and str(truoc[cot].dtype) != "Int64":
                tong += int(truoc[cot].notna().sum())
        return tong

    @staticmethod
    def _dem_danh_muc_doi(truoc: pd.DataFrame, sau: pd.DataFrame) -> int:
        """Đếm số ô tỉnh thành và hướng bị thay đổi trên các dòng được giữ lại."""
        tong = int((truoc.loc[sau.index, COT_TINH] != sau[COT_TINH]).sum())
        for cot in ("house_direction", "balcony_direction"):
            if cot in truoc.columns and cot in sau.columns:
                goc = truoc.loc[sau.index, cot].astype("string").fillna("")
                moi = sau[cot].astype("string").fillna("")
                tong += int((goc != moi).sum())
        return tong


def _tao_bo_lam_sach(cau_hinh: CauHinh) -> LamSachTinRao:
    """Khởi tạo đối tượng LamSachTinRao từ thực thể cấu hình."""
    return LamSachTinRao(
        cau_hinh=cau_hinh,
        chuan_hoa_dia_danh=ChuanHoaDiaDanh(
            bi_danh=cau_hinh.bi_danh_tinh,
            tien_to=cau_hinh.tien_to_tinh,
        ),
        chuan_hoa_huong=ChuanHoaHuong(huong_ghep=cau_hinh.huong_ghep),
    )


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Hàm công khai làm sạch bảng tin rao dựa trên cấu hình mặc định."""
    return _tao_bo_lam_sach(CauHinh.tu_tep()).lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Hàm công khai thống kê kết quả làm sạch giữa bảng trước và bảng sau."""
    return _tao_bo_lam_sach(CauHinh.tu_tep()).thong_ke(truoc, sau)