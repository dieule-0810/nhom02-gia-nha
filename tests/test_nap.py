# tests/test_nap.py
"""Kiem thu phan nap du lieu (gia_nha.nap) tren du lieu mau.

Chay (tu thu muc goc du an):
    $env:PYTHONPATH = "src"
    python -m pytest -q tests/test_nap.py -rs

Du lieu mau nam trong tests/du_lieu_mau:
    raw/tin_rao/shard_*.parquet   (2 shard, tong 8 dong)
    raw/thu_nhap.json
    converter_2025.json           (o external/ hoac raw/, tim bang rglob)
Thieu tep mau thi test bi skip; dung -rs de thay ly do.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from gia_nha.cau_hinh import CauHinhLoi
from gia_nha.lop_co_so import DinhDangLoi
from gia_nha.nap import NguonParquet, nap_du_lieu
from gia_nha.cau_hinh import CauHinh, CauHinhLoi

MAU = Path(__file__).parent / "du_lieu_mau"
THU_MUC_TIN_RAO = MAU / "raw" / "tin_rao"


def _tim(mau_ten: str) -> Path:
    """Tim tep mau trong du_lieu_mau; khong thay thi bo qua test."""
    tep = next(MAU.rglob(mau_ten), None)
    if tep is None:
        pytest.skip(f"Khong thay {mau_ten} trong {MAU}")
    return tep


def test_nap_du_lieu_parquet():
    """nap_du_lieu doc thu muc tin rao mau (2 shard) thanh mot bang.

    Kiem tra: tong 8 dong; chi so lien 0-7 (noi doc, ignore_index=True); cac cot
    bang dung danh sach cot_tin_rao trong cau_hinh.yaml (19 cot).
    """
    shards = sorted(THU_MUC_TIN_RAO.glob("shard_*.parquet"))
    if not shards:
        pytest.skip(f"Khong thay shard_*.parquet trong {THU_MUC_TIN_RAO}")
    assert len(shards) == 2  # dieu kien cua du lieu mau

    df = nap_du_lieu(THU_MUC_TIN_RAO)

    assert len(df) == 8
    assert list(df.index) == list(range(8))  # noi doc, ignore_index=True
    
    cot_cau_hinh = list(CauHinh.tu_tep().cot_tin_rao)
    assert len(cot_cau_hinh) == 19
    assert set(df.columns) == set(cot_cau_hinh)



def test_nap_parquet_cot_tin_rao_thieu(tmp_path):
    """cot_tin_rao thieu cot ma goi can thi NguonParquet phat CauHinhLoi."""
    with pytest.raises(CauHinhLoi, match="cot_tin_rao"):
        NguonParquet(tmp_path, cot=["name"])


