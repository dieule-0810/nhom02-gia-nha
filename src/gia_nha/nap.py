# src/gia_nha/nap.py
"""Ba lop doc nguon va ham cong khai nap_du_lieu."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh, CauHinhLoi
from .lam_sach import ChuanHoaDiaDanh
from .lop_co_so import DinhDangLoi, NguonDuLieu


class NguonParquet(NguonDuLieu):
    """Doc va noi doc cac phan shard_*.parquet cua tin rao, nap tat ca cot trong cot_tin_rao."""


    COT_BAT_BUOC = ("name", "property_type_name", "province_name", "district_name",
                    "ward_name", "price", "area", "published_at", "description")


    def __init__(self, duong_dan: str | Path, cot: list[str] | None = None) -> None:
        super().__init__(duong_dan)
        self.cot = list(cot) if cot is not None else list(CauHinh.tu_tep().cot_tin_rao)
        thieu = set(self.COT_BAT_BUOC) - set(self.cot)
        if thieu:
            raise CauHinhLoi(f"cot_tin_rao thieu cot ma goi can: {sorted(thieu)}")


    @classmethod
    def nhan_ra(cls, duong_dan: Path) -> bool:
        """True khi la tep .parquet, hoac thu muc chua it nhat mot tep .parquet."""
        if duong_dan.is_file():
            return duong_dan.suffix.lower() == ".parquet"
        if duong_dan.is_dir():
            return any(duong_dan.glob("*.parquet"))
        return False


    def _doc_tho(self) -> pd.DataFrame:
        """Doc cac phan theo thu tu ten tep, chi cac cot trong self.cot, roi noi doc."""
        if self.duong_dan.is_dir():
            tep = sorted(self.duong_dan.glob("shard_*.parquet")) # tin rao thô
        else:
            tep = [self.duong_dan]
        if not tep:     # thu muc co .parquet nhung khong co shard_*: de doc() bao BangRongError
            return pd.DataFrame(columns=self.cot)
        cac_phan = [pd.read_parquet(t, columns=self.cot) for t in tep]
        return pd.concat(cac_phan, ignore_index=True)


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Doc mot nguon du lieu bat ky cua de tai thanh bang.


    Tham so:
        duong_dan: thu muc tin rao, tep thu nhap JSON-stat hoac tep bang tra.


    Tra ve:
        Bang moi chua it nhat cac cot bat buoc cua loai nguon tuong ung.


    Ngoai le:
        DinhDangLoi: khi khong nhan ra loai tep.
        ThieuCotError: khi tep thieu cot bat buoc.
        BangRongError: khi tep khong co dong nao.
    """


    return NguonDuLieu.tu_duong_dan(duong_dan).doc()



