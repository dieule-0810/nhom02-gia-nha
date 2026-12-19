"""Lam sach bang tin rao bat dong san va thong ke so o, so dong da xu ly."""
import logging
import re
import unicodedata

import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import (
    BangRongError,
    ChuanHoaDanhMuc,
    CotToanThieuError,
    KhoaKhongKhopError,
    ThieuCotError,
)

logger = logging.getLogger(__name__)

# Nhom vai tro cot (khoa cua cau_hinh.ten_cot); ten cot that lay tu cau hinh
VT_SO_THUC = ("dien_tich", "mat_tien", "chieu_sau", "duong_vao")
VT_SO_DEM = ("so_tang", "so_phong_ngu", "so_phong_tam")
VT_HUONG = ("huong_nha", "huong_ban_cong")

# Ten hai buoc bo trung, dung chung cho nhat ky va cho thong_ke
BUOC_TRUNG_TOAN_BO = "Bỏ trùng hoàn toàn"
BUOC_TIN_DANG_LAI = "Bỏ tin đăng lại"


class ChuanHoaHuong(ChuanHoaDanhMuc):
    """Chuan hoa cach viet huong nha va huong ban cong ve mot dinh dang thong nhat."""

    def __init__(self, huong_ghep: list[str] | None = None) -> None:
        """Khoi tao bo chuan hoa huong.

        Tham so:
            huong_ghep: cac huong ghep hai chu, vi du "Đông Nam";
                mac dinh dung bon huong ghep quen thuoc.
        """
        super().__init__()
        self._huong_ghep = tuple(huong_ghep) if huong_ghep else (
            "Đông Nam", "Đông Bắc", "Tây Nam", "Tây Bắc"
        )

    def _chuan_hoa_gia_tri(self, gia_tri: str) -> str:
        """Viet lai mot gia tri huong: "Đông - Nam" thanh "Đông Nam", sap xep cac huong."""
        chuoi = str(gia_tri).strip()
        for huong in self._huong_ghep:
            chuoi = chuoi.replace(huong.replace(" ", " - "), huong)
        cac_huong = chuoi.replace(" - ", ", ").split(", ")
        return ", ".join(sorted({h.strip() for h in cac_huong if h.strip()}))


class ChuanHoaDiaDanh(ChuanHoaDanhMuc):
    """Chuan hoa ten tinh thanh ve dang khoa khong dau, khong tien to, viet lien."""

    def __init__(
        self,
        bi_danh: dict[str, str] | None = None,
        tien_to: list[str] | None = None,
    ) -> None:
        """Khoi tao bo chuan hoa ten tinh.

        Tham so:
            bi_danh: tu dien doi ten cu sang ten moi truoc khi tao khoa.
            tien_to: cac tien to bo di, vi du "thanhpho", "tinh", "tp".
        """
        super().__init__()
        self._bi_danh = dict(bi_danh) if bi_danh else {}
        self._tien_to = tuple(tien_to) if tien_to else ("thanhpho", "tinh", "tp")

    @staticmethod
    def khoa(ten: str, tien_to: tuple[str, ...] = ("thanhpho", "tinh", "tp")) -> str:
        """Tao khoa so khop cho mot ten tinh.

        Tham so:
            ten: ten tinh, vi du "Thành phố Hồ Chí Minh".
            tien_to: cac tien to bo di sau khi bo dau va khoang trang.

        Tra ve:
            Khoa viet thuong, khong dau, khong tien to, vi du "hochiminh".
        """
        chuoi = str(ten).strip().lower().replace("đ", "d")
        chuoi = unicodedata.normalize("NFD", chuoi)
        chuoi = "".join(c for c in chuoi if not unicodedata.combining(c))
        chuoi = re.sub(r"[^a-z0-9]", "", chuoi)
        for tt in tien_to:
            if chuoi.startswith(tt) and len(chuoi) > len(tt):
                return chuoi[len(tt):]
        return chuoi

    def _chuan_hoa_gia_tri(self, gia_tri: str) -> str:
        """Doi bi danh (neu co) roi tao khoa cho mot ten tinh."""
        ten_goc = str(gia_tri).strip()
        ten_thay = self._bi_danh.get(ten_goc, ten_goc)
        return self.khoa(ten_thay, self._tien_to)


class LamSachTinRao:
    """Lam sach bang tin rao theo cac buoc co dinh, moi nguong lay tu CauHinh."""

    def __init__(
        self,
        cau_hinh: CauHinh,
        chuan_hoa_dia_danh: ChuanHoaDiaDanh,
        chuan_hoa_huong: ChuanHoaHuong,
    ) -> None:
        """Khoi tao bo lam sach.

        Tham so:
            cau_hinh: cau hinh doc tu cau_hinh.yaml.
            chuan_hoa_dia_danh: bo chuan hoa ten tinh.
            chuan_hoa_huong: bo chuan hoa huong nha, huong ban cong.
        """
        self.cau_hinh = cau_hinh
        self.chuan_hoa_dia_danh = chuan_hoa_dia_danh
        self.chuan_hoa_huong = chuan_hoa_huong

    @property
    def cot(self) -> dict[str, str]:
        """Ten cot theo vai tro, vi du cot["gia"] la "gia"; lay tu cau_hinh.ten_cot.

        Tra ve:
            Tu dien vai tro -> ten cot.
        """
        return self.cau_hinh.ten_cot

    # ----- Cac phuong thuc cong khai -----

    def doi_ten_cot(self, df: pd.DataFrame) -> pd.DataFrame:
        """Doi ten cot goc sang ten tieng Viet theo cau_hinh.doi_ten_cot.

        Cot khong co trong doi_ten_cot (ke ca cot da doi ten) giu nguyen, nen goi lai tren
        bang da doi ten khong lam thay doi gi.

        Tham so:
            df: bang tin rao; khong bi sua.

        Tra ve:
            Bang moi voi ten cot da doi.
        """
        return df.rename(columns=self.cau_hinh.doi_ten_cot)

    def lam_sach_va_thong_ke(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
        """Lam sach va thong ke trong mot lan chay cac buoc (nhanh va it bo nho hon goi rieng).

        Tham so:
            df: bang tin rao tho; khong bi sua.

        Tra ve:
            Cap (bang da lam sach, tu dien bon khoa nhu thong_ke).

        Ngoai le:
            BangRongError, ThieuCotError, CotToanThieuError: nhu lam_sach.
        """
        bang, so_dong = self._chay_cac_buoc(df)
        self._ghi_nhat_ky(so_dong)
        return bang, self._tinh_thong_ke(df, bang, so_dong)

    def lam_sach(self, df: pd.DataFrame) -> pd.DataFrame:
        """Lam sach bang tin rao va ghi so dong vao, ra, bi loai cua tung buoc vao nhat ky.

        Tham so:
            df: bang tin rao tho; khong bi sua.

        Tra ve:
            Bang moi da lam sach.

        Ngoai le:
            BangRongError: khi df khong co dong nao.
            ThieuCotError: khi df thieu cot bat buoc.
            CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
        """
        bang, so_dong = self._chay_cac_buoc(df)
        self._ghi_nhat_ky(so_dong)
        return bang

    def thong_ke(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
        """Dem so o, so dong da xu ly trong lan lam sach tu truoc sang sau.

        So dong trung duoc dem bang cach chay lai cac buoc tren truoc (khong ghi nhat ky),
        nen luon khop voi so dong loai o hai buoc bo trung trong nhat ky.

        Tham so:
            truoc: bang tho da dua vao lam_sach.
            sau: bang lam_sach(truoc) tra ve.

        Tra ve:
            Tu dien bon khoa: gia_tri_thieu, ban_ghi_trung, kieu_sai, danh_muc_chuan_hoa.

        Ngoai le:
            BangRongError, ThieuCotError, CotToanThieuError: nhu lam_sach.
        """
        _, so_dong = self._chay_cac_buoc(truoc)
        return self._tinh_thong_ke(truoc, sau, so_dong)

    # ----- Nhat ky va thong ke -----

    @staticmethod
    def _ghi_nhat_ky(so_dong: list[tuple[str, int, int]]) -> None:
        """Ghi so dong vao, ra, bi loai cua tung buoc."""
        for ten_buoc, vao, ra in so_dong:
            logger.info("%s: vào %d, ra %d, loại %d", ten_buoc, vao, ra, vao - ra)

    def _tinh_thong_ke(
        self,
        truoc: pd.DataFrame,
        sau: pd.DataFrame,
        so_dong: list[tuple[str, int, int]],
    ) -> dict[str, int]:
        """Tinh bon so thong ke tu bang truoc, bang sau va so dong cua tung buoc."""
        truoc = self.doi_ten_cot(truoc)
        so_loai = {ten_buoc: vao - ra for ten_buoc, vao, ra in so_dong}
        return {
            "gia_tri_thieu": (self._dem_gia_thieu(truoc) + self._dem_chuoi_rong(truoc)
                              + self._dem_vuot_moc(truoc, sau)),
            "ban_ghi_trung": so_loai[BUOC_TRUNG_TOAN_BO] + so_loai[BUOC_TIN_DANG_LAI],
            "kieu_sai": self._dem_kieu_sai(truoc),
            "danh_muc_chuan_hoa": self._dem_danh_muc_doi(truoc, sau),
        }

    # ----- Kiem tra dau vao -----

    def _kiem_tra_dau_vao(self, df: pd.DataFrame) -> None:
        """Bao loi neu bang rong, thieu cot can dung, hoac cot bat buoc toan thieu."""
        if len(df) == 0:
            raise BangRongError("Bảng đầu vào không có dòng nào")
        cot_can = [self.cot[vt] for vt in ("gia", "dien_tich", "tinh", "ngay", "loai_nha")]
        cot_can += self.cau_hinh.cot_bat_buoc
        cot_can += [c for c in self.cau_hinh.cot_trung if c != "ma_mo_ta"]
        thieu = [cot for cot in dict.fromkeys(cot_can) if cot not in df.columns]
        if thieu:
            raise ThieuCotError("Bảng thiếu cột: " + ", ".join(thieu))
        for cot in self.cau_hinh.cot_bat_buoc:
            if df[cot].isna().all():
                raise CotToanThieuError(f"Cột bắt buộc {cot} không có giá trị nào")

    # ----- Cac buoc lam sach -----

    def _chay_cac_buoc(
        self, df: pd.DataFrame
    ) -> tuple[pd.DataFrame, list[tuple[str, int, int]]]:
        """Chay lan luot cac buoc tren mot ban sao nong cua df (df khong bi sua).

        Buoc dau doi ten cot goc sang ten tieng Viet; moi buoc sau dung ten da doi.

        Tra ve:
            Bang da lam sach va danh sach (ten buoc, so dong vao, so dong ra).
        """
        df = self.doi_ten_cot(df)
        self._kiem_tra_dau_vao(df)
        # Ma hoa mo ta dau tien: cot description chiem phan lon bo nho, bo som de cac buoc
        # sau (ke ca bo trung hoan toan) khong phai sao chep va bam chuoi dai.
        # Moi mo ta ung voi dung mot ma nen bo trung theo ma cho ket qua nhu bo trung theo chu.
        cac_buoc = [
            ("Mã hóa mô tả", self._ma_hoa_mo_ta),
            (BUOC_TRUNG_TOAN_BO, self._bo_trung_toan_bo),
            ("Chuỗi rỗng thành thiếu", self._lam_sach_chuoi_rong),
            ("Ép kiểu", self._ep_kieu),
            ("Chuẩn hóa danh mục", self._chuan_hoa_danh_muc),
            ("Lọc loại nhà ở", self._loc_nha_o),
            ("Bỏ thiếu cột bắt buộc", self._bo_thieu_bat_buoc),
            ("Lọc ngưỡng giá và diện tích", self._loc_nguong_theo_loai),
            (BUOC_TIN_DANG_LAI, self._bo_tin_dang_lai),
            ("Tạo mã tin và mã căn", self._tao_ma_tin_ma_can),
            ("Vượt mốc thành thiếu", self._xu_ly_vuot_moc),
            ("Bỏ cột tiêu đề và mã mô tả", self._bo_cot_tieu_de),
        ]
        # Ban sao nong: khong chep du lieu; pandas 3 (copy-on-write) bao dam gan cot
        # tren bang khong lam doi df
        bang = df.copy(deep=False)
        so_dong = []
        for ten_buoc, buoc in cac_buoc:
            vao = len(bang)
            bang = buoc(bang)
            so_dong.append((ten_buoc, vao, len(bang)))
        return bang, so_dong

    @staticmethod
    def _bo_trung_toan_bo(bang: pd.DataFrame) -> pd.DataFrame:
        """Bo dong trung khop moi cot, giu dong dau."""
        return bang.drop_duplicates(keep="first")

    def _ma_hoa_mo_ta(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Thay cot mo ta dai bang ma so ma_mo_ta (cung mo ta thi cung ma)."""
        mo_ta = self.cot["mo_ta"]
        if mo_ta in bang.columns:
            ma = bang[mo_ta].groupby(bang[mo_ta], dropna=False).ngroup()
            bang = bang.drop(columns=[mo_ta])
            bang["ma_mo_ta"] = ma
        return bang

    def _lam_sach_chuoi_rong(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Cat khoang trang o cac cot chu; chuoi rong thanh gia tri thieu."""
        for cot in (self.cot["tieu_de"], self.cot["duong"], self.cot["du_an"]):
            if cot in bang.columns:
                bang[cot] = bang[cot].astype("string").str.strip().replace("", pd.NA)
        return bang

    @staticmethod
    def _sang_so(cot: pd.Series) -> pd.Series:
        """Doi sang so thuc; o khong doi duoc thanh NaN."""
        return pd.to_numeric(cot, errors="coerce").astype("float64")

    @classmethod
    def _sang_so_dem(cls, cot: pd.Series) -> pd.Series:
        """Doi sang so nguyen Int64; o khong doi duoc hoac co phan le thanh thieu."""
        so = cls._sang_so(cot)
        return so.where(so % 1 == 0).astype("Int64")

    @staticmethod
    def _sang_ngay(cot: pd.Series) -> pd.Series:
        """Doi sang ngay gio Viet Nam; o khong doi duoc thanh NaT."""
        ngay = pd.to_datetime(cot, format="ISO8601", errors="coerce")
        if ngay.dt.tz is not None:  # cot da doi kieu tu truoc
            return ngay.dt.tz_convert("Asia/Ho_Chi_Minh")
        return ngay.dt.tz_localize("Asia/Ho_Chi_Minh")

    def _ep_kieu(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Ep kieu gia, ngay, cac cot so; gia nam trong gia_tri_thieu_gia thanh thieu."""
        cot_gia, cot_ngay = self.cot["gia"], self.cot["ngay"]
        gia = self._sang_so(bang[cot_gia])
        bang[cot_gia] = gia.where(~gia.isin(self.cau_hinh.gia_tri_thieu_gia))
        bang[cot_ngay] = self._sang_ngay(bang[cot_ngay])
        for cot in (self.cot[vt] for vt in VT_SO_THUC):
            if cot in bang.columns:
                bang[cot] = self._sang_so(bang[cot])
        for cot in (self.cot[vt] for vt in VT_SO_DEM):
            if cot in bang.columns:
                bang[cot] = self._sang_so_dem(bang[cot])
        return bang

    def _chuan_hoa_danh_muc(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Chuan hoa huong nha, huong ban cong va ten tinh."""
        for cot in (self.cot[vt] for vt in VT_HUONG):
            if cot in bang.columns:
                bang[cot] = self.chuan_hoa_huong.chuan_hoa(bang[cot])
        bang[self.cot["tinh"]] = self.chuan_hoa_dia_danh.chuan_hoa(bang[self.cot["tinh"]])
        return bang

    def _loc_nha_o(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Giu cac loai nha o trong cau_hinh.loai_nha_o."""
        return bang[bang[self.cot["loai_nha"]].isin(self.cau_hinh.loai_nha_o)]

    def _bo_thieu_bat_buoc(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo dong thieu mot trong cac cot bat buoc."""
        return bang.dropna(subset=self.cau_hinh.cot_bat_buoc)

    def _loc_nguong_theo_loai(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Giu tin co gia va dien tich nam trong nguong cua loai nha."""
        if bang.empty:
            return bang
        loai = bang[self.cot["loai_nha"]]
        gia_min = loai.map(self.cau_hinh.gia_toi_thieu)
        gia_max = loai.map(self.cau_hinh.gia_toi_da)
        dt_min = loai.map(self.cau_hinh.dien_tich_toi_thieu)
        dt_max = loai.map(self.cau_hinh.dien_tich_toi_da)
        gia, dien_tich = bang[self.cot["gia"]], bang[self.cot["dien_tich"]]
        dung_gia = (gia >= gia_min) & (gia <= gia_max)
        dung_dt = (dien_tich >= dt_min) & (dien_tich <= dt_max)
        return bang[dung_gia & dung_dt]

    def _khoa_nhan_dien(self, bang: pd.DataFrame) -> list[str]:
        """Cac cot dung de noi cac lan dang cua cung mot tin: ma_mo_ta va tieu de (neu con)."""
        return [c for c in ("ma_mo_ta", self.cot["tieu_de"]) if c in bang.columns]

    def _bo_tin_dang_lai(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo tin dang lai: cung cot_trung va cung mo ta hoac cung tieu de; giu tin dang som nhat.

        Lam hai luot: bo theo (cot_trung + ma_mo_ta), roi bo theo (cot_trung + tieu de) tren
        phan con lai, chi xet tin co tieu de. so_lan_dang dem so lan dang cua tin duoc giu.
        Bang da lam sach (khong con tieu de va ma_mo_ta) thi giu nguyen.
        """
        if not self._khoa_nhan_dien(bang):
            return bang
        cot_trung = [c for c in self.cau_hinh.cot_trung if c in bang.columns]
        bang = bang.sort_values(self.cot["ngay"], kind="stable")
        bang["so_lan_dang"] = 1
        for cot in self._khoa_nhan_dien(bang):
            khoa = cot_trung + [cot]
            xet = bang[cot].notna()
            nhom = bang[xet].groupby(khoa, dropna=False)["so_lan_dang"]
            bang.loc[xet, "so_lan_dang"] = nhom.transform("sum")
            bang = bang[~(xet & bang.duplicated(subset=khoa, keep="first"))]
        return bang

    def _tao_ma_tin_ma_can(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Them ma_tin (so thu tu, duy nhat moi dong) va ma_can (uoc luong can nha).

        ma_can gom cac tin cung cot_trung tru gia va noi duoc voi nhau qua cung mo ta hoac cung
        tieu de (ke ca qua tin trung gian), nen mot can rao o nhieu muc gia co nhieu ma_tin nhung
        chung ma_can. Moi luot, moi nhom cung mo ta (roi cung tieu de) nhan ma nho nhat cua nhom;
        lap den khi ma khong doi, nen ket qua khong phu thuoc thu tu dong.
        Bang da lam sach (khong con tieu de va ma_mo_ta) thi giu nguyen.
        """
        cac_cot_noi = self._khoa_nhan_dien(bang)
        if not cac_cot_noi:
            return bang
        khoa_can = [c for c in self.cau_hinh.cot_trung
                    if c in bang.columns and c != self.cot["gia"]]
        # Danh so nhom mot lan (chi tin co gia tri o cot noi), de moi luot lap chi gom theo so nhom
        cac_nhom = []
        for cot in cac_cot_noi:
            xet = bang[cot].notna()
            cac_nhom.append((xet, bang[xet].groupby(khoa_can + [cot], dropna=False).ngroup()))
        ma_can = pd.Series(range(len(bang)), index=bang.index)
        while True:
            moi = ma_can.copy()
            for xet, nhom in cac_nhom:
                moi[xet] = moi[xet].groupby(nhom).transform("min")
            if moi.equals(ma_can):
                break
            ma_can = moi
        bang["ma_tin"] = range(len(bang))
        bang["ma_can"] = ma_can.rank(method="dense").astype("int64") - 1
        cot_ma = ["ma_tin", "ma_can"]
        return bang[cot_ma + [c for c in bang.columns if c not in cot_ma]]

    def _xu_ly_vuot_moc(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Gia tri vuot moc thuoc_tinh_toi_da cua tung loai nha thanh thieu, khong bo dong."""
        for loai, cac_moc in self.cau_hinh.thuoc_tinh_toi_da.items():
            la_loai = bang[self.cot["loai_nha"]] == loai
            for cot, moc in cac_moc.items():
                if cot in bang.columns:
                    vuot = la_loai & bang[cot].notna() & (bang[cot] > moc)
                    bang.loc[vuot, cot] = pd.NA
        return bang

    def _bo_cot_tieu_de(self, bang: pd.DataFrame) -> pd.DataFrame:
        """Bo cot tieu de va ma_mo_ta: chi dung de nhan ra tin dang lai."""
        return bang.drop(columns=self._khoa_nhan_dien(bang))

    # ----- Cac ham dem cho thong_ke -----

    def _dem_gia_thieu(self, truoc: pd.DataFrame) -> int:
        """Dem o gia ghi gia tri thieu tra hinh (vi du 0)."""
        gia = self._sang_so(truoc[self.cot["gia"]])
        la_thieu = gia.isin(self.cau_hinh.gia_tri_thieu_gia)
        return int((truoc[self.cot["gia"]].notna() & la_thieu).sum())

    def _dem_chuoi_rong(self, truoc: pd.DataFrame) -> int:
        """Dem o chu rong hoac chi chua khoang trang."""
        tong = 0
        for vai_tro in ("tieu_de", "mo_ta", "duong", "du_an"):
            cot = self.cot[vai_tro]
            if cot in truoc.columns and pd.api.types.is_string_dtype(truoc[cot]):
                # fullmatch tra ve True/False tung o, khong tao ban sao chuoi da cat khoang trang
                tong += int(truoc[cot].str.fullmatch(r"\s*").eq(True).sum())
        return tong

    def _dem_vuot_moc(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> int:
        """Dem o bi doi thanh thieu vi vuot moc, tren cac dong con lai trong sau."""
        tong = 0
        cac_cot = {cot for cac_moc in self.cau_hinh.thuoc_tinh_toi_da.values() for cot in cac_moc}
        goc = truoc[[c for c in truoc.columns if c in cac_cot]].loc[sau.index]
        for loai, cac_moc in self.cau_hinh.thuoc_tinh_toi_da.items():
            la_loai = sau[self.cot["loai_nha"]] == loai
            for cot, moc in cac_moc.items():
                if cot in goc.columns:
                    tong += int((la_loai & (self._sang_so(goc[cot]) > moc)).sum())
        return tong

    def _dem_kieu_sai(self, truoc: pd.DataFrame) -> int:
        """Dem o co gia tri nhung khong doi duoc sang kieu dung (so, so nguyen, ngay)."""
        cac_cap = [(self.cot["gia"], self._sang_so), (self.cot["ngay"], self._sang_ngay)]
        cac_cap += [(self.cot[vt], self._sang_so) for vt in VT_SO_THUC]
        cac_cap += [(self.cot[vt], self._sang_so_dem) for vt in VT_SO_DEM]
        tong = 0
        for cot, doi_kieu in cac_cap:
            if cot in truoc.columns:
                tong += int((truoc[cot].notna() & doi_kieu(truoc[cot]).isna()).sum())
        return tong

    def _dem_danh_muc_doi(self, truoc: pd.DataFrame, sau: pd.DataFrame) -> int:
        """Dem o ten tinh va huong bi viet lai tren cac dong con lai trong sau."""
        cot_tinh = self.cot["tinh"]
        tong = int((truoc.loc[sau.index, cot_tinh] != sau[cot_tinh]).sum())
        for cot in (self.cot[vt] for vt in VT_HUONG):
            if cot in truoc.columns and cot in sau.columns:
                goc = truoc.loc[sau.index, cot].astype("string").fillna("")
                moi = sau[cot].astype("string").fillna("")
                tong += int((goc != moi).sum())
        return tong


class GhepNguon:
    """Lam sach bang thu nhap, bang tra tinh roi ghep ca hai vao bang tin rao da lam sach."""

    def __init__(self, cau_hinh: CauHinh, chuan_hoa_dia_danh: ChuanHoaDiaDanh) -> None:
        """Khoi tao bo ghep nguon.

        Tham so:
            cau_hinh: cau hinh doc tu cau_hinh.yaml.
            chuan_hoa_dia_danh: bo chuan hoa ten tinh, dung chung cach tao khoa voi lam_sach.
        """
        self.cau_hinh = cau_hinh
        self.chuan_hoa_dia_danh = chuan_hoa_dia_danh

    @property
    def cot_thu_nhap(self) -> str:
        """Ten cot thu nhap gan vao tin rao, vi du thu_nhap_2025_nghin_dong_thang.

        Tra ve:
            Ten cot thu nhap.
        """
        return self.cau_hinh.cot_thu_nhap

    def lam_sach_thu_nhap(self, thu_nhap: pd.DataFrame) -> pd.DataFrame:
        """Bo cac dong tong hop (ca nuoc, vung) va them khoa tinh cu.

        Tham so:
            thu_nhap: bang thu nhap do nap_du_lieu doc tu tep JSON-stat.

        Tra ve:
            Bang moi chi con dong cap tinh, them cot tinh_cu.
        """
        ket_qua = thu_nhap[~thu_nhap["ten_tinh"].isin(self.cau_hinh.dong_tong_hop)].copy()
        ket_qua["tinh_cu"] = self.chuan_hoa_dia_danh.chuan_hoa(ket_qua["ten_tinh"])
        logger.info("Bỏ dòng tổng hợp ở bảng thu nhập: vào %d, ra %d, loại %d",
                    len(thu_nhap), len(ket_qua), len(thu_nhap) - len(ket_qua))
        return ket_qua

    def lam_sach_bang_tra(self, bang_tra: pd.DataFrame, tinh_tho: pd.Series) -> pd.DataFrame:
        """Them ten hien thi cua tinh moi vao bang tra.

        Ten hien thi lay theo cach viet ten tinh trong tin rao tho, vi du khoa "hanoi" -> "Hà Nội".

        Tham so:
            bang_tra: bang tra hai cot khoa_tinh_cu, khoa_tinh_moi.
            tinh_tho: cot ten tinh cua bang tin rao tho (chua chuan hoa).

        Tra ve:
            Bang moi them cot tinh_moi.

        Ngoai le:
            KhoaKhongKhopError: khi mot khoa tinh cu xuat hien hon mot lan.
        """
        trung = bang_tra["khoa_tinh_cu"].duplicated(keep=False)
        if trung.any():
            raise KhoaKhongKhopError(
                "Bảng tra trùng khóa tỉnh cũ: "
                + ", ".join(sorted(bang_tra.loc[trung, "khoa_tinh_cu"].unique()))
            )
        ten_goc = pd.Series(tinh_tho.dropna().unique())
        khoa = self.chuan_hoa_dia_danh.chuan_hoa(ten_goc)
        ten_hien_thi = dict(zip(khoa, ten_goc))
        ket_qua = bang_tra.copy()
        ket_qua["tinh_moi"] = ket_qua["khoa_tinh_moi"].map(ten_hien_thi)
        return ket_qua

    def ghep(
        self,
        sach: pd.DataFrame,
        thu_nhap_sach: pd.DataFrame,
        bang_tra_sach: pd.DataFrame,
    ) -> pd.DataFrame:
        """Gan tinh moi, thu nhap nam_thu_nhap va don gia vao tung tin rao.

        Tham so:
            sach: bang tin rao da lam sach, cot tinh (ten_cot["tinh"]) la khoa tinh cu.
            thu_nhap_sach: bang lam_sach_thu_nhap tra ve.
            bang_tra_sach: bang lam_sach_bang_tra tra ve.

        Tra ve:
            Bang moi them cot tinh_moi, cot_thu_nhap va don_gia (trieu dong/m2);
            cac tin khong ghep duoc bi bo.

        Ngoai le:
            KhoaKhongKhopError: khi thu nhap trung tinh, hoac ti le tin khong ghep duoc
                vuot ti_le_khong_khop_toi_da.
        """
        thu_nhap_nam = thu_nhap_sach[thu_nhap_sach["nam"] == self.cau_hinh.nam_thu_nhap]
        if thu_nhap_nam["tinh_cu"].duplicated().any():
            raise KhoaKhongKhopError(
                f"Bảng thu nhập năm {self.cau_hinh.nam_thu_nhap} có tỉnh lặp lại"
            )
        thu_nhap_theo_tinh = thu_nhap_nam.set_index("tinh_cu")["thu_nhap_nghin_dong"]
        tinh_moi_theo_tinh = bang_tra_sach.set_index("khoa_tinh_cu")["tinh_moi"]
        cot = self.cau_hinh.ten_cot

        ket_qua = sach.copy()
        ket_qua["tinh_moi"] = ket_qua[cot["tinh"]].map(tinh_moi_theo_tinh)
        ket_qua[self.cot_thu_nhap] = ket_qua[cot["tinh"]].map(thu_nhap_theo_tinh)
        ket_qua["don_gia"] = ket_qua[cot["gia"]] / ket_qua[cot["dien_tich"]] / 1_000_000

        khong_khop = ket_qua["tinh_moi"].isna() | ket_qua[self.cot_thu_nhap].isna()
        so_khong_khop = int(khong_khop.sum())
        if so_khong_khop > 0:
            cac_tinh = sorted(ket_qua.loc[khong_khop, cot["tinh"]].unique())
            ti_le = so_khong_khop / len(ket_qua)
            if ti_le > self.cau_hinh.ti_le_khong_khop_toi_da:
                raise KhoaKhongKhopError(
                    f"{so_khong_khop} tin ({ti_le:.2%}) không ghép được tỉnh mới hoặc thu nhập, "
                    f"vượt ngưỡng {self.cau_hinh.ti_le_khong_khop_toi_da:.2%}; "
                    f"các tỉnh: {', '.join(cac_tinh)}"
                )
            logger.info("Bỏ tin không ghép được ở các tỉnh: %s", ", ".join(cac_tinh))
        ket_qua = ket_qua[~khong_khop]
        logger.info("Ghép tỉnh mới và thu nhập: vào %d, ra %d, loại %d",
                    len(sach), len(ket_qua), so_khong_khop)
        return ket_qua


def _tao_bo_lam_sach(cau_hinh: CauHinh) -> LamSachTinRao:
    """Tao doi tuong LamSachTinRao tu cau hinh."""
    return LamSachTinRao(
        cau_hinh=cau_hinh,
        chuan_hoa_dia_danh=ChuanHoaDiaDanh(
            bi_danh=cau_hinh.bi_danh_tinh,
            tien_to=cau_hinh.tien_to_tinh,
        ),
        chuan_hoa_huong=ChuanHoaHuong(huong_ghep=cau_hinh.huong_ghep),
    )


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang tin rao theo cau_hinh.yaml.

    Tham so:
        df: bang tin rao tho; khong bi sua, goi hai lan cho cung ket qua.

    Tra ve:
        Bang moi da lam sach.

    Ngoai le:
        BangRongError: khi df khong co dong nao.
        ThieuCotError: khi df thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc toan gia tri thieu.
    """
    return _tao_bo_lam_sach(CauHinh.tu_tep()).lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Thong ke so o, so dong da xu ly khi lam sach.

    Tham so:
        truoc: bang tho da dua vao lam_sach.
        sau: bang lam_sach(truoc) tra ve.

    Tra ve:
        Tu dien dung bon khoa "gia_tri_thieu", "ban_ghi_trung", "kieu_sai",
        "danh_muc_chuan_hoa", moi khoa la mot so nguyen.

    Ngoai le:
        BangRongError: khi truoc khong co dong nao.
        ThieuCotError: khi truoc thieu cot bat buoc.
        CotToanThieuError: khi mot cot bat buoc cua truoc toan gia tri thieu.
    """
    return _tao_bo_lam_sach(CauHinh.tu_tep()).thong_ke(truoc, sau)