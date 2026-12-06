"""Kiểm thử chức năng đọc cấu hình, chuẩn hóa danh mục và làm sạch tin rao."""
import pandas as pd
import pytest

from gia_nha.cau_hinh import CauHinh, CauHinhLoi
from gia_nha.lam_sach import (
    ChuanHoaDiaDanh,
    ChuanHoaHuong,
    lam_sach,
    thong_ke_lam_sach,
)
from gia_nha.lop_co_so import BangRongError, ThieuCotError

def test_lam_sach_thuong(df_mau):
    sach = lam_sach(df_mau)
    assert len(sach) > 0
    assert "name" not in sach.columns
    assert "description" not in sach.columns
    assert "ma_mo_ta" in sach.columns
    assert pd.api.types.is_datetime64_any_dtype(sach["published_at"])

def test_lam_sach_khong_sua_df(df_mau):
    ban_goc = df_mau.copy()
    lan_1 = lam_sach(df_mau)
    lan_2 = lam_sach(df_mau)
    pd.testing.assert_frame_equal(df_mau, ban_goc)
    pd.testing.assert_frame_equal(lan_1, lan_2)

def test_lam_sach_bang_rong(df_mau):
    with pytest.raises(BangRongError):
        lam_sach(df_mau.iloc[0:0])

def test_lam_sach_thieu_cot(df_mau):
    with pytest.raises(ThieuCotError):
        lam_sach(df_mau.drop(columns=["price"]))

def test_lam_sach_cot_toan_thieu(df_mau):
    bang_thieu = df_mau.copy()
    bang_thieu["price"] = None
    sach = lam_sach(bang_thieu)
    assert len(sach) == 0

def test_thong_ke_lam_sach_khoa_va_kieu(df_mau):
    sach = lam_sach(df_mau)
    thong_ke = thong_ke_lam_sach(df_mau, sach)
    assert set(thong_ke.keys()) == {
        "gia_tri_thieu",
        "ban_ghi_trung",
        "kieu_sai",
        "danh_muc_chuan_hoa",
    }
    assert all(isinstance(v, int) for v in thong_ke.values())

def test_thong_ke_lam_sach_khong_doi(df_mau):
    sach = lam_sach(df_mau)
    sach_lai = lam_sach(sach)
    thong_ke = thong_ke_lam_sach(sach, sach_lai)
    pd.testing.assert_frame_equal(sach_lai, sach)
    assert set(thong_ke.values()) == {0}

def test_chuan_hoa_dia_danh_va_bi_danh(cfg):
    bo_tinh = ChuanHoaDiaDanh(cfg.bi_danh_tinh, cfg.tien_to_tinh)
    cot = pd.Series(["Thành phố Hồ Chí Minh", "Thừa Thiên Huế", "hanoi", None])
    ket_qua = bo_tinh.chuan_hoa(cot)
    assert list(ket_qua[:3]) == ["hochiminh", "hue", "hanoi"]
    assert pd.isna(ket_qua.iloc[3])
    assert bo_tinh.so_lan_sua == 2
    assert "2 lan sua" in repr(bo_tinh)

def test_chuan_hoa_huong(cfg):
    bo_huong = ChuanHoaHuong(cfg.huong_ghep)
    cot = pd.Series(["Đông - Nam", "Tây Bắc - Đông Nam", "Bắc", None])
    ket_qua = bo_huong.chuan_hoa(cot)
    assert list(ket_qua[:3]) == ["Đông Nam", "Tây Bắc, Đông Nam", "Bắc"]
    assert pd.isna(ket_qua.iloc[3])
    assert bo_huong.so_lan_sua == 2

def test_cau_hinh_thieu_khoa():
    with pytest.raises(CauHinhLoi):
        CauHinh._kiem_tra_khoa({"gia_toi_thieu": 100})

def test_cau_hinh_khoang_nguoc():
    with pytest.raises(CauHinhLoi):
        CauHinh._kiem_tra_logic({
            "nguon": {"tin_rao": "a", "thu_nhap": "b", "bang_tra": "c"},
            "dau_ra": {"interim": "x"},
            "cot_tin_rao": ["price", "area", "province_name", "published_at"],
            "loai_nha_o": ["Nhà"],
            "gia_tri_thieu_gia": [0],
            "cot_bat_buoc": ["price"],
            "cot_trung": ["price"],
            "dong_tong_hop": ["CẢ NƯỚC"],
            "tien_to_tinh": ["tp"],
            "huong_ghep": ["Đông Nam"],
            "gia_toi_thieu": {"Nhà": 500},
            "gia_toi_da": {"Nhà": 100},
            "dien_tich_toi_thieu": {"Nhà": 10},
            "dien_tich_toi_da": {"Nhà": 1000},
        })