"""Tra loi cau hoi phan tich: gia chenh bao nhieu lan, bao nhieu nam thu nhap, vi sao chenh.

Bon lop, moi lop mot viec:
    PhanTichGiaNha: chuan bi du lieu, gia va so nam thu nhap theo 34 tinh moi va 63 tinh cu.
    CanNhaChuan: quy moi tin ve cung mot can bang hoi quy, roi moi so gia giua cac tinh.
    GiaiThichChenhLech: tuong quan voi thu nhap, phan ra chenh lech, chenh giua cac quan.
    DienBienThang: thu hang tinh co on dinh khong, chi so gia/m2 theo thang.

Cac phuong thuc co @cache chi tinh mot lan; bang tra ve chi de doc, khong sua.
"""

from __future__ import annotations

import logging
from functools import cache, cached_property

import numpy as np
import pandas as pd
from scipy import linalg, sparse

from .cau_hinh import CauHinh
from .lam_sach import ChuanHoaDiaDanh
from .lop_co_so import BangRongError, ThieuCotError

logger = logging.getLogger(__name__)

# Doi don vi: thu nhap trong du lieu la nghin dong/thang
DONG_MOI_NGHIN = 1000
THANG_MOI_NAM = 12
TY = 1e9

# Ten cot do GhepNguon (lam_sach.py) them vao bang sach
COT_TINH_MOI = "tinh_moi"
COT_DON_GIA = "don_gia"

NHA, CAN_HO = "Nhà", "Căn hộ chung cư"
COT_THU_NHAP = "log_tn_cu"
THIEU, KHAC = "(thiếu)", "(khác)"


def _ty_so(s: pd.Series) -> float:
    """Ti so gia tri lon nhat tren nho nhat."""
    return float(s.max() / s.min())


def _ty_le_phuong_sai(y: pd.Series, nhom: pd.Series) -> float:
    """Ti le phuong sai cua y giai thich boi trung binh theo nhom (eta binh phuong)."""
    return float(y.groupby(nhom).transform("mean").var() / y.var())


def _trung_vi_ci(x: pd.Series, z: float = 1.96) -> tuple[float, float, float]:
    """Trung vi va khoang tin cay 95% theo thong ke thu tu (khong can bootstrap)."""
    x = np.sort(x.to_numpy())
    n = len(x)
    thap = int(max(0, np.floor(n / 2 - z * np.sqrt(n) / 2)))
    cao = int(min(n - 1, np.ceil(n / 2 + z * np.sqrt(n) / 2)))
    return float(np.median(x)), float(x[thap]), float(x[cao])


class PhanTichGiaNha:
    """Gia va so nam thu nhap theo tinh, tu bang tin rao da ghep tinh moi va thu nhap.

    Doi tuong giu ba lop con: can_chuan, giai_thich, dien_bien; cac lop nay chi tinh
    khi duoc goi toi.
    """

    def __init__(
        self,
        cau_hinh: CauHinh,
        df: pd.DataFrame,
        ten_tinh_cu: pd.Series | None = None,
    ) -> None:
        """Kiem tra va chuan bi du lieu.

        Tham so:
            cau_hinh: cau hinh doc tu cau_hinh.yaml.
            df: bang tin rao da lam sach va ghep nguon; khong bi sua.
            ten_tinh_cu: ten co dau cua tinh cu de ghi tren bang va hinh, chi so la khoa
                tinh cu (vi du "hanoi" -> "Hà Nội"); bo trong thi dung khoa.

        Ngoai le:
            BangRongError: khi df khong co dong nao.
            ThieuCotError: khi df thieu cot can cho phan tich.
        """
        self.cau_hinh = cau_hinh
        self.tham_so = cau_hinh.phan_tich
        self.cot = cau_hinh.ten_cot
        self._kiem_tra(df)
        self.df_goc = df
        self.ten_tinh_cu = ten_tinh_cu
        self.du_lieu = self._chuan_bi(df)
        self.can_chuan = CanNhaChuan(self)
        self.giai_thich = GiaiThichChenhLech(self)
        self.dien_bien = DienBienThang(self)

    # ----- Chuan bi -----

    def _kiem_tra(self, df: pd.DataFrame) -> None:
        """Bao loi khi bang rong hoac thieu cot."""
        cot_can = [self.cot[v] for v in ("tinh", "loai_nha", "gia", "dien_tich", "ngay")]
        cot_can += [COT_TINH_MOI, COT_DON_GIA, self.cau_hinh.cot_thu_nhap]
        thieu = [c for c in cot_can if c not in df.columns]
        if thieu:
            raise ThieuCotError("Bảng phân tích thiếu cột: " + ", ".join(thieu))
        if df.empty:
            raise BangRongError("Bảng phân tích không có dòng nào")

    def _chuan_bi(self, df: pd.DataFrame) -> pd.DataFrame:
        """Bang gon voi ten cot co dinh; tinh, loai doi sang category de nhom nhanh."""
        c = self.cot
        d = pd.DataFrame(
            {
                "tinh_cu": df[c["tinh"]].astype(str).astype("category"),
                "tinh_moi": df[COT_TINH_MOI].astype(str).astype("category"),
                "loai_nha": df[c["loai_nha"]].astype(str).astype("category"),
                "gia": df[c["gia"]].astype("float64"),
                "dien_tich": df[c["dien_tich"]].astype("float64"),
                "don_gia": df[COT_DON_GIA].astype("float64"),
                "ngay": df[c["ngay"]],
                "thang": df[c["ngay"]].dt.strftime("%Y-%m"),
                # thu nhap nam (dong) cua tinh cu noi co can nha
                "thu_nhap_nam": df[self.cau_hinh.cot_thu_nhap].astype("float64")
                * DONG_MOI_NGHIN
                * THANG_MOI_NAM,
            },
            index=df.index,
        )
        # Cac cot chi can cho can chuan va chi so theo quan; bang khong co thi de trong
        for vai_tro in ("so_tang", "mat_tien", "so_phong_ngu"):
            cot = c[vai_tro]
            d[vai_tro] = df[cot].astype("float64") if cot in df.columns else np.nan
        trong = pd.Series(pd.NA, index=df.index, dtype="string")
        for cot in ("quan_huyen", c["duong"], c["du_an"]):
            d[cot] = df[cot] if cot in df.columns else trong
        if "ma_can" in df.columns:
            d["ma_can"] = df["ma_can"]
        return d

    @cached_property
    def tinh_cu(self) -> pd.DataFrame:
        """Moi tinh cu mot dong: ten hien thi, tinh moi chua no, thu nhap nam.

        Tra ve:
            Bang tinh cu, moi tinh mot dong.
        """
        bang = self.du_lieu.groupby("tinh_cu", observed=True).agg(
            tinh_moi=("tinh_moi", "first"), thu_nhap_nam=("thu_nhap_nam", "first")
        )
        bang.index = bang.index.astype(str)
        bang["tinh_moi"] = bang["tinh_moi"].astype(str)
        bang["ten"] = bang.index
        if self.ten_tinh_cu is not None:
            ten = self.ten_tinh_cu.copy()
            ten.index = ten.index.astype(str)
            bang["ten"] = ten.reindex(bang.index).fillna(bang["ten"])
        bang["so_tinh_cu_cua_tinh_moi"] = bang.groupby("tinh_moi")["ten"].transform("size")
        return bang

    @cached_property
    def thu_nhap_moi(self) -> pd.Series:
        """Thu nhap nam cua tinh moi: trung binh gian don cac tinh cu (uoc tinh).

        Tra ve:
            Thu nhap nam theo tinh moi.
        """
        return self.tinh_cu.groupby("tinh_moi")["thu_nhap_nam"].mean()

    # ----- Tong hop -----

    @staticmethod
    def _thong_ke(g) -> pd.DataFrame:
        """So tin, trung vi va tu phan vi gia, trung vi gia/m2 va dien tich cua tung nhom."""
        return pd.DataFrame(
            {
                "so_tin": g.size(),
                "gia_trung_vi": g["gia"].median(),
                "gia_p25": g["gia"].quantile(0.25),
                "gia_p75": g["gia"].quantile(0.75),
                "don_gia_trung_vi": g["don_gia"].median(),
                "dien_tich_trung_vi": g["dien_tich"].median(),
            }
        )

    def tong_hop(self, theo: list[str]) -> pd.DataFrame:
        """Tong hop so lieu theo cac cot duoc chi dinh.

        Tham so:
            theo: danh sach ten cot cua bang dau vao dung de nhom.

        Tra ve:
            Bang moi, moi dong la mot nhom: so_tin, gia_trung_vi, gia_p25, gia_p75,
            don_gia_trung_vi, dien_tich_trung_vi, thu_nhap_nam, so_nam_thu_nhap.
            Thu nhap cua nhom la trung binh gian don thu nhap cac tinh cu trong nhom.

        Ngoai le:
            ThieuCotError: khi mot ten cot trong `theo` khong co trong bang.
        """
        thieu = [c for c in theo if c not in self.df_goc.columns]
        if thieu:
            raise ThieuCotError("Không có cột để nhóm: " + ", ".join(thieu))
        khoa = [self.df_goc[c].astype(str).rename(c) for c in theo]
        d = self.du_lieu
        bang = self._thong_ke(d.groupby(khoa, observed=True))
        tn = d.groupby(khoa + [d["tinh_cu"]], observed=True)["thu_nhap_nam"].first()
        bang["thu_nhap_nam"] = tn.groupby(level=list(range(len(theo)))).mean()
        bang["so_nam_thu_nhap"] = bang["gia_trung_vi"] / bang["thu_nhap_nam"]
        return bang.reset_index()

    def _bang_don_vi(self, cap: str, them: pd.DataFrame) -> pd.DataFrame:
        """Bang theo tinh cu hoac tinh moi: thong ke gia, so nam thu nhap, co du tin, thu hang.

        Tham so:
            cap: "tinh_cu" hoac "tinh_moi".
            them: cac cot rieng cua don vi (co thu_nhap_nam), chi so la khoa tinh.
        """
        bang = self._thong_ke(self.du_lieu.groupby(cap, observed=True))
        bang.index = bang.index.astype(str)
        bang = bang.join(them)
        bang["so_nam_thu_nhap"] = bang["gia_trung_vi"] / bang["thu_nhap_nam"]
        bang["du_tin"] = bang["so_tin"] >= self.cau_hinh.so_tin_toi_thieu
        for cot, hang in (("gia_trung_vi", "hang_gia"), ("so_nam_thu_nhap", "hang_so_nam")):
            bang[hang] = bang[cot].rank(ascending=False, method="min").astype(int)
        return bang

    @cached_property
    def bang_63(self) -> pd.DataFrame:
        """Gia va so nam thu nhap theo 63 tinh cu.

        Tra ve:
            Bang moi, moi dong la mot tinh cu.
        """
        return self._bang_don_vi("tinh_cu", self.tinh_cu[["ten", "tinh_moi", "thu_nhap_nam"]])

    @cached_property
    def bang_34(self) -> pd.DataFrame:
        """Gia va so nam thu nhap theo 34 tinh moi.

        Tra ve:
            Bang moi, moi dong la mot tinh moi.
        """
        so_tinh_cu = self.tinh_cu.groupby("tinh_moi").size()
        them = pd.DataFrame({"so_tinh_cu": so_tinh_cu, "thu_nhap_nam": self.thu_nhap_moi})
        return self._bang_don_vi("tinh_moi", them)

    # ----- Doi chieu hai dia gioi -----

    @cache
    def chenh_lech(self) -> pd.DataFrame:
        """Ti so cao nhat / thap nhat va CV cua gia trung vi theo 63 tinh cu va 34 tinh moi.

        Tra ve:
            Bang moi, moi dong mot cap (nguong so tin, dia gioi); nguong 0 la lay moi tinh.
        """
        hai_bang = {"63 tỉnh cũ": self.bang_63.set_index("ten"), "34 tỉnh mới": self.bang_34}
        dong = []
        for n_min in (0, self.cau_hinh.so_tin_toi_thieu):
            for dia_gioi, bang in hai_bang.items():
                gia = bang.loc[bang["so_tin"] >= n_min, "gia_trung_vi"]
                if gia.empty:
                    continue
                dong.append(
                    {
                        "nguong_tin": n_min,
                        "dia_gioi": dia_gioi,
                        "so_don_vi": len(gia),
                        "ty_so_max_min": _ty_so(gia),
                        "cv": float(gia.std() / gia.mean()),
                        "cao_nhat": gia.idxmax(),
                        "thap_nhat": gia.idxmin(),
                        "gia_tri_cao_nhat": gia.max(),
                        "gia_tri_thap_nhat": gia.min(),
                    }
                )
        return pd.DataFrame(dong)

    @cache
    def doi_chieu_tinh_cu(self) -> pd.DataFrame:
        """Moi tinh cu thuoc tinh moi gop tu nhieu tinh: so cua rieng no so voi so tinh moi.

        Tra ve:
            Bang moi, chi so la khoa tinh cu; D_gia_% = 100 x (gia moi - gia cu) / gia cu,
            lech_so_nam_% tinh tuong tu cho so nam thu nhap.
        """
        tc = self.tinh_cu
        cot = {"so_tin": "so_tin", "du_tin": "du_tin", "gia_trung_vi": "gia_cu"}
        bang = tc[["ten", "tinh_moi"]].join(self.bang_63[list(cot)].rename(columns=cot))
        bang["gia_moi"] = bang["tinh_moi"].map(self.bang_34["gia_trung_vi"])
        bang["D_gia_%"] = 100 * (bang["gia_moi"] - bang["gia_cu"]) / bang["gia_cu"]
        bang["thu_nhap_cu"] = tc["thu_nhap_nam"]
        bang["thu_nhap_moi"] = bang["tinh_moi"].map(self.thu_nhap_moi)
        bang["so_nam_rieng"] = bang["gia_cu"] / bang["thu_nhap_cu"]
        bang["so_nam_tinh_moi"] = bang["gia_moi"] / bang["thu_nhap_moi"]
        bang["lech_so_nam_%"] = (bang["so_nam_tinh_moi"] / bang["so_nam_rieng"] - 1) * 100
        return bang[tc["so_tinh_cu_cua_tinh_moi"] > 1].sort_values("lech_so_nam_%")

    # ----- Tong ket -----

    def cac_bang(self) -> dict[str, pd.DataFrame]:
        """Moi bang ket qua, de ghi ra ket_qua/bang.

        Tra ve:
            Tu dien ten bang -> bang; ten co so thu tu (b01 do chay.py ghi tu tong_hop).
            Cac bang can chuan (b09 tro di) chi co khi du tin de hoc mo hinh.
        """
        bang = {
            "b02_bang_34_tinh": self.bang_34,
            "b03_bang_63_tinh": self.bang_63,
            "b04_chenh_lech_63_34": self.chenh_lech(),
            "b05_doi_chieu_tinh_cu": self.doi_chieu_tinh_cu(),
            "b06_tuong_quan": self.giai_thich.tuong_quan(),
            "b07_on_dinh_theo_thang": self.dien_bien.on_dinh_theo_thang(),
            "b08_chi_so_gia_thang": self.dien_bien.chi_so_gia(),
        }
        cc = self.can_chuan
        if cc.du_du_lieu:
            mo_hinh = [cc.mo_hinh(NHA), cc.mo_hinh(CAN_HO)]
            hieu_nang = pd.DataFrame([m["hieu_nang"] for m in mo_hinh]).set_index("mo_hinh")
            he_so = pd.concat([m["he_so_bang"] for m in mo_hinh], ignore_index=True)
            phan_ra, phuong_sai = self.giai_thich.phan_ra()
            bang.update(
                {
                    "b09_mo_hinh_can_chuan": hieu_nang,
                    "b10_he_so_can_chuan": he_so,
                    "b11_nha_pho_chuan_34_tinh": cc.bang_tinh(NHA),
                    "b12_can_ho_chuan_34_tinh": cc.bang_tinh(CAN_HO),
                    "b13_phan_ra_so_voi_tinh_lon": phan_ra,
                    "b14_dong_gop_phuong_sai": phuong_sai,
                    "b15_gia_chuan_theo_quan": self.giai_thich.theo_quan(),
                }
            )
        return bang

    def tra_loi(self) -> dict[str, object]:
        """Cac con so tra loi cau hoi, ghi vao tom_tat.json khoa "ket_qua".

        Tra ve:
            Tu dien ten -> so hoac chuoi. Gia tinh bang dong, so nam bang nam thu nhap.

        Ngoai le:
            BangRongError: khi khong tinh moi nao du so_tin_toi_thieu tin.
        """
        b34 = self.bang_34[self.bang_34["du_tin"]]
        if b34.empty:
            raise BangRongError(
                f"Không tỉnh mới nào có từ {self.cau_hinh.so_tin_toi_thieu} tin trở lên"
            )
        chenh = self.chenh_lech()
        moi_tinh = chenh[chenh["nguong_tin"] == 0].set_index("dia_gioi")
        doi_chieu = self.doi_chieu_tinh_cu()
        lech = doi_chieu.loc[doi_chieu["du_tin"], "lech_so_nam_%"].abs()
        tq = self.giai_thich.tuong_quan().set_index("pham_vi")["spearman_gia"]
        spearman_thang = self.dien_bien.spearman_giua_thang()
        ty_so_thang = self.dien_bien.on_dinh_theo_thang()["ty_so_34_tinh"]
        chi_so = self.dien_bien.chi_so_gia().iloc[-1]
        gia, so_nam = b34["gia_trung_vi"], b34["so_nam_thu_nhap"]
        ket_qua = {
            "so_tinh_du_tin": len(b34),
            "tinh_gia_cao_nhat": gia.idxmax(),
            "gia_trung_vi_cao_nhat": gia.max(),
            "tinh_gia_thap_nhat": gia.idxmin(),
            "gia_trung_vi_thap_nhat": gia.min(),
            "ty_so_cao_tren_thap": _ty_so(gia),
            "ty_so_63_tinh_cu": moi_tinh.loc["63 tỉnh cũ", "ty_so_max_min"],
            "ty_so_34_tinh_moi": moi_tinh.loc["34 tỉnh mới", "ty_so_max_min"],
            "cv_63_tinh_cu": moi_tinh.loc["63 tỉnh cũ", "cv"],
            "cv_34_tinh_moi": moi_tinh.loc["34 tỉnh mới", "cv"],
            "tinh_so_nam_cao_nhat": so_nam.idxmax(),
            "so_nam_cao_nhat": so_nam.max(),
            "tinh_so_nam_thap_nhat": so_nam.idxmin(),
            "so_nam_thap_nhat": so_nam.min(),
            "so_nam_trung_vi": so_nam.median(),
            "so_tinh_cu_lech_so_nam_qua_nguong": (lech > 100 * self.tham_so["nguong_lech"]).sum(),
            "so_tinh_cu_du_tin_bi_gop": len(lech),
            "spearman_thu_nhap_gia_34_tinh_moi": tq["34 tỉnh mới đủ tin"],
            "spearman_thu_nhap_gia_63_tinh_cu": tq["63 tỉnh cũ đủ tin"],
            "spearman_thu_hang_hai_thang_thap_nhat": spearman_thang.min().min(),
            "ty_so_34_tinh_thap_nhat_theo_thang": ty_so_thang.min(),
            "ty_so_34_tinh_cao_nhat_theo_thang": ty_so_thang.max(),
            "chi_so_gia_m2_trung_vi_chung_thang_cuoi": chi_so["trung_vi_chung"],
            "chi_so_gia_m2_co_dinh_quan_loai_thang_cuoi": chi_so["co_dinh_quan_x_loai"],
        }
        if self.can_chuan.du_du_lieu:
            ket_qua.update(self.can_chuan.tra_loi())
            ket_qua.update(self.giai_thich.tra_loi())
        # Doi so numpy sang so Python va lam tron cho de doc
        for khoa, v in ket_qua.items():
            if isinstance(v, np.integer):
                ket_qua[khoa] = int(v)
            elif isinstance(v, (float, np.floating)):
                ket_qua[khoa] = round(float(v), 4)
        return ket_qua


class _MaTran:
    """Ma tran bien cua mot mo hinh: hoc cach ma hoa tren tap huan luyen roi ap len tap khac.

    Bien so: dien trung vi tap huan luyen, them co thieu neu co o thieu.
    Bien phan loai: mot-nong cac muc co >= min_muc tin; muc it tin gop vao "(khác)",
    o thieu la "(thiếu)"; muc nhieu tin nhat lam muc tham chieu.
    """

    def __init__(self, cot_so: list[str], cot_phan_loai: str | None, min_muc: int) -> None:
        self.cot_so = cot_so
        self.cot_phan_loai = cot_phan_loai
        self.min_muc = min_muc

    def _nhan(self, d: pd.DataFrame) -> pd.Series:
        """Nhan muc cua bien phan loai sau khi gop muc it tin."""
        s = d[self.cot_phan_loai]
        return s.astype(object).where(s.isin(self.giu), KHAC).where(s.notna(), THIEU)

    def hoc(self, d: pd.DataFrame) -> _MaTran:
        """Ghi lai trung vi, cot co o thieu va cac muc cua tap huan luyen.

        Tham so:
            d: bang tin da them bien cho mo hinh.

        Tra ve:
            Chinh doi tuong nay, sau khi da ghi lai.
        """
        self.so = []  # (cot, trung vi, co them co thieu)
        self.ten_so = []
        for cot in self.cot_so:
            if d[cot].notna().any():
                co_thieu = bool(d[cot].isna().any())
                self.so.append((cot, float(d[cot].median()), co_thieu))
                self.ten_so += [cot, f"thieu_{cot}"] if co_thieu else [cot]
        self.muc = []
        if self.cot_phan_loai:
            dem = d[self.cot_phan_loai].value_counts()
            self.giu = set(dem.index[dem >= self.min_muc])
            self.muc = list(self._nhan(d).value_counts().index[1:])  # muc dau la tham chieu
        return self

    def bien_so(self, d: pd.DataFrame) -> np.ndarray:
        """Phan bien so (ke ca co thieu) cua ma tran, khong co hang so.

        Tham so:
            d: bang tin da them bien cho mo hinh.

        Tra ve:
            Mang hai chieu, moi dong la mot tin.
        """
        cot = []
        for ten, trung_vi, co_thieu in self.so:
            cot.append(d[ten].fillna(trung_vi).to_numpy(dtype=float))
            if co_thieu:
                cot.append(d[ten].isna().to_numpy(dtype=float))
        return np.column_stack(cot)

    def ma_tran(self, d: pd.DataFrame) -> sparse.csr_matrix:
        """Ma tran day du: hang so, bien so, mot-nong (neu co).

        Tham so:
            d: bang tin da them bien cho mo hinh.

        Tra ve:
            Ma tran thua, moi dong la mot tin.
        """
        khoi = [sparse.csr_matrix(np.ones((len(d), 1))), sparse.csr_matrix(self.bien_so(d))]
        if self.muc:
            # muc tham chieu va muc chua gap khi hoc co ma -1: khong bat cot nao
            ma = pd.Categorical(self._nhan(d), categories=self.muc).codes
            dong = np.flatnonzero(ma >= 0)
            o = (np.ones(len(dong)), (dong, ma[dong]))
            khoi.append(sparse.csr_matrix(o, shape=(len(d), len(self.muc))))
        return sparse.hstack(khoi).tocsr()


def _giai(x: sparse.csr_matrix, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """He so binh phuong nho nhat co trong so, giai bang phuong trinh chuan."""
    xw = x.multiply(w[:, None]).tocsr()
    a = (x.T @ xw).toarray()
    a += np.eye(len(a)) * 1e-9 * np.trace(a) / len(a)  # on dinh khi co cot gan hang so
    return linalg.solve(a, xw.T @ y, assume_a="pos")


class CanNhaChuan:
    """Gia can nha chuan va so nam thu nhap theo 34 tinh moi.

    Moi tin duoc quy ve cung mot can bang he so dac diem nha cua mo hinh hoi quy log(gia),
    giu nguyen vi tri that cua tin; roi moi lay trung vi theo tinh va chia thu nhap.
    Hai mo hinh ca nuoc, hoc tren tap loc (moi can mot tin, bo tin nghi nhap sai):
        Nha: OLS, bien dac diem + log thu nhap tinh cu.
        Can ho: WLS, them mot-nong du an; tin co du an co trong so cao hon.
    """

    # Bien dac diem can nha cua mo hinh tung loai
    BIEN = {
        NHA: ["log_dien_tich", "so_tang_c", "log_mat_tien", "so_phong_ngu_c", "co_du_an"],
        CAN_HO: ["log_dien_tich", "so_phong_ngu_c"],
    }

    def __init__(self, phan_tich: PhanTichGiaNha) -> None:
        """Khoi tao.

        Tham so:
            phan_tich: doi tuong PhanTichGiaNha da chuan bi du lieu.
        """
        self.pt = phan_tich
        self.ts = phan_tich.tham_so["can_chuan"]

    # ----- Can chuan -----

    @property
    def dt_chuan(self) -> float:
        """Dien tich san can chuan cho mot ho: m2/nguoi x nguoi/ho.

        Tra ve:
            Dien tich san, m2.
        """
        return round(self.ts["dt_o_nguoi"] * self.ts["nguoi_mot_ho"], 1)

    @cached_property
    def can(self) -> dict[str, dict[str, float]]:
        """Dac diem can chuan cua tung loai.

        Nha pho: dien tich trong tin la dien tich dat nen chia dien tich san cho so tang;
        mat tien lay trung vi cua nha pho co dien tich dat lech duoi 15%.

        Tra ve:
            Tu dien loai nha -> dac diem cua can chuan.
        """
        so_tang, so_phong_ngu = self.ts["so_tang"], self.ts["so_phong_ngu"]
        dt_dat = round(self.dt_chuan / so_tang, 1)
        nha = self.tap_loc[self.tap_loc["loai_nha"] == NHA]
        gan = nha["dien_tich"].between(dt_dat * 0.85, dt_dat * 1.15)
        return {
            NHA: {
                "dien_tich": dt_dat,
                "so_tang": so_tang,
                "mat_tien": round(float(nha.loc[gan, "mat_tien"].median()), 1),
                "so_phong_ngu": so_phong_ngu,
            },
            CAN_HO: {"dien_tich": self.dt_chuan, "so_phong_ngu": so_phong_ngu},
        }

    def mo_ta_can(self, loai: str) -> str:
        """Mot dong mo ta can chuan, de ghi tren bang va hinh.

        Tham so:
            loai: loai nha can mo ta.

        Tra ve:
            Chuoi mo ta can chuan.
        """
        c = self.can[loai]
        if loai == NHA:
            chu = (
                f"nhà phố {c['so_tang']} tầng, đất {c['dien_tich']:g} m² "
                f"(sàn ≈ {self.dt_chuan:g} m²), mặt tiền {c['mat_tien']:g} m, "
                f"{c['so_phong_ngu']} phòng ngủ"
            )
        else:
            chu = f"căn hộ {c['dien_tich']:g} m² sàn, {c['so_phong_ngu']} phòng ngủ"
        return chu.replace(".", ",")  # dau phay thap phan

    # ----- Du lieu cho mo hinh -----

    @cached_property
    def du_lieu(self) -> pd.DataFrame:
        """Moi can mot tin (tin moi nhat theo ma_can), them bien cho mo hinh.

        Tra ve:
            Bang moi, moi dong la mot can.
        """
        gioi_han = self.ts["gioi_han"]
        d = self.pt.du_lieu
        if "ma_can" in d.columns:
            d = d.sort_values("ngay", kind="stable").drop_duplicates("ma_can", keep="last")
        d = d.drop(columns=["ngay", "thang"]).reset_index(drop=True)
        for cot in ("tinh_cu", "tinh_moi", "loai_nha"):
            d[cot] = d[cot].astype(str)
        la_can_ho = d["loai_nha"] == CAN_HO
        d["log_gia"] = np.log(d["gia"])
        d["log_dien_tich"] = np.log(d["dien_tich"])
        d[COT_THU_NHAP] = np.log(d["thu_nhap_nam"])
        # Can ho thieu so tang, mat tien gan het nen khong dung hai bien nay cho can ho
        d["so_tang_c"] = d["so_tang"].clip(upper=gioi_han["so_tang"]).where(~la_can_ho)
        mat_tien = d["mat_tien"].clip(upper=gioi_han["mat_tien"])
        d["log_mat_tien"] = np.log(mat_tien).where(~la_can_ho)
        d["so_phong_ngu_c"] = d["so_phong_ngu"].clip(upper=gioi_han["so_phong_ngu"])
        d["co_du_an"] = (d["du_an"].notna() & ~la_can_ho).astype(float)
        d["quan"] = d["tinh_cu"] + "|" + d["quan_huyen"].astype(object).fillna(THIEU).astype(str)
        ngau_nhien = np.random.default_rng(self.pt.cau_hinh.seed).random(len(d))
        d["la_test"] = ngau_nhien < self.ts["ty_le_kiem_tra"]
        d["nghi_loi"] = self.co_nghi_loi(d)
        logger.info("Căn chuẩn: %d tin sau khi giữ mỗi căn một tin, %d tin nghi nhập sai",
                    len(d), int(d["nghi_loi"].sum()))
        return d

    def co_nghi_loi(self, d: pd.DataFrame) -> pd.Series:
        """Co tin nghi nhap sai: thoa ca ba dieu kien.

        1. don gia > k x trung vi cung quan x loai (quan it tin thi dung tinh x loai);
        2. khong co >= nhom_min tin cung du an (hoac cung duong trong quan) voi don gia
           trong nhom_k lan trung vi cua nhom do;
        3. nam trong phan dat nhat (phan_vi_tren) cua quan x loai.

        Tham so:
            d: bang co tinh_cu, quan (khoa tinh cu|quan), loai_nha, du_an, duong, don_gia.

        Tra ve:
            Chuoi True/False cung chi so voi d.
        """
        ts = self.ts["nghi_loi"]
        don_gia = d["don_gia"]
        theo_quan = don_gia.groupby([d["quan"], d["loai_nha"]])
        theo_tinh = don_gia.groupby([d["tinh_cu"], d["loai_nha"]])
        du_quan = theo_quan.transform("size") >= ts["quan_min"]
        trung_vi = theo_quan.transform("median").where(du_quan, theo_tinh.transform("median"))
        dinh = theo_quan.transform("quantile", ts["phan_vi_tren"]).where(
            du_quan, theo_tinh.transform("quantile", ts["phan_vi_tren"])
        )
        # Nhom de doi chieu: cung du an, khong co du an thi cung duong trong quan
        cung_du_an = d["tinh_cu"] + "|DA|" + d["du_an"].astype(str)
        cung_duong = d["quan"] + "|D|" + d["duong"].astype(str) + "|" + d["loai_nha"]
        nhom = cung_du_an.where(d["du_an"].notna(), cung_duong.where(d["duong"].notna()))
        theo_nhom = don_gia.groupby(nhom)
        khop_nhom = (theo_nhom.transform("size") >= ts["nhom_min"]) & (
            don_gia / theo_nhom.transform("median") <= ts["nhom_k"]
        )
        return (don_gia / trung_vi > ts["k"]) & ~khop_nhom & (don_gia > dinh)

    @cached_property
    def tap_loc(self) -> pd.DataFrame:
        """Cac tin dung cho mo hinh: bo tin nghi nhap sai.

        Tra ve:
            Bang moi, khong con tin nghi nhap sai.
        """
        return self.du_lieu[~self.du_lieu["nghi_loi"]]

    @cached_property
    def du_du_lieu(self) -> bool:
        """Moi loai (nha, can ho) co du tin de hoc va cham mo hinh khong.

        Tra ve:
            True neu moi loai deu du tin.
        """
        for loai in (NHA, CAN_HO):
            la_test = self.tap_loc.loc[self.tap_loc["loai_nha"] == loai, "la_test"]
            if (~la_test).sum() < self.ts["so_tin_hoc_toi_thieu"] or la_test.sum() < 2:
                logger.info("Bỏ qua căn chuẩn: loại %s không đủ tin để học mô hình", loai)
                return False
        return True

    # ----- Mo hinh -----

    @cache
    def mo_hinh(self, loai: str) -> dict:
        """Mo hinh ca nuoc cua mot loai nha, hoc tren phan khong phai la_test cua tap loc.

        Nha: OLS. Can ho: them mot-nong du an va dung WLS; trong so tin co du an =
        phuong sai phan du nhom thieu du an / nhom co du an (tu ban OLS), gioi han [1, toi da].

        Tham so:
            loai: NHA hoac CAN_HO.

        Tra ve:
            Tu dien: ma_tran, he_so (ten bien -> he so), hieu_nang (R2, RMSE log,
            sai so % tren gia), he_so_bang (he so cac bien so, de ghi ra bang).
        """
        d = self.tap_loc[self.tap_loc["loai_nha"] == loai]
        tr, te = d[~d["la_test"]], d[d["la_test"]]
        cot_du_an = "du_an" if loai == CAN_HO else None
        mt = _MaTran(self.BIEN[loai] + [COT_THU_NHAP], cot_du_an, self.ts["min_tin_muc"]).hoc(tr)
        x_tr, x_te = mt.ma_tran(tr), mt.ma_tran(te)
        y_tr, y_te = tr["log_gia"].to_numpy(), te["log_gia"].to_numpy()
        b = _giai(x_tr, y_tr, np.ones(len(tr)))
        trong_so = 1.0
        co_du_an = tr["du_an"].notna().to_numpy()
        if loai == CAN_HO and co_du_an.any() and not co_du_an.all():
            du = y_tr - x_tr @ b
            ty_so = du[~co_du_an].var() / du[co_du_an].var()
            trong_so = float(np.clip(ty_so, 1, self.ts["trong_so_toi_da"]))
            b = _giai(x_tr, y_tr, np.where(co_du_an, trong_so, 1.0))
        du_tr, du_te = y_tr - x_tr @ b, y_te - x_te @ b
        smear = float(np.mean(np.exp(du_tr)))  # bu sai lech khi doi tu log ve gia
        ten = f"Cả nước – {loai}"
        hieu_nang = {
            "mo_hinh": ten,
            "uoc_luong": "WLS" if loai == CAN_HO else "OLS",
            "trong_so_tin_co_du_an": trong_so,
            "so_tin_train": len(tr),
            "so_tin_test": len(te),
            "so_cot": x_tr.shape[1],
            "R2_train": 1 - (du_tr**2).sum() / ((y_tr - y_tr.mean()) ** 2).sum(),
            "R2_test": 1 - (du_te**2).sum() / ((y_te - y_te.mean()) ** 2).sum(),
            "RMSE_log_test": float(np.sqrt((du_te**2).mean())),
            # |gia du doan / gia thuc - 1|
            "sai_so_pct_trung_vi_test": float(100 * np.median(np.abs(smear * np.exp(-du_te) - 1))),
        }
        he_so = dict(zip(mt.ten_so, b[1:]))  # b[0] la hang so, sau cac bien so la mot-nong
        he_so_bang = pd.DataFrame({"bien": list(he_so), "he_so": list(he_so.values())})
        he_so_bang.insert(0, "mo_hinh", ten)
        logger.info("Mô hình căn chuẩn %s: %d tin train, %d cột, R2 test %.3f",
                    loai, len(tr), x_tr.shape[1], hieu_nang["R2_test"])
        return {"ma_tran": mt, "he_so": he_so, "hieu_nang": hieu_nang, "he_so_bang": he_so_bang}

    @cache
    def quy_doi(self, loai: str) -> pd.DataFrame:
        """Tap loc cua mot loai, them cot log_gia_chuan: log gia da quy ve can chuan.

        log(gia chuan) = log(gia) - dac diem cua tin + dac diem cua can chuan, trong do
        "dac diem" la tong he so x bien (khong hang so, khong thu nhap, khong du an).

        Tham so:
            loai: loai nha can quy doi.

        Tra ve:
            Bang tin kem cot log_gia_chuan.
        """
        mo_hinh = self.mo_hinh(loai)
        mt, he_so = mo_hinh["ma_tran"], mo_hinh["he_so"]
        d = self.tap_loc[self.tap_loc["loai_nha"] == loai].copy()
        can = self.can[loai]
        bien_can = {
            "log_dien_tich": np.log(can["dien_tich"]),
            "so_phong_ngu_c": can["so_phong_ngu"],
        }
        if loai == NHA:
            bien_can["so_tang_c"] = can["so_tang"]
            bien_can["log_mat_tien"] = np.log(can["mat_tien"])
        ten = [t for t in mt.ten_so if t != COT_THU_NHAP]
        # bien khong co trong bien_can (co thieu, co du an) cua can chuan bang 0
        cua_can = sum(he_so[t] * bien_can.get(t, 0.0) for t in ten)
        chon = [mt.ten_so.index(t) for t in ten]
        cua_tin = mt.bien_so(d)[:, chon] @ np.array([he_so[t] for t in ten])
        d["log_gia_chuan"] = d["log_gia"] - cua_tin + cua_can
        return d

    # ----- Bang theo tinh -----

    @cache
    def bang_tinh(self, loai: str) -> pd.DataFrame:
        """Gia can chuan va so nam thu nhap theo tinh moi.

        Tham so:
            loai: NHA hoac CAN_HO.

        Tra ve:
            Bang moi, chi so la tinh moi, xep theo so nam can chuan giam dan; gia bang dong,
            *_ci_thap va *_ci_cao la khoang tin cay 95% cua trung vi (chi sai so chon mau).
        """
        dong = []
        for tinh, g in self.quy_doi(loai).groupby("tinh_moi"):
            trung_vi, thap, cao = _trung_vi_ci(g["log_gia_chuan"])
            dong.append(
                {
                    "tinh_moi": tinh,
                    "so_tin": len(g),
                    "gia_tho": g["gia"].median(),
                    "gia_chuan": np.exp(trung_vi),
                    "gia_chuan_ci_thap": np.exp(thap),
                    "gia_chuan_ci_cao": np.exp(cao),
                    "thu_nhap_nam": self.pt.thu_nhap_moi[tinh],
                }
            )
        b = pd.DataFrame(dong).set_index("tinh_moi")
        b["so_nam_tho"] = b["gia_tho"] / b["thu_nhap_nam"]
        b["so_nam_chuan"] = b["gia_chuan"] / b["thu_nhap_nam"]
        b["so_nam_ci_thap"] = b["gia_chuan_ci_thap"] / b["thu_nhap_nam"]
        b["so_nam_ci_cao"] = b["gia_chuan_ci_cao"] / b["thu_nhap_nam"]
        b["du_tin"] = b["so_tin"] >= self.ts["so_tin_toi_thieu"]
        return b.sort_values("so_nam_chuan", ascending=False)

    def tra_loi(self) -> dict[str, object]:
        """Cac con so chinh cua can chuan cho tom_tat.json (khoa bat dau bang can_chuan_).

        Tra ve:
            Tu dien khoa -> con so hoac chuoi.
        """
        kq: dict[str, object] = {
            "can_chuan_mo_ta_nha_pho": self.mo_ta_can(NHA),
            "can_chuan_mo_ta_can_ho": self.mo_ta_can(CAN_HO),
            "can_chuan_so_tin_nghi_nhap_sai": self.du_lieu["nghi_loi"].sum(),
            "can_chuan_r2_test_nha": self.mo_hinh(NHA)["hieu_nang"]["R2_test"],
            "can_chuan_r2_test_can_ho": self.mo_hinh(CAN_HO)["hieu_nang"]["R2_test"],
        }
        ca_34_tinh = self.bang_tinh(NHA)
        nha, can_ho = (b[b["du_tin"]] for b in (ca_34_tinh, self.bang_tinh(CAN_HO)))
        if not nha.empty:
            gia, so_nam = nha["gia_chuan"], nha["so_nam_chuan"]
            kq.update(
                {
                    "can_chuan_so_tinh_du_tin_nha_pho": len(nha),
                    "can_chuan_tinh_gia_cao_nhat": gia.idxmax(),
                    "can_chuan_gia_cao_nhat": gia.max(),
                    "can_chuan_tinh_gia_thap_nhat": gia.idxmin(),
                    "can_chuan_gia_thap_nhat": gia.min(),
                    "can_chuan_ty_so_gia_cao_tren_thap": _ty_so(gia),
                    "can_chuan_tinh_so_nam_cao_nhat": so_nam.idxmax(),
                    "can_chuan_so_nam_cao_nhat": so_nam.max(),
                    "can_chuan_tinh_so_nam_thap_nhat": so_nam.idxmin(),
                    "can_chuan_so_nam_thap_nhat": so_nam.min(),
                    "can_chuan_ty_so_so_nam_cao_tren_thap": _ty_so(so_nam),
                    "can_chuan_so_nam_trung_vi_34_tinh": ca_34_tinh["so_nam_chuan"].median(),
                }
            )
        if not can_ho.empty:
            kq["can_chuan_ty_so_gia_can_ho_cao_tren_thap"] = _ty_so(can_ho["gia_chuan"])
        return kq


class GiaiThichChenhLech:
    """Vi sao cac tinh chenh nhau: thu nhap, co cau tin rao, vi tri, chenh trong tinh."""

    def __init__(self, phan_tich: PhanTichGiaNha) -> None:
        """Khoi tao.

        Tham so:
            phan_tich: doi tuong PhanTichGiaNha da chuan bi du lieu.
        """
        self.pt = phan_tich

    @cache
    def tuong_quan(self) -> pd.DataFrame:
        """Tuong quan thu nhap - gia trung vi tho o 34 tinh moi va 63 tinh cu.

        Tra ve:
            Bang moi, moi dong mot pham vi: Spearman, Pearson tren log va do co gian log-log;
            cot *_gia cho gia toan can, *_don_gia cho gia/m2. Duoi 3 tinh thi de trong.
        """
        b34, b63 = self.pt.bang_34, self.pt.bang_63
        dong = []
        for pham_vi, bang in (
            ("34 tỉnh mới", b34),
            ("34 tỉnh mới đủ tin", b34[b34["du_tin"]]),
            ("63 tỉnh cũ đủ tin", b63[b63["du_tin"]]),
        ):
            hang = {"pham_vi": pham_vi, "so_tinh": len(bang)}
            x = bang["thu_nhap_nam"]
            for cot, hau_to in (("gia_trung_vi", "gia"), ("don_gia_trung_vi", "don_gia")):
                kq = [np.nan] * 3
                if len(bang) >= 3:
                    y = bang[cot]
                    do_co_gian = np.polyfit(np.log(x), np.log(y), 1)[0]
                    kq = [x.corr(y, method="spearman"), np.log(x).corr(np.log(y)), do_co_gian]
                for ten, gia_tri in zip(("spearman", "pearson_log", "do_co_gian"), kq):
                    hang[f"{ten}_{hau_to}"] = gia_tri
            dong.append(hang)
        return pd.DataFrame(dong)

    @cache
    def phan_ra(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Tach log gia tho nha pho thanh co cau tin rao + thu nhap + vi tri ngoai thu nhap.

        co_cau = log gia tho - log gia chuan; thu_nhap = he so thu nhap x log thu nhap;
        vi_tri_khac = phan con lai. Day la phan ra dai so, khong phai quan he nhan qua.

        Tra ve:
            Cap (chenh cua tung tinh so voi tinh lon dau tien trong cau hinh, duong = tinh lon
            dat hon; ti le dong gop vao phuong sai log gia tho giua cac tinh du tin).
            Hai bang rong neu tinh lon do khong du tin.
        """
        cc = self.pt.can_chuan
        p = cc.quy_doi(NHA).groupby("tinh_moi").agg(
            so_tin=("gia", "size"),
            log_tho=("log_gia", "median"),
            log_chuan=("log_gia_chuan", "median"),
            log_tn=(COT_THU_NHAP, "mean"),
        )
        p = p[p["so_tin"] >= cc.ts["so_tin_toi_thieu"]]
        tinh_lon = self.pt.tham_so["tinh_lon"][0]
        if tinh_lon not in p.index:
            return pd.DataFrame(), pd.DataFrame()
        p["co_cau"] = p["log_tho"] - p["log_chuan"]
        p["thu_nhap"] = cc.mo_hinh(NHA)["he_so"][COT_THU_NHAP] * p["log_tn"]
        p["vi_tri_khac"] = p["log_chuan"] - p["thu_nhap"]
        thanh_phan = ["co_cau", "thu_nhap", "vi_tri_khac"]
        cot = ["log_tho", *thanh_phan]
        chenh = (p.loc[tinh_lon, cot] - p[cot]).drop(tinh_lon).sort_values("log_tho")
        chenh.insert(0, "so_tin", p["so_tin"])
        # Dong gop = hiep phuong sai cua thanh phan voi tong; ba phan cong lai bang 100%
        hiep = p[thanh_phan].cov()
        phuong_sai = pd.DataFrame(
            {
                "phuong_sai_rieng": np.diag(hiep),
                "dong_gop_pct": 100 * hiep.sum(axis=1).to_numpy() / p["log_tho"].var(),
            },
            index=["cơ cấu tin rao", "thu nhập", "vị trí ngoài thu nhập"],
        )
        return chenh, phuong_sai.rename_axis("thanh_phan")

    @cache
    def theo_quan(self) -> pd.DataFrame:
        """Gia nha pho chuan theo quan/huyen co >= so_tin_quan tin.

        Tra ve:
            Bang moi: tinh_moi, quan (khoa tinh cu|quan), so_tin, gia_chuan (dong).
        """
        cc = self.pt.can_chuan
        g = cc.quy_doi(NHA).groupby(["tinh_moi", "quan"])["log_gia_chuan"]
        q = g.agg(so_tin="size", gia_chuan="median").reset_index()
        q["gia_chuan"] = np.exp(q["gia_chuan"])
        return q[q["so_tin"] >= cc.ts["so_tin_quan"]].reset_index(drop=True)

    @cache
    def ty_le_phuong_sai(self) -> dict[str, float]:
        """Ti le phuong sai log gia nha pho chuan giai thich boi tinh moi va boi quan/huyen.

        Tra ve:
            Tu dien cap dia gioi -> ti le phuong sai.
        """
        d = self.pt.can_chuan.quy_doi(NHA)
        return {
            "tinh": _ty_le_phuong_sai(d["log_gia_chuan"], d["tinh_moi"]),
            "quan": _ty_le_phuong_sai(d["log_gia_chuan"], d["quan"]),
        }

    def tra_loi(self) -> dict[str, object]:
        """Cac con so giai thich chenh lech gia nha pho chuan cho tom_tat.json.

        Tra ve:
            Tu dien khoa -> con so hoac chuoi.
        """
        kq: dict[str, object] = {}
        tinh_lon = self.pt.tham_so["tinh_lon"]
        b = self.pt.can_chuan.bang_tinh(NHA)
        b = np.log(b.loc[b["du_tin"], ["thu_nhap_nam", "gia_chuan"]])
        # Thu nhap giai thich bao nhieu chenh lech gia can chuan giua cac tinh
        for ten, sub in (("tat_ca", b), ("bo_tinh_lon", b.drop(tinh_lon, errors="ignore"))):
            if len(sub) >= 3:
                r = sub["thu_nhap_nam"].corr(sub["gia_chuan"])
                kq[f"can_chuan_r2_thu_nhap_cap_tinh_{ten}"] = r**2
        if len(b) >= 3:
            do_co_gian = np.polyfit(b["thu_nhap_nam"], b["gia_chuan"], 1)[0]
            kq["can_chuan_do_co_gian_gia_thu_nhap_cap_tinh_tat_ca"] = do_co_gian
        # Chenh ben trong tinh so voi chenh giua cac tinh
        for cap, ty_le in self.ty_le_phuong_sai().items():
            kq[f"can_chuan_ty_le_phuong_sai_theo_{cap}"] = ty_le
        q = self.theo_quan()
        for tinh in tinh_lon:
            gia = q.loc[q["tinh_moi"] == tinh, "gia_chuan"]
            if len(gia) > 1:
                khoa = ChuanHoaDiaDanh.khoa(tinh, tuple(self.pt.cau_hinh.tien_to_tinh))
                kq[f"can_chuan_quan_dat_tren_re_{khoa}"] = _ty_so(gia)
        return kq


class DienBienThang:
    """Theo thang: thu hang cac tinh co on dinh khong, gia/m2 tang hay giam."""

    def __init__(self, phan_tich: PhanTichGiaNha) -> None:
        """Khoi tao.

        Tham so:
            phan_tich: doi tuong PhanTichGiaNha da chuan bi du lieu.
        """
        self.pt = phan_tich

    @cache
    def trung_vi_thang(self, cap: str) -> pd.DataFrame:
        """Trung vi gia theo don vi x thang, chi giu don vi du so_tin_toi_thieu_thang moi thang.

        Tham so:
            cap: "tinh_cu" hoac "tinh_moi".

        Tra ve:
            Bang don vi x thang, o la gia trung vi.
        """
        g = self.pt.du_lieu.groupby([cap, "thang"], observed=True)["gia"]
        du_tin = g.size().unstack() >= self.pt.tham_so["so_tin_toi_thieu_thang"]
        m = g.median().unstack().where(du_tin).dropna()
        m.index = m.index.astype(str)
        return m

    def spearman_giua_thang(self) -> pd.DataFrame:
        """Ma tran Spearman thu hang gia trung vi cac tinh moi giua hai thang bat ky.

        Tra ve:
            Ma tran vuong thang x thang.
        """
        return self.trung_vi_thang("tinh_moi").corr(method="spearman")

    @cache
    def on_dinh_theo_thang(self) -> pd.DataFrame:
        """Ti so max/min (63 va 34), so nam trung vi va Spearman voi ca ky, theo thang.

        Thu nhap giu co dinh nam_thu_nhap, nen so nam theo thang chi phan anh bien dong gia.

        Tra ve:
            Bang moi, chi so la thang.
        """
        m34, m63 = self.trung_vi_thang("tinh_moi"), self.trung_vi_thang("tinh_cu")
        so_nam = m34.div(self.pt.thu_nhap_moi.reindex(m34.index), axis=0)
        ca_ky = self.pt.bang_34["gia_trung_vi"].reindex(m34.index)
        return pd.DataFrame(
            {
                "so_tinh_moi": len(m34),
                "so_tinh_cu": len(m63),
                "ty_so_34_tinh": m34.max() / m34.min(),
                "ty_so_63_tinh": m63.max() / m63.min(),
                "so_nam_trung_vi": so_nam.median(),
                "ty_so_so_nam_34": so_nam.max() / so_nam.min(),
                "spearman_voi_ca_ky": m34.apply(lambda s: s.corr(ca_ky, method="spearman")),
            }
        )

    @cache
    def chi_so_gia(self) -> pd.DataFrame:
        """Chi so gia/m2 theo thang (thang dau = 100), tinh theo hai cach.

        trung_vi_chung: trung vi moi tin trong thang; doi ca khi co cau tin rao doi.
        co_dinh_quan_x_loai: trung vi cua tung o quan x loai nha, chi lay o co tu
        so_tin_toi_thieu_loai tin o moi thang, roi lay trung binh nhan voi trong so co dinh
        la so tin ca ky cua o. Chi so nay chi doi khi gia trong cung quan, cung loai doi.

        Tra ve:
            Bang moi, chi so la thang; them so o va ti le tin (%) dung cho cach thu hai.
        """
        d = self.pt.du_lieu
        chung = d.groupby("thang")["don_gia"].median()
        khoa = ["tinh_cu", d["quan_huyen"].fillna(THIEU), "loai_nha", "thang"]
        o = d.groupby(khoa, observed=True)["don_gia"].agg(["median", "size"]).unstack("thang")
        o = o[(o["size"] >= self.pt.tham_so["so_tin_toi_thieu_loai"]).all(axis=1)]
        so_tin = o["size"].sum(axis=1)
        log_tb = np.log(o["median"]).mul(so_tin, axis=0).sum() / so_tin.sum()
        return pd.DataFrame(
            {
                "trung_vi_chung": chung / chung.iloc[0] * 100,
                "co_dinh_quan_x_loai": np.exp(log_tb - log_tb.iloc[0]) * 100,
                "so_o": len(o),
                "ty_le_tin_%": 100 * so_tin.sum() / len(d),
            }
        )


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tong hop so lieu theo cac cot duoc chi dinh.

    Tham so:
        df: bang du lieu da lam sach (da ghep tinh moi va thu nhap).
        theo: danh sach ten cot dung de nhom.

    Tra ve:
        Bang moi, moi dong la mot nhom, kem cac cot thong ke mo ta.

    Ngoai le:
        ThieuCotError: khi mot ten cot trong `theo` khong co trong df.
        BangRongError: khi df khong co dong nao.
    """
    return PhanTichGiaNha(CauHinh.tu_tep(), df).tong_hop(theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra loi cau hoi phan tich bang cac con so chinh.

    Tham so:
        df: bang du lieu da lam sach (da ghep tinh moi va thu nhap).

    Tra ve:
        Tu dien ten -> so hoac chuoi, ghi vao tom_tat.json khoa "ket_qua".

    Ngoai le:
        BangRongError: khi df rong hoac khong tinh moi nao du so tin toi thieu.
        ThieuCotError: khi df thieu cot can cho phan tich.
    """
    return PhanTichGiaNha(CauHinh.tu_tep(), df).tra_loi()
