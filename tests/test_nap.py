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

from gia_nha.cau_hinh import CauHinh, CauHinhLoi
from gia_nha.lop_co_so import BangRongError, DinhDangLoi, ThieuCotError
from gia_nha.nap import NguonParquet, nap_du_lieu

MAU = Path(__file__).parent / "du_lieu_mau"
THU_MUC_TIN_RAO = MAU / "raw" / "tin_rao"


def _tim(mau_ten: str) -> Path:
    """Tim tep mau trong thu muc du_lieu_mau.

    Tham so:
        mau_ten: ten tep mau can tim.

    Tra ve:
        Duong dan Path toi tep mau tim duoc.

    Ngoai le:
        pytest.skip.Exception: khi khong tim thay `mau_ten` trong `MAU`.
    """
    tep = next(MAU.rglob(mau_ten), None)
    if tep is None:
        pytest.skip(f"Khong thay {mau_ten} trong {MAU}")
    return tep


def test_nap_du_lieu_parquet():
    """Kiem thu ham nap_du_lieu doc thu muc tin rao mau thanh mot bang.

    Kiem tra tong 8 dong, chi so lien 0-7 (noi doc, ignore_index=True) va
    danh sach 19 cot khop voi cot_tin_rao trong cau_hinh.yaml.

    Ngoai le:
        pytest.skip.Exception: khi khong tim thay tep `shard_*.parquet` mau.
        AssertionError: khi so luong shard, so dong, chi so hoac ten cot sai.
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
    """Kiem thu NguonParquet phat CauHinhLoi khi thieu cot trong cot_tin_rao.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.

    Ngoai le:
        AssertionError: khi NguonParquet khong phat CauHinhLoi dung thong bao.
    """
    with pytest.raises(CauHinhLoi, match="cot_tin_rao"):
        NguonParquet(tmp_path, cot=["name"])

def test_nap_du_lieu_json_stat():
    """Kiem thu nap_du_lieu doc tep thu_nhap.json thanh bang 560 dong.

    Kiem tra 70 dia danh x 8 nam, cot `nam` kieu so nguyen va cac dong
    nam 2025 deu co co `la_so_bo` bang True.

    Ngoai le:
        pytest.skip.Exception: khi khong tim thay tep `thu_nhap*.json` mau.
        AssertionError: khi so dong, kieu du lieu `nam` hoac co `la_so_bo` sai.
    """
    df = nap_du_lieu(_tim("thu_nhap*.json"))

    assert len(df) == 560
    assert df["ten_tinh"].nunique() == 70
    assert df["nam"].nunique() == 8
    assert len(df) == df["ten_tinh"].nunique() * df["nam"].nunique()
    assert pd.api.types.is_integer_dtype(df["nam"])

    nam_2025 = df["nam"] == 2025
    assert nam_2025.any()
    assert df.loc[nam_2025, "la_so_bo"].all()


def test_nap_du_lieu_bang_tra():
    """Kiem thu nap_du_lieu doc converter_2025.json va chuan hoa ten tinh.

    Kiem tra bang gom hai cot `khoa_tinh_cu`, `khoa_tinh_moi` va khong con
    tien to `tinh` hoac `thanhpho`.

    Ngoai le:
        pytest.skip.Exception: khi khong tim thay tep `converter_2025.json` mau.
        AssertionError: khi ten cot sai hoac gia tri con chua tien to dia danh.
    """
    df = nap_du_lieu(_tim("converter_2025.json"))

    assert list(df.columns) == ["khoa_tinh_cu", "khoa_tinh_moi"]
    for cot in ("khoa_tinh_cu", "khoa_tinh_moi"):
        co_tien_to = df[cot].str.startswith(("tinh", "thanhpho"))
        assert not co_tien_to.any(), f"{cot} con tien to: {df.loc[co_tien_to, cot].tolist()}"


def test_nap_du_lieu_dinh_dang_la(tmp_path):
    """Kiem thu nap_du_lieu phat DinhDangLoi khi gap dinh dang tep khong ho tro.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.

    Ngoai le:
        AssertionError: khi nap_du_lieu khong phat DinhDangLoi cho tep .txt.
    """
    tep = tmp_path / "khong_ro.txt"
    tep.write_text("abc", encoding="utf-8")
    with pytest.raises(DinhDangLoi):
        nap_du_lieu(tep)


def test_nap_du_lieu_bang_rong(tmp_path):
    """Kiem thu nap_du_lieu phat BangRongError khi tep Parquet du cot nhung khong co dong.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.
    """
    mau = nap_du_lieu(THU_MUC_TIN_RAO)
    mau.iloc[0:0].to_parquet(tmp_path / "shard_0000.parquet")
    with pytest.raises(BangRongError):
        nap_du_lieu(tmp_path)


def test_nap_du_lieu_thieu_cot(tmp_path):
    """Kiem thu nap_du_lieu phat ThieuCotError, ghi ro ten cot, khi tep Parquet thieu cot price.

    Tham so:
        tmp_path: thu muc tam do pytest cung cap.
    """
    mau = nap_du_lieu(THU_MUC_TIN_RAO)
    mau.drop(columns=["price"]).to_parquet(tmp_path / "shard_0000.parquet")
    with pytest.raises(ThieuCotError, match="price"):
        nap_du_lieu(tmp_path)
