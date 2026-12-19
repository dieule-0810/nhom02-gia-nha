# src/gia_nha/lop_co_so.py, ma mau, chep nguyen
"""Lop truu tuong va cac lop ngoai le dung chung cho ca goi."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class DuLieuLoi(Exception):
    """Ngoai le goc cua nhom; moi loi du lieu chu dong phat ra deu thuoc lop nay."""




class ThieuCotError(DuLieuLoi):
    """Bang thieu mot hoac nhieu cot bat buoc."""




class BangRongError(DuLieuLoi):
    """Bang khong co dong nao o cho can it nhat mot dong."""


class CotToanThieuError(DuLieuLoi):
    """Mot cot bat buoc co mat nhung toan bo gia tri deu thieu."""

class DinhDangLoi(DuLieuLoi):
    """Tep khong thuoc loai nguon nao ma goi doc duoc."""




class KhoaKhongKhopError(DuLieuLoi):
    """Bang ben phai trung khoa, hoac ti le dong khong ghep duoc vuot nguong."""

# Lop cha cua hai lop doc nguon du lieu trong nap.py
class NguonDuLieu(ABC):
    """Giao dien chung cho moi nguon: doc tep thanh DataFrame va kiem tra cot."""


    COT_BAT_BUOC: tuple[str, ...] = ()


    def __init__(self, duong_dan: str | Path) -> None:
        self.duong_dan = Path(duong_dan)
        self._so_dong = 0


    @classmethod
    def tu_duong_dan(cls, duong_dan: str | Path) -> NguonDuLieu:
        """Tao nguon dung loai cho mot tep, nhan dien theo noi dung tep.


        Tham so:
            duong_dan: tep hoac thu muc du lieu.
        Tra ve:
            Doi tuong cua lop con dau tien co nhan_ra(duong_dan) la True.
        Ngoai le:
            DinhDangLoi: khi khong lop con nao nhan ra tep.
        """
        duong_dan = Path(duong_dan)
        for lop_con in cls.__subclasses__():
            if lop_con.nhan_ra(duong_dan):
                return lop_con(duong_dan)
        raise DinhDangLoi(f"Khong nhan ra loai tep: {duong_dan.as_posix()}")


    @classmethod
    @abstractmethod
    def nhan_ra(cls, duong_dan: Path) -> bool:
        """Cho biet lop nay co doc duoc tep hay khong.


        Tham so:
            duong_dan: tep hoac thu muc can xet.
        Tra ve:
            True neu lop nay doc duoc.
        """


    def doc(self) -> pd.DataFrame:
        """Doc nguon thanh bang, kiem tra du cot va khong rong.


        Tra ve:
            Bang moi, chua it nhat cac cot trong COT_BAT_BUOC cua lop con.


        Ngoai le:
            ThieuCotError: khi bang doc ra thieu cot bat buoc.
            BangRongError: khi bang doc ra khong co dong nao.
        """


        df = self._doc_tho()
        self.kiem_tra_cot(df)
        if df.empty:
            raise BangRongError(f"{self!r} khong co dong nao")
        self._so_dong = len(df)
        logger.info("%s: đọc %d dòng", type(self).__name__, len(self))
        return df


    @abstractmethod
    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep theo dinh dang rieng cua lop con, chua kiem tra gi."""


    def kiem_tra_cot(self, df: pd.DataFrame) -> None:
        """Kiem tra bang co du cac cot trong COT_BAT_BUOC.


        Tham so:
            df: bang can kiem tra.
        Ngoai le:
            ThieuCotError: neu thieu, thong bao ghi ten tep va ten cot thieu.
        """
        thieu = [cot for cot in self.COT_BAT_BUOC if cot not in df.columns]
        if thieu:
            raise ThieuCotError(
                f"{self.duong_dan.as_posix()} thieu cot bat buoc: "
                f"{', '.join(thieu)}"
            )



    def __len__(self) -> int:
        """So dong cua lan doc() gan nhat; 0 neu chua doc."""
        return self._so_dong


    def __repr__(self) -> str:
        """Dang NguonJsonStat('data/raw/thu_nhap.json'), dung trong nhat ky."""
        return f"{type(self).__name__}({self.duong_dan.as_posix()!r})"

# Lop cha cua hai lop chuan hoa trong lam_sach.py; 
class ChuanHoaDanhMuc(ABC):
    """Chuan hoa mot cot danh muc theo tung gia tri duy nhat va dem so o da viet lai."""

    def __init__(self) -> None:
        self._so_lan_sua = 0

    def chuan_hoa(self, cot: pd.Series) -> pd.Series:
        """Chuan hoa mot cot va cong don so o da viet lai.

        Tham so:
            cot: cot danh muc, co the co gia tri thieu.
        Tra ve:
            Cot moi cung chi so; o thieu giu nguyen la thieu.
        """
        # Chay quy tac mot lan cho moi gia tri duy nhat roi map lai (notebook 1.1 muc 0.3,
        # ham ap_dung_theo_gia_tri), khong .apply tung dong.
        bang_anh_xa = {
            gia_tri: self._chuan_hoa_gia_tri(gia_tri) for gia_tri in cot.dropna().unique()
        }
        cot_moi = cot.map(bang_anh_xa)
        self._so_lan_sua += int((cot.notna() & (cot_moi != cot)).sum())
        return cot_moi

    @abstractmethod
    def _chuan_hoa_gia_tri(self, gia_tri: str) -> str:
        """Quy tac cho mot gia tri; moi lop con cai de."""

    @property
    def so_lan_sua(self) -> int:
        """Tong so o da viet lai qua moi lan goi chuan_hoa.

        Tra ve:
            So o da viet lai.
        """
        return self._so_lan_sua

    def __repr__(self) -> str:
        """Dang ChuanHoaHuong(12 lan sua), dung trong nhat ky."""
        return f"{type(self).__name__}({self._so_lan_sua} lan sua)"