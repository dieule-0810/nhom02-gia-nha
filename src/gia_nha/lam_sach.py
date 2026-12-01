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
    def __init__(self, cau_hinh: CauHinh) -> None:
        """Nhận đầu vào file CauHinh để đọc các thông số liên quan, tự tạo bộ chuẩn hóa địa danh"""
        self.cau_hinh = cau_hinh
        self.chuan_hoa_dia_danh = ChuanHoaDiaDanh()

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Trả về bảng sạch mới, không sửa trực tiếp df, giữ nguyên chỉ số dòng"""
        self._kiem_tra_dau_vao(df)
        bang = df.copy()
        bang = self._an_danh(bang)
        bang = self._bo_trung(bang)
        bang = self._ep_kieu(bang)
        bang = self._chuan_hoa_tinh(bang)
        bang = self._bo_thieu(bang)
        return self._loc_bat_thuong(bang)

    def thong_ke(self, truoc: pd.DataFrame,
                 sau: pd.DataFrame) -> dict[str, int]:
        """Đếm tổng số việc đã làm, dựa vào sự thay đổi bảng trước và bảng sau"""
        self._kiem_tra_cot(truoc, self.cau_hinh.lay("cot_bat_buoc"))
        self._kiem_tra_cot(truoc, self.cau_hinh.lay("cot_trung"))
        thieu = truoc[self.cau_hinh.lay("cot_bat_buoc")].isna().any(axis=1)
        trung = truoc.duplicated(subset=self.cau_hinh.lay("cot_trung"))
        return {
            "Gia_tri_thieu": int(thieu.sum()),
            "Ban_ghi_trung": int(trung.sum()),
            "Kieu_sai": self._dem_kieu_sai(truoc),
            "Danh_muc_chuan_hoa": self._dem_ten_tinh_doi(truoc, sau),
        }

    @staticmethod
    def _kiem_tra_cot(df: pd.DataFrame, cac_cot: list) -> None:
        """Thông báo ThieuCotError và nêu rõ tên cột trong trường hợp có cột bị thiếu"""
        thieu = [cot for cot in cac_cot if cot not in df.columns]
        if thieu:
            raise ThieuCotError("Bang thieu cot: " + ", ".join(thieu))

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Nếu bảng rỗng hoặc thiếu cột bắt buộc thì dừng"""
        if len(df) == 0:
            raise BangRongError("Bang dau vao khong co dong nao")
        cot_can = [COT_GIA, COT_DIEN_TICH, COT_TINH, COT_NGAY, COT_LOAI_NHA]
        cot_can += self.cau_hinh.lay("cot_bat_buoc")
        cot_can += self.cau_hinh.lay("cot_trung")
        self._kiem_tra_cot(df, cot_can)

    def _an_danh(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ẩn danh thông tin liên hệ trong tiêu đề để bảo mật thông tin: giữ lại cờ cho thuê, băm tiêu đề để lọc trùng, rồi xóa cột gốc"""
        if COT_TIEU_DE not in bang.columns:
            return bang
        tieu_de = bang[COT_TIEU_DE]
        bang["la_tin_cho_thue"] = tieu_de.str.lower().str.contains(
            TU_KHOA_CHO_THUE, regex=False, na=False)
        bang["ma_tieu_de"] = tieu_de.apply(self._bam)
        return bang.drop(columns=[COT_TIEU_DE])

    @staticmethod
    def _bam(ten: object) -> object:
        """Chuyển tiêu đề thành mã ngắn, nếu cùng tiêu đề thì cùng mã"""
        if pd.isna(ten):
            return None
        return hashlib.sha1(str(ten).encode("utf-8")).hexdigest()[:12]

    def _bo_trung(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Nếu là tin đăng lại thì giữ tin trước đó"""
        cot_trung = self.cau_hinh.lay("cot_trung")
        ket_qua = bang.drop_duplicates(subset=cot_trung, keep="first")
        logger.info("Bo trung: %d dong", len(bang)- len(ket_qua))
        return ket_qua

    def _ep_kieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ép ngày về kiểu ngày giờ, giá và diện tích về kiểu số"""
        bang[COT_NGAY] = pd.to_datetime(
            bang[COT_NGAY], format="ISO8601", utc=True, errors="coerce")
        bang[COT_GIA] = pd.to_numeric(bang[COT_GIA], errors="coerce")
        bang[COT_DIEN_TICH] = pd.to_numeric(
            bang[COT_DIEN_TICH], errors="coerce")
        return bang

    def _chuan_hoa_tinh(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chuẩn hóa tên tỉnh ở các dòng có giá trị hợp lệ"""
        bang[COT_TINH] = bang[COT_TINH].apply(self._chuan_hoa_mot_o)
        return bang

    def _chuan_hoa_mot_o(self, ten: object) -> object:
        """Ô trống thì giữ nguyên, còn lại đưa qua ChuanHoaDiaDanh"""
        if pd.isna(ten):
            return ten
        return self.chuan_hoa_dia_danh.chuan_hoa(ten)

    def _bo_thieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bỏ dòng thiếu ít nhất một cột bắt buộc"""
        cot_bat_buoc = self.cau_hinh.lay("cot_bat_buoc")
        ket_qua = bang.dropna(subset=cot_bat_buoc)
        logger.info("Bo thieu: %d dong", len(bang)-len(ket_qua))
        return ket_qua

    def _loc_bat_thuong(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Giữ dòng có loại nhà, giá, diện tích nằm trong ngưỡng"""
        cau_hinh = self.cau_hinh
        dung_loai = bang[COT_LOAI_NHA].isin(cau_hinh.lay("loai_nha_o"))
        dung_gia = bang[COT_GIA].between(
            cau_hinh.lay("Gia_toi_thieu"), cau_hinh.lay("Gia_toi_da"))
        dung_dt = bang[COT_DIEN_TICH].between(
            cau_hinh.lay("Dien_tich_toi_thieu"),
            cau_hinh.lay("Dien_tich_toi_da"))
        logger.info("Loai bo: sai loai nha %d, sai gia %d, sai dien tich %d",
                    (~dung_loai).sum(), (~dung_gia).sum(), (~dung_dt).sum())
        return bang[dung_loai & dung_gia & dung_dt]

    @staticmethod
    def _dem_kieu_sai(truoc: pd.DataFrame) -> int:
        """Đếm ô có giá trị ở cột ngày/giá chưa đúng kiểu"""
        tong = 0
        if not pd.api.types.is_datetime64_any_dtype(truoc[COT_NGAY]):
            tong += int(truoc[COT_NGAY].notna().sum())
        if not pd.api.types.is_numeric_dtype(truoc[COT_GIA]):
            tong += int(truoc[COT_GIA].notna().sum())
        return tong

    @staticmethod
    def _dem_ten_tinh_doi(truoc: pd.DataFrame, sau: pd.DataFrame) -> int:
        """Đếm ô tên tỉnh ở các dòng còn lại mà giá trị sau khác trước"""
        tinh_truoc = truoc.loc[sau.index, COT_TINH]
        return int((tinh_truoc!= sau[COT_TINH]).sum())

def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng tin rao theo cau_hinh.yaml"""
    return LamSachTinRao(CauHinh.mac_dinh()).lam_sach(df)

def thong_ke_lam_sach(truoc: pd.DataFrame,
                      sau: pd.DataFrame) -> dict[str, int]:
    """Đếm số ô/dòng đã xử lý giữa hai bảng trước và sau khi làm sạch"""
    return LamSachTinRao(CauHinh.mac_dinh()).thong_ke(truoc, sau)
