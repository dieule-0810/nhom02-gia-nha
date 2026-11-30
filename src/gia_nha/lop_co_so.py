# src/gia_nha/lop_co_so.py, ma mau, chep nguyen
"""Lop truu tuong va cac lop ngoai le dung chung cho ca goi."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class DuLieuLoi(Exception):
    """Ngoai le goc cua nhom; moi loi du lieu chu dong phat ra deu thuoc lop nay."""




class ThieuCotError(DuLieuLoi):
    """Bang thieu mot hoac nhieu cot bat buoc."""




class BangRongError(DuLieuLoi):
    """Bang khong co dong nao o cho can it nhat mot dong."""




class DinhDangLoi(DuLieuLoi):
    """Tep khong thuoc loai nguon nao ma goi doc duoc."""




class KhoaKhongKhopError(DuLieuLoi):
    """Bang ben phai trung khoa, hoac ti le dong khong ghep duoc vuot nguong."""

# src/gia_nha/lop_co_so.py (tiep)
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
