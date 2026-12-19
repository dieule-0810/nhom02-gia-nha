"""Kiểm thử ve_bieu_do: ghi đúng tệp PNG vào thư mục ra, báo lỗi trước khi ghi."""

import pytest

from gia_nha import ve_bieu_do
from gia_nha.lop_co_so import BangRongError, ThieuCotError
from test_phan_tich import _bang_can_chuan, _bang_mau


def test_ve_bieu_do_thuong(cfg_nho, tmp_path):
    cac_tep = ve_bieu_do(_bang_mau(), tmp_path)
    assert all(
        t.suffix == ".png" and t.parent == tmp_path and t.stat().st_size > 0 for t in cac_tep
    )
    # Bảng mẫu không đủ tin để học mô hình nên không có ba hình căn chuẩn h04, h06, h08
    assert [t.name[:3] for t in cac_tep] == ["h01", "h02", "h03", "h05", "h07", "h09"]


def test_ve_bieu_do_can_chuan(cfg_nho, tmp_path):
    cac_tep = ve_bieu_do(_bang_can_chuan(), tmp_path)
    assert {"h04", "h06", "h08"} <= {t.name[:3] for t in cac_tep}


def test_ve_bieu_do_bang_rong(cfg_nho, tmp_path):
    thu_muc = tmp_path / "hinh"
    with pytest.raises(BangRongError):
        ve_bieu_do(_bang_mau().iloc[0:0], thu_muc)
    assert not thu_muc.exists()


def test_ve_bieu_do_thieu_cot(cfg_nho, tmp_path):
    with pytest.raises(ThieuCotError):
        ve_bieu_do(_bang_mau().drop(columns="gia"), tmp_path / "hinh")
    assert not (tmp_path / "hinh").exists()


def test_ve_bieu_do_tao_thu_muc(cfg_nho, tmp_path):
    thu_muc = tmp_path / "a" / "b"
    cac_tep = ve_bieu_do(_bang_mau(), str(thu_muc))
    assert thu_muc.is_dir()
    assert {t.name for t in thu_muc.iterdir()} == {t.name for t in cac_tep}
