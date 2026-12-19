"""Kiểm thử tong_hop, tra_loi_cau_hoi và các bảng phân tích trên bảng nhỏ tự dựng."""

import dataclasses

import numpy as np
import pandas as pd
import pytest

from gia_nha import lam_sach, tong_hop, tra_loi_cau_hoi
from gia_nha.cau_hinh import CauHinh
from gia_nha.lop_co_so import BangRongError, ThieuCotError
from gia_nha.phan_tich import PhanTichGiaNha

# 3 tỉnh mới, 5 tỉnh cũ:
# (khóa tỉnh cũ, tên tỉnh cũ, tỉnh mới, thu nhập nghìn đồng/tháng, giá gốc tỷ đồng)
TINH = [
    ("hanoi", "Hà Nội", "Hà Nội", 12000, 8.0),
    ("bacninh", "Bắc Ninh", "Bắc Ninh", 9000, 6.0),
    ("bacgiang", "Bắc Giang", "Bắc Ninh", 7000, 2.0),
    ("khanhhoa", "Khánh Hòa", "Khánh Hòa", 8000, 5.0),
    ("ninhthuan", "Ninh Thuận", "Khánh Hòa", 6000, 1.0),
]
HE_SO_LOAI = {"Nhà": 1.0, "Căn hộ chung cư": 0.5, "Biệt thự/Nhà liền kề": 2.0}
THANG = ["2025-06-10", "2025-07-10"]


def _bang_mau() -> pd.DataFrame:
    """Mỗi tỉnh cũ: 3 loại x 2 tháng x 2 tin = 12 tin; giá = giá gốc x hệ số loại x (1 hoặc 1,2)."""
    dong = []
    for khoa, ten, moi, thu_nhap, gia_goc in TINH:
        for loai, he_so in HE_SO_LOAI.items():
            for ngay in THANG:
                for lan in (1.0, 1.2):
                    gia = gia_goc * he_so * lan * 1e9
                    dong.append(
                        {
                            "tinh_cu": khoa,
                            "tinh_moi": moi,
                            "loai_nha": loai,
                            "gia": gia,
                            "dien_tich": 100.0,
                            "don_gia": gia / 100 / 1e6,
                            "ngay_dang": pd.Timestamp(ngay, tz="Asia/Ho_Chi_Minh"),
                            "thu_nhap_2025_nghin_dong_thang": float(thu_nhap),
                            "so_phong_ngu": 2.0,
                            "so_phong_tam": 1.0,
                            "ma_can": len(dong),
                        }
                    )
    return pd.DataFrame(dong)


def test_tong_hop_thuong(cfg_nho):
    bang = tong_hop(_bang_mau(), ["tinh_moi"]).set_index("tinh_moi")
    assert bang.loc["Bắc Ninh", "so_tin"] == 24
    # Bắc Ninh: thu nhập = trung bình giản đơn (9000 + 7000) / 2 = 8000 nghìn/tháng = 96 triệu/năm
    assert bang.loc["Bắc Ninh", "thu_nhap_nam"] == pytest.approx(8000 * 1000 * 12)
    gia = _bang_mau().query("tinh_moi == 'Bắc Ninh'")["gia"].median()
    assert bang.loc["Bắc Ninh", "gia_trung_vi"] == pytest.approx(gia)
    assert bang.loc["Bắc Ninh", "so_nam_thu_nhap"] == pytest.approx(gia / 96e6)


def test_tong_hop_tinh_tay():
    # 3 tin, hai tỉnh cũ thu nhập 10.000 và 6.000 nghìn/tháng -> 96 triệu/năm; trung vị 2 tỷ
    df = _bang_mau().head(3).copy()
    df["tinh_moi"] = "X"
    df["tinh_cu"] = ["a", "a", "b"]
    df["thu_nhap_2025_nghin_dong_thang"] = [10000.0, 10000.0, 6000.0]
    df["gia"] = [1e9, 2e9, 3e9]
    bang = tong_hop(df, ["tinh_moi"])
    assert bang.loc[0, "gia_trung_vi"] == 2e9
    assert bang.loc[0, "so_nam_thu_nhap"] == pytest.approx(2e9 / 96e6)


def test_tong_hop_thieu_cot(cfg_nho):
    with pytest.raises(ThieuCotError):
        tong_hop(_bang_mau(), ["cot_khong_co"])


def test_tong_hop_bang_rong(cfg_nho):
    with pytest.raises(BangRongError):
        tong_hop(_bang_mau().iloc[0:0], ["tinh_moi"])


def test_tong_hop_khong_sua_df(cfg_nho):
    df = _bang_mau()
    ban_goc = df.copy()
    tong_hop(df, ["tinh_moi", "loai_nha"])
    pd.testing.assert_frame_equal(df, ban_goc)


def test_tra_loi_cau_hoi_thuong(cfg_nho):
    df = _bang_mau()
    ket_qua = tra_loi_cau_hoi(df)
    trung_vi = df.groupby("tinh_moi")["gia"].median()
    assert ket_qua["tinh_gia_cao_nhat"] == "Hà Nội"
    assert ket_qua["tinh_gia_thap_nhat"] == trung_vi.idxmin()
    assert ket_qua["ty_so_cao_tren_thap"] == pytest.approx(
        trung_vi.max() / trung_vi.min(), rel=1e-4
    )
    trung_vi_cu = df.groupby("tinh_cu")["gia"].median()
    assert ket_qua["ty_so_63_tinh_cu"] == pytest.approx(
        trung_vi_cu.max() / trung_vi_cu.min(), rel=1e-4
    )
    # Gộp tỉnh làm tỷ số max/min nhỏ đi
    assert ket_qua["ty_so_34_tinh_moi"] < ket_qua["ty_so_63_tinh_cu"]


def test_tra_loi_cau_hoi_khong_tinh_du_tin(cfg_nho, monkeypatch):
    cao = dataclasses.replace(cfg_nho, so_tin_toi_thieu=10_000)
    monkeypatch.setattr(CauHinh, "tu_tep", classmethod(lambda cls, *a, **k: cao))
    with pytest.raises(BangRongError):
        tra_loi_cau_hoi(_bang_mau())


def test_tra_loi_cau_hoi_thieu_cot(cfg_nho):
    with pytest.raises(ThieuCotError, match="tinh_moi"):
        tra_loi_cau_hoi(_bang_mau().drop(columns="tinh_moi"))


def test_tra_loi_cau_hoi_du_lieu_mau(cfg, df_mau):
    # Dữ liệu mẫu đi đủ đường nạp -> làm sạch -> ghép rồi mới phân tích
    from test_lam_sach import _ghep_mau

    _, _, da_ghep = _ghep_mau(cfg, df_mau, lam_sach(df_mau))
    ket_qua = tra_loi_cau_hoi(da_ghep)
    assert ket_qua["so_tinh_du_tin"] == da_ghep["tinh_moi"].nunique()
    assert ket_qua["ty_so_cao_tren_thap"] >= 1


def test_doi_chieu_tinh_cu_lech_so_nam(cfg_nho):
    bang = PhanTichGiaNha(cfg_nho, _bang_mau()).doi_chieu_tinh_cu()
    # Chỉ tỉnh cũ thuộc tỉnh mới gộp: Bắc Ninh, Bắc Giang, Khánh Hòa, Ninh Thuận
    assert set(bang.index) == {"bacninh", "bacgiang", "khanhhoa", "ninhthuan"}
    r = bang.loc["bacgiang"]
    assert r["lech_so_nam_%"] == pytest.approx((r["so_nam_tinh_moi"] / r["so_nam_rieng"] - 1) * 100)
    assert r["D_gia_%"] > 0  # Bắc Giang rẻ hơn Bắc Ninh nên con số tỉnh mới cao hơn


def test_doi_chieu_tinh_cu_khong_co_tinh_gop(cfg_nho):
    df = _bang_mau().query("tinh_cu == 'hanoi'")
    assert PhanTichGiaNha(cfg_nho, df).doi_chieu_tinh_cu().empty


def test_chi_so_gia_co_dinh_quan(cfg_nho):
    # Quận đắt 100 triệu/m2, quận rẻ 20 triệu/m2. Sang tháng 2 giá mỗi quận tăng 10%
    # nhưng tin dồn về quận rẻ: trung vị chung giảm, chỉ số cố định quận phải tăng đúng 10%
    dong = []
    for thang, he_so, so_tin in (("2025-06-10", 1.0, {"Đắt": 5, "Rẻ": 2}),
                                 ("2025-07-10", 1.1, {"Đắt": 2, "Rẻ": 5})):
        for quan, don_gia in (("Đắt", 100.0), ("Rẻ", 20.0)):
            dong += [(thang, quan, don_gia * he_so)] * so_tin[quan]
    df = _bang_mau().head(1).drop(columns=["ngay_dang", "don_gia"])
    df = df.merge(pd.DataFrame(dong, columns=["ngay_dang", "quan_huyen", "don_gia"]), how="cross")
    df["ngay_dang"] = pd.to_datetime(df["ngay_dang"])
    cs = PhanTichGiaNha(cfg_nho, df).dien_bien.chi_so_gia()
    assert cs["trung_vi_chung"].tolist() == pytest.approx([100, 22])
    assert cs["co_dinh_quan_x_loai"].tolist() == pytest.approx([100, 110])


def test_cac_bang_du_va_khong_rong(cfg_nho):
    cac_bang = PhanTichGiaNha(cfg_nho, _bang_mau()).cac_bang()
    assert all(isinstance(b, pd.DataFrame) for b in cac_bang.values())
    assert len(cac_bang["b02_bang_34_tinh"]) == 3
    assert len(cac_bang["b03_bang_63_tinh"]) == 5


def test_ten_tinh_cu_co_dau_va_khong_truyen(cfg_nho):
    ten = pd.Series({khoa: ten for khoa, ten, *_ in TINH})
    co_ten = PhanTichGiaNha(cfg_nho, _bang_mau(), ten).tinh_cu
    assert co_ten.loc["bacgiang", "ten"] == "Bắc Giang"
    khong_ten = PhanTichGiaNha(cfg_nho, _bang_mau()).tinh_cu
    assert khong_ten.loc["bacgiang", "ten"] == "bacgiang"


# ----- Căn nhà chuẩn -----

# (khóa tỉnh cũ, tỉnh mới, thu nhập nghìn đồng/tháng)
TINH_CHUAN = [("hanoi", "Hà Nội", 12000), ("bacninh", "Bắc Ninh", 9000),
              ("khanhhoa", "Khánh Hòa", 8000)]
# log(giá) = HANG_SO + hệ số x biến, không nhiễu: mô hình phải tìm lại đúng hệ số
HANG_SO = -30.0
HE_SO_CHUAN = {"log_dien_tich": 0.8, "so_tang_c": 0.1, "log_mat_tien": 0.05,
               "so_phong_ngu_c": 0.02, "log_tn_cu": 2.0}


def _bang_can_chuan(so_tin: int = 200) -> pd.DataFrame:
    """Mỗi tỉnh so_tin nhà phố và so_tin căn hộ, giá tính đúng theo HE_SO_CHUAN."""
    rng = np.random.default_rng(0)
    cac_bang = []
    for khoa, moi, thu_nhap in TINH_CHUAN:
        for loai in ("Nhà", "Căn hộ chung cư"):
            la_nha = loai == "Nhà"
            d = pd.DataFrame({
                "tinh_cu": khoa, "tinh_moi": moi, "loai_nha": loai,
                "quan_huyen": "Quận 1", "duong": None, "du_an": None,
                "dien_tich": rng.uniform(30, 120, so_tin).round(1),
                "so_tang": rng.integers(1, 6, so_tin).astype(float) if la_nha else np.nan,
                "mat_tien": rng.uniform(3, 8, so_tin).round(1) if la_nha else np.nan,
                "so_phong_ngu": rng.integers(1, 6, so_tin).astype(float),
                "ngay_dang": pd.Timestamp("2025-08-01", tz="Asia/Ho_Chi_Minh"),
                "thu_nhap_2025_nghin_dong_thang": float(thu_nhap),
            })
            log_gia = (HANG_SO + HE_SO_CHUAN["log_dien_tich"] * np.log(d["dien_tich"])
                       + HE_SO_CHUAN["so_phong_ngu_c"] * d["so_phong_ngu"]
                       + HE_SO_CHUAN["log_tn_cu"] * np.log(thu_nhap * 12000))
            if la_nha:
                log_gia += (HE_SO_CHUAN["so_tang_c"] * d["so_tang"]
                            + HE_SO_CHUAN["log_mat_tien"] * np.log(d["mat_tien"]))
            d["gia"] = np.exp(log_gia)
            cac_bang.append(d)
    df = pd.concat(cac_bang, ignore_index=True)
    df["don_gia"] = df["gia"] / df["dien_tich"] / 1e6
    df["ma_can"] = range(len(df))
    return df


def test_can_chuan_tim_lai_he_so_va_gia(cfg_nho):
    cc = PhanTichGiaNha(cfg_nho, _bang_can_chuan()).can_chuan
    assert cc.du_du_lieu
    he_so = cc.mo_hinh("Nhà")["he_so_bang"].set_index("bien")["he_so"]
    # _giai cộng một lượng rất nhỏ vào đường chéo để ổn định, nên hệ số lệch dưới 0,005
    for bien, gia_tri in HE_SO_CHUAN.items():
        assert he_so[bien] == pytest.approx(gia_tri, abs=5e-3)
    # Không nhiễu nên mọi tin của một tỉnh quy về cùng một giá căn chuẩn
    can = cc.can["Nhà"]
    bang = cc.bang_tinh("Nhà")
    for _, moi, thu_nhap in TINH_CHUAN:
        log_gia = (HANG_SO + HE_SO_CHUAN["log_dien_tich"] * np.log(can["dien_tich"])
                   + HE_SO_CHUAN["so_tang_c"] * can["so_tang"]
                   + HE_SO_CHUAN["log_mat_tien"] * np.log(can["mat_tien"])
                   + HE_SO_CHUAN["so_phong_ngu_c"] * can["so_phong_ngu"]
                   + HE_SO_CHUAN["log_tn_cu"] * np.log(thu_nhap * 12000))
        assert bang.loc[moi, "gia_chuan"] == pytest.approx(np.exp(log_gia), rel=1e-4)
        assert bang.loc[moi, "so_nam_chuan"] == pytest.approx(
            np.exp(log_gia) / (thu_nhap * 12000), rel=1e-4)
    # Nhà phố chuẩn 2 tầng: diện tích đất = 102,5 / 2
    assert can["dien_tich"] == pytest.approx(51.2)


def test_bang_va_tom_tat_can_chuan(cfg_nho):
    pt = PhanTichGiaNha(cfg_nho, _bang_can_chuan())
    cac_bang = pt.cac_bang()
    assert len(cac_bang) == 14  # cùng b01 do chay.py ghi là 15 bảng
    # 7 bảng căn chuẩn b09-b15 đều có dữ liệu
    assert not any(b.empty for ten, b in cac_bang.items() if ten >= "b09")
    bang, ket_qua = pt.can_chuan.bang_tinh("Nhà"), pt.tra_loi()
    assert ket_qua["can_chuan_ty_so_gia_cao_tren_thap"] == pytest.approx(
        bang["gia_chuan"].max() / bang["gia_chuan"].min(), rel=1e-4)
    # Mỗi tỉnh một quận nên biết tỉnh là biết quận: hai tỷ lệ phương sai bằng nhau
    assert ket_qua["can_chuan_ty_le_phuong_sai_theo_quan"] == pytest.approx(
        ket_qua["can_chuan_ty_le_phuong_sai_theo_tinh"])


def test_phan_ra_cong_lai_bang_tong(cfg_nho):
    chenh, phuong_sai = PhanTichGiaNha(cfg_nho, _bang_can_chuan()).giai_thich.phan_ra()
    assert set(chenh.index) == {"Bắc Ninh", "Khánh Hòa"}  # so với Hà Nội
    ba_phan = chenh["co_cau"] + chenh["thu_nhap"] + chenh["vi_tri_khac"]
    assert np.allclose(chenh["log_tho"], ba_phan)
    assert phuong_sai["dong_gop_pct"].sum() == pytest.approx(100)


def test_can_chuan_thu_nhap_tinh_moi_la_trung_binh_gian_don(cfg_nho):
    # Bắc Giang (thu nhập 6000, ít tin) gộp vào Bắc Ninh (9000, nhiều tin):
    # thu nhập tỉnh mới là trung bình giản đơn 7500, không nghiêng về Bắc Ninh cũ
    df = _bang_can_chuan()
    them = _bang_can_chuan(so_tin=50)
    them = them[them["tinh_cu"] == "bacninh"].assign(
        tinh_cu="bacgiang", thu_nhap_2025_nghin_dong_thang=6000.0)
    df = pd.concat([df, them], ignore_index=True)
    df["ma_can"] = range(len(df))
    bang = PhanTichGiaNha(cfg_nho, df).can_chuan.bang_tinh("Nhà")
    assert bang.loc["Bắc Ninh", "thu_nhap_nam"] == pytest.approx(7500 * 12000)
    assert bang.loc["Bắc Ninh", "so_nam_chuan"] == pytest.approx(
        bang.loc["Bắc Ninh", "gia_chuan"] / (7500 * 12000))


def test_can_chuan_bang_nho_bo_qua(cfg_nho):
    # Bảng mẫu 60 dòng không đủ tin để học mô hình: không có bảng và số của căn chuẩn
    pt = PhanTichGiaNha(cfg_nho, _bang_mau())
    assert not any("chuan" in ten for ten in pt.cac_bang())
    assert not any(k.startswith("can_chuan_") for k in pt.tra_loi())


def test_co_nghi_loi(cfg_nho):
    cc = PhanTichGiaNha(cfg_nho, _bang_mau()).can_chuan
    don_gia = [100.0] * 40 + [1000.0] * 12 + [2000.0]
    duong = [None] * 40 + ["Mặt phố"] * 12 + ["Hẻm"]
    d = pd.DataFrame({"tinh_cu": "hanoi", "quan": "hanoi|Hoàn Kiếm", "loai_nha": "Nhà",
                      "du_an": None, "duong": duong, "don_gia": don_gia})
    co = cc.co_nghi_loi(d)
    # Tin cuối đắt gấp 20 lần trung vị quận và không có nhóm cùng đường: bị gắn cờ.
    # 12 tin mặt phố đắt gấp 10 lần nhưng khớp nhau trong cùng tuyến đường: giữ.
    assert co.tolist() == [False] * 52 + [True]
