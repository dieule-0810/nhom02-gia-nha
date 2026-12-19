"""Kiểm thử chức năng đọc cấu hình, chuẩn hóa danh mục và làm sạch tin rao."""
import pandas as pd
import pytest

from gia_nha.cau_hinh import CauHinh, CauHinhLoi
from gia_nha.lam_sach import (
    ChuanHoaDiaDanh,
    ChuanHoaHuong,
    GhepNguon,
    LamSachTinRao,
    lam_sach,
    thong_ke_lam_sach,
)
from gia_nha.lop_co_so import (
    BangRongError,
    CotToanThieuError,
    KhoaKhongKhopError,
    ThieuCotError,
)

def test_lam_sach_thuong(df_mau):
    sach = lam_sach(df_mau)
    assert len(sach) > 0
    assert "tieu_de" not in sach.columns
    assert "mo_ta" not in sach.columns
    assert "ma_mo_ta" not in sach.columns
    assert {"ma_tin", "ma_can", "so_lan_dang"} <= set(sach.columns)
    assert sach["ma_tin"].is_unique
    assert pd.api.types.is_datetime64_any_dtype(sach["ngay_dang"])


def test_lam_sach_doi_ten_cot(cfg, df_mau):
    sach = lam_sach(df_mau)
    # Bang sach khong con ten cot goc nao, va co du cac cot theo vai tro (tru hai cot bi bo)
    assert not set(cfg.doi_ten_cot) & set(sach.columns)
    bi_bo = {cfg.ten_cot["tieu_de"], cfg.ten_cot["mo_ta"]}
    assert set(cfg.ten_cot.values()) - bi_bo <= set(sach.columns)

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
    with pytest.raises(CotToanThieuError, match="gia"):
        lam_sach(bang_thieu)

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

def _bang_tinh_tay():
    """8 tin căn hộ tự dựng, đáp số đếm tay ghi ở test_thong_ke_lam_sach_tinh_tay."""
    can_ho = "Căn hộ chung cư"
    cot = ["property_type_name", "province_name", "district_name", "ward_name",
           "street_name", "project_name", "price", "area", "bedroom_count",
           "description", "published_at"]
    dong = [
        # 0: tin bình thường
        [can_ho, "Hà Nội", "Đống Đa", "Láng Hạ", "Láng", None,
         "2000000000", 60.0, 2, "mo ta a", "2024-01-05T10:00:00Z"],
        # 1: trùng hoàn toàn dòng 0
        [can_ho, "Hà Nội", "Đống Đa", "Láng Hạ", "Láng", None,
         "2000000000", 60.0, 2, "mo ta a", "2024-01-05T10:00:00Z"],
        # 2: đăng lại dòng 0 (khác ngày, tỉnh viết khác nhưng cùng khóa "hanoi")
        [can_ho, "Thành phố Hà Nội", "Đống Đa", "Láng Hạ", "Láng", None,
         "2000000000", 60.0, 2, "mo ta a", "2024-02-05T10:00:00Z"],
        # 3: giá ghi 0, tức giá thiếu trá hình
        [can_ho, "Hà Nội", "Cầu Giấy", "Dịch Vọng", "Xuân Thủy", None,
         "0", 50.0, 1, "mo ta d", "2024-01-06T10:00:00Z"],
        # 4: giá không phải số, tức sai kiểu
        [can_ho, "Hà Nội", "Cầu Giấy", "Dịch Vọng", "Xuân Thủy", None,
         "abc", 55.0, 1, "mo ta e", "2024-01-07T10:00:00Z"],
        # 5: 9 phòng ngủ vượt mốc 5 của căn hộ
        [can_ho, "Hồ Chí Minh", "Quận 1", "Bến Nghé", "Lê Lợi", None,
         "3000000000", 80.0, 9, "mo ta b", "2024-01-08T10:00:00Z"],
        # 6: tên đường toàn khoảng trắng; tỉnh đã ở dạng khóa nên không bị viết lại
        [can_ho, "danang", "Hải Châu", "Thạch Thang", "   ", None,
         "1500000000", 45.0, 1, "mo ta c", "2024-01-09T10:00:00Z"],
        # 7: đất, bị lọc vì không phải nhà ở
        ["Đất", "Hà Nội", "Đông Anh", "Uy Nỗ", "Cao Lỗ", None,
         "900000000", 100.0, None, "mo ta f", "2024-01-10T10:00:00Z"],
    ]
    return pd.DataFrame(dong, columns=cot)


def test_thong_ke_lam_sach_tinh_tay():
    truoc = _bang_tinh_tay()
    sau = lam_sach(truoc)
    # Giữ lại dòng 0, 5, 6
    assert list(sau.index) == [0, 5, 6]
    assert thong_ke_lam_sach(truoc, sau) == {
        "gia_tri_thieu": 3,       # giá "0" (dòng 3) + tên đường rỗng (6) + vượt mốc (5)
        "ban_ghi_trung": 2,       # trùng hoàn toàn (1) + đăng lại (2)
        "kieu_sai": 1,            # giá "abc" (4)
        "danh_muc_chuan_hoa": 2,  # "Hà Nội" -> "hanoi" (0), "Hồ Chí Minh" -> "hochiminh" (5)
    }


def _tin_can_ho(gia, tieu_de, mo_ta, ngay):
    """Một tin căn hộ ở Láng Hạ, 60 m2, 2 phòng ngủ; chỉ khác giá, tiêu đề, mô tả, ngày đăng."""
    return ["Căn hộ chung cư", "Hà Nội", "Đống Đa", "Láng Hạ", "Láng", None,
            gia, 60.0, 2, tieu_de, mo_ta, ngay]


def _bang_dang_lai(cac_tin):
    cot = ["property_type_name", "province_name", "district_name", "ward_name",
           "street_name", "project_name", "price", "area", "bedroom_count",
           "name", "description", "published_at"]
    return pd.DataFrame([_tin_can_ho(*tin) for tin in cac_tin], columns=cot)


def test_tin_dang_lai_cung_tieu_de_khac_mo_ta():
    # Dòng 0 đăng sau nhưng nằm trước trong bảng; dòng 1 đăng sớm hơn nên được giữ
    sau = lam_sach(_bang_dang_lai([
        ("2000000000", "Bán căn hộ Láng Hạ", "mo ta moi", "2024-02-05T10:00:00Z"),
        ("2000000000", "Bán căn hộ Láng Hạ", "mo ta cu", "2024-01-05T10:00:00Z"),
    ]))
    assert list(sau.index) == [1]
    assert sau["so_lan_dang"].tolist() == [2]


def test_tin_dang_lai_chi_hai_luot():
    # Giới hạn đã biết (notebook 1.1, mục 4.3): bỏ theo mô tả trước, rồi theo tiêu đề.
    # Dòng 1 trùng mô tả với dòng 0 nên bị bỏ ở lượt đầu; tiêu đề B của nó không còn
    # để nối với dòng 2, nên dòng 2 vẫn là tin riêng.
    sau = lam_sach(_bang_dang_lai([
        ("2000000000", "Tieu de A", "mo ta x", "2024-01-05T10:00:00Z"),
        ("2000000000", "Tieu de B", "mo ta x", "2024-01-06T10:00:00Z"),
        ("2000000000", "Tieu de B", "mo ta y", "2024-01-07T10:00:00Z"),
    ]))
    assert list(sau.index) == [0, 2]
    assert sau["so_lan_dang"].tolist() == [2, 1]


def test_cung_can_khac_gia_la_hai_tin_mot_can():
    sau = lam_sach(_bang_dang_lai([
        ("2000000000", "Bán căn hộ Láng Hạ", "mo ta a", "2024-01-05T10:00:00Z"),
        ("1900000000", "Bán căn hộ Láng Hạ", "mo ta b", "2024-02-05T10:00:00Z"),
    ]))
    assert sau["ma_tin"].tolist() == [0, 1]
    assert sau["ma_can"].nunique() == 1
    assert sau["so_lan_dang"].tolist() == [1, 1]


def test_ma_can_noi_qua_tin_trung_gian():
    # Ba mức giá nên là ba tin; A-B cùng mô tả, B-C cùng tiêu đề, nên cả ba chung một căn
    sau = lam_sach(_bang_dang_lai([
        ("2000000000", "Tieu de A", "mo ta x", "2024-01-05T10:00:00Z"),
        ("1900000000", "Tieu de B", "mo ta x", "2024-01-06T10:00:00Z"),
        ("1800000000", "Tieu de B", "mo ta y", "2024-01-07T10:00:00Z"),
        ("1700000000", "Tieu de D", "mo ta z", "2024-01-08T10:00:00Z"),   # căn khác
    ]))
    assert sau["ma_can"].tolist() == [0, 0, 0, 1]


def test_ma_can_khong_phu_thuoc_thu_tu_dong():
    cac_tin = [
        ("2000000000", "Tieu de A", "mo ta x", "2024-01-05T10:00:00Z"),
        ("1900000000", "Tieu de B", "mo ta x", "2024-01-06T10:00:00Z"),
        ("1800000000", "Tieu de B", "mo ta y", "2024-01-07T10:00:00Z"),
        ("1700000000", "Tieu de A", "mo ta z", "2024-01-08T10:00:00Z"),
        ("1600000000", "Tieu de E", "mo ta w", "2024-01-09T10:00:00Z"),
    ]
    xuoi = lam_sach(_bang_dang_lai(cac_tin)).sort_values("gia")
    nguoc = lam_sach(_bang_dang_lai(cac_tin[::-1])).sort_values("gia")
    # Cùng phân nhóm: hai tin chung căn ở cách này thì cũng chung căn ở cách kia
    cap = pd.DataFrame({"xuoi": xuoi["ma_can"].to_numpy(), "nguoc": nguoc["ma_can"].to_numpy()})
    assert (cap.groupby("xuoi")["nguoc"].nunique() == 1).all()
    assert (cap.groupby("nguoc")["xuoi"].nunique() == 1).all()
    assert cap["xuoi"].nunique() == 2


def test_lam_sach_va_thong_ke_khop_hai_ham_rieng(cfg):
    truoc = _bang_tinh_tay()
    bo = LamSachTinRao(cfg, ChuanHoaDiaDanh(cfg.bi_danh_tinh, cfg.tien_to_tinh),
                       ChuanHoaHuong(cfg.huong_ghep))
    sach, thong_ke = bo.lam_sach_va_thong_ke(truoc)
    pd.testing.assert_frame_equal(sach, lam_sach(truoc))
    assert thong_ke == thong_ke_lam_sach(truoc, sach)


def _ghep_mau(cfg, df_mau, sach):
    """Ghép bảng sạch với thu nhập và bảng tra của dữ liệu mẫu."""
    from gia_nha import nap_du_lieu

    bo_ghep = GhepNguon(cfg, ChuanHoaDiaDanh(cfg.bi_danh_tinh, cfg.tien_to_tinh))
    thu_nhap = bo_ghep.lam_sach_thu_nhap(
        nap_du_lieu(cfg.thu_muc_du_lieu_mau / cfg.nguon["thu_nhap"]))
    bang_tra = bo_ghep.lam_sach_bang_tra(
        nap_du_lieu(cfg.thu_muc_du_lieu_mau / cfg.nguon["bang_tra"]), df_mau["province_name"])
    return bo_ghep, thu_nhap, bo_ghep.ghep(sach, thu_nhap, bang_tra)


def test_ghep_nguon_thuong(cfg, df_mau):
    sach = lam_sach(df_mau)
    bo_ghep, thu_nhap, da_ghep = _ghep_mau(cfg, df_mau, sach)
    # Bảng thu nhập bỏ 7 dòng tổng hợp x 8 năm
    assert len(thu_nhap) == 560 - 7 * 8
    assert not thu_nhap["ten_tinh"].isin(cfg.dong_tong_hop).any()
    assert len(da_ghep) == len(sach)
    assert da_ghep["tinh_moi"].notna().all()
    assert da_ghep[bo_ghep.cot_thu_nhap].notna().all()
    don_gia = da_ghep["gia"] / da_ghep["dien_tich"] / 1_000_000
    pd.testing.assert_series_equal(da_ghep["don_gia"], don_gia, check_names=False)


def test_ghep_nguon_khoa_khong_khop(cfg, df_mau):
    sach = lam_sach(df_mau)
    sach.loc[sach.index[0], "tinh_cu"] = "tinhkhongco"
    with pytest.raises(KhoaKhongKhopError, match="tinhkhongco"):
        _ghep_mau(cfg, df_mau, sach)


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

def _cau_hinh_nho(cfg):
    """Từ điển cấu hình tối thiểu hợp lệ cho _kiem_tra_logic, ngưỡng lấy theo loại "Nhà"."""
    return {
        "nguon": {"tin_rao": "a", "thu_nhap": "b", "bang_tra": "c"},
        "dau_ra": {"interim": "x"},
        "cot_tin_rao": list(cfg.cot_tin_rao),
        "doi_ten_cot": dict(cfg.doi_ten_cot),
        "ten_cot": dict(cfg.ten_cot),
        "loai_nha_o": ["Nhà"],
        "gia_tri_thieu_gia": [0],
        "cot_bat_buoc": ["gia"],
        "cot_trung": ["gia"],
        "dong_tong_hop": ["CẢ NƯỚC"],
        "tien_to_tinh": ["tp"],
        "huong_ghep": ["Đông Nam"],
        "gia_toi_thieu": {"Nhà": 100},
        "gia_toi_da": {"Nhà": 500},
        "dien_tich_toi_thieu": {"Nhà": 10},
        "dien_tich_toi_da": {"Nhà": 1000},
        "phan_tich": dict(cfg.phan_tich),
    }

def test_cau_hinh_nho_hop_le(cfg):
    CauHinh._kiem_tra_logic(_cau_hinh_nho(cfg))

def test_cau_hinh_thieu_vai_tro_cot(cfg):
    du_lieu = _cau_hinh_nho(cfg)
    del du_lieu["ten_cot"]["gia"]
    with pytest.raises(CauHinhLoi, match="ten_cot thiếu vai trò: gia"):
        CauHinh._kiem_tra_logic(du_lieu)

def test_cau_hinh_cot_bat_buoc_ten_goc(cfg):
    du_lieu = _cau_hinh_nho(cfg)
    du_lieu["cot_bat_buoc"] = ["price"]
    with pytest.raises(CauHinhLoi, match="cot_bat_buoc"):
        CauHinh._kiem_tra_logic(du_lieu)

def test_cau_hinh_khoang_nguoc(cfg):
    du_lieu = _cau_hinh_nho(cfg)
    du_lieu["gia_toi_thieu"] = {"Nhà": 500}
    du_lieu["gia_toi_da"] = {"Nhà": 100}
    with pytest.raises(CauHinhLoi, match="gia_toi_thieu"):
        CauHinh._kiem_tra_logic(du_lieu)