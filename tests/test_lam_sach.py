"""Kiểm thử khâu làm sạch và đọc cấu hình"""
import pandas as pd
import pytest

from gia_nha.cau_hinh import CauHinh, CauHinhLoi
from gia_nha.lam_sach import ChuanHoaDiaDanh, LamSachTinRao
from gia_nha.lop_co_so import BangRongError, ThieuCotError

CAU_HINH_MAU = {
    "cot_bat_buoc": ["price", "area", "province_name", "published_at"],
    "cot_trung": ["province_name", "district_name", "ward_name",
                  "property_type_name", "area", "price"],
    "loai_nha_o": ["Nha pho", "Can ho"],
    "gia_toi_thieu": 100000000,
    "gia_toi_da": 50000000000,
    "dien_tich_toi_thieu": 10,
    "dien_tich_toi_da": 1000,
}

def tao_dong(ten, gia, dien_tich, tinh, huyen, xa, loai, ngay):
    """Tạo một dòng tin rao theo đúng các cột của dữ liệu thật"""
    return {"name": ten, "price": gia, "area": dien_tich,
            "province_name": tinh, "district_name": huyen,
            "ward_name": xa, "property_type_name": loai,
            "published_at": ngay}

@pytest.fixture
def bang_mau():
    """Tạo bảng mẫu gồm 11 dòng (chỉ số 0..10), trong đó chỉ có 4 dòng (0, 5, 6, 7) hợp lệ"""
    cac_dong = [
        tao_dong("Ban nha Quan 1", "3000000000", 50,
                 "Thành phố Hồ Chí Minh", "Quan 1", "P1", "Nha pho",
                 "2025-06-01T08:00:00+00:00"),
        tao_dong("Ban nha Quan 1", "3000000000", 50,
                 "Thành phố Hồ Chí Minh", "Quan 1", "P1", "Nha pho",
                 "2025-06-01T08:00:00+00:00"),
        tao_dong("Thieu gia", None, 50, "Hà Nội", "Ba Dinh", "P2",
                 "Nha pho", "2025-06-01T08:00:00+00:00"),
        tao_dong("Gia la", "abc", 50, "Hà Nội", "Ba Dinh", "P3",
                 "Nha pho", "2025-06-01T08:00:00+00:00"),
        tao_dong("Gia qua cao", "99000000000000", 50, "Hà Nội",
                 "Ba Dinh", "P4", "Nha pho", "2025-06-01T08:00:00+00:00"),
        tao_dong("Can ho Cau Giay", "2000000000", 80, "Hà Nội",
                 "Cau Giay", "P5", "Can ho",
                 "2025-06-02T09:30:00.123456+00:00"),
        tao_dong("Nha Thanh Hoa", "1500000000", 100, "Tỉnh Thanh Hóa",
                 "TP Thanh Hoa", "P6", "Nha pho",
                 "2025-07-01T10:00:00+00:00"),
        tao_dong("Cho thuê căn hộ", "2200000000", 60, "Đà Nẵng",
                 "Hai Chau", "P7", "Can ho", "2025-07-05T11:00:00+00:00"),
        tao_dong("Shophouse", "5000000000", 90, "Đà Nẵng", "Son Tra",
                 "P8", "Shophouse", "2025-07-06T11:00:00+00:00"),
        tao_dong("Thieu dien tich", "2000000000", None, "Đà Nẵng",
                 "Son Tra", "P9", "Nha pho", "2025-07-07T11:00:00+00:00"),
        tao_dong("Dien tich be", "2000000000", 5, "Đà Nẵng", "Son Tra",
                 "P10", "Nha pho", "2025-07-08T11:00:00+00:00"),
    ]
    return pd.DataFrame(cac_dong)

@pytest.fixture
def bo_lam_sach():
    """Khởi tạo bộ làm sạch dùng cấu hình mẫu, không phụ thuộc file cau_hinh.yaml"""
    return LamSachTinRao(CauHinh(CAU_HINH_MAU))

def test_lam_sach_thuong(bang_mau, bo_lam_sach):
    """Kiểm tra làm sạch bảng dữ liệu thông thường giữ đúng dòng hợp lệ và chuẩn hóa cột"""
    sach = bo_lam_sach.lam_sach(bang_mau)
    assert list(sach.index) == [0, 5, 6, 7]
    assert list(sach["province_name"]) == [
        "hochiminh", "hanoi", "thanhhoa", "danang"]
    assert "name" not in sach.columns
    assert list(sach["la_tin_cho_thue"]) == [False, False, False, True]

def test_lam_sach_khong_sua_df(bang_mau, bo_lam_sach):
    """Đảm bảo hàm làm sạch không làm thay đổi bảng gốc và cho kết quả nhất quán"""
    ban_goc = bang_mau.copy()
    lan_1 = bo_lam_sach.lam_sach(bang_mau)
    lan_2 = bo_lam_sach.lam_sach(bang_mau)
    assert bang_mau.equals(ban_goc)
    assert lan_1.equals(lan_2)

def test_lam_sach_ngay_dang_that(bo_lam_sach):
    """Kiểm tra xử lý ngày đăng thực tế không có múi giờ và có hoặc không có phần lẻ giây"""
    bang = pd.DataFrame([
        tao_dong("A", "3000000000", 50, "Hà Nội", "Ba Dinh", "P1",
                 "Nha pho", "2025-06-01T05:12:56.941000"),
        tao_dong("B", "2000000000", 60, "Hà Nội", "Ba Dinh", "P2",
                 "Nha pho", "2025-06-24T05:29:17"),
    ])
    sach = bo_lam_sach.lam_sach(bang)
    assert len(sach) == 2
    assert str(sach["published_at"].dtype).startswith("datetime64")
    assert sach["published_at"].isna().sum() == 0

def test_lam_sach_bang_rong(bang_mau, bo_lam_sach):
    """Kiểm tra báo lỗi BangRongError khi đầu vào là bảng không có dòng nào"""
    with pytest.raises(BangRongError):
        bo_lam_sach.lam_sach(bang_mau.iloc[0:0])

def test_lam_sach_thieu_cot(bang_mau, bo_lam_sach):
    """Kiểm tra báo lỗi ThieuCotError khi bảng đầu vào bị thiếu cột bắt buộc"""
    with pytest.raises(ThieuCotError):
        bo_lam_sach.lam_sach(bang_mau.drop(columns=["price"]))

def test_lam_sach_cot_toan_thieu(bang_mau, bo_lam_sach):
    """Kiểm tra trường hợp một cột bắt buộc bị trống toàn bộ giá trị"""
    bang_mau["price"] = None
    sach = bo_lam_sach.lam_sach(bang_mau)
    thong_ke = bo_lam_sach.thong_ke(bang_mau, sach)
    assert len(sach) == 0
    assert thong_ke["Gia_tri_thieu"] == len(bang_mau)

def test_thong_ke_lam_sach_bat_bien(bang_mau, bo_lam_sach):
    """Kiểm tra độ chính xác của các số liệu thống kê trước và sau khi làm sạch"""
    sach = bo_lam_sach.lam_sach(bang_mau)
    assert bo_lam_sach.thong_ke(bang_mau, sach) == {
        "Gia_tri_thieu": 2,
        "Ban_ghi_trung": 1,
        "Kieu_sai": 21,
        "Danh_muc_chuan_hoa": 4,
    }

def test_thong_ke_lam_sach_khong_doi(bang_mau, bo_lam_sach):
    """Kiểm tra thống kê trả về toàn số 0 khi làm sạch lại trên bảng đã sạch"""
    sach = bo_lam_sach.lam_sach(bang_mau)
    sach_lai = bo_lam_sach.lam_sach(sach)
    thong_ke = bo_lam_sach.thong_ke(sach, sach_lai)
    assert sach_lai.equals(sach)
    assert set(thong_ke.values()) == {0}

def test_khoa_bo_dau_va_tien_to():
    """Kiểm tra hàm khóa loại bỏ dấu tiếng Việt, khoảng trắng và tiền tố tỉnh/thành phố"""
    assert ChuanHoaDiaDanh.khoa("Thành phố Hồ Chí Minh") == "hochiminh"
    assert ChuanHoaDiaDanh.khoa("Tỉnh Thanh Hóa") == "thanhhoa"
    assert ChuanHoaDiaDanh.khoa("  Đà   Nẵng ") == "danang"

def test_khoa_giu_ten_khong_co_tien_to():
    """Kiểm tra hàm khóa giữ nguyên tên địa danh không chứa tiền tố"""
    assert ChuanHoaDiaDanh.khoa("Thanh Hóa") == "thanhhoa"
    assert ChuanHoaDiaDanh.khoa("Hà Tĩnh") == "hatinh"

def test_chuan_hoa_dem_so_lan_sua():
    """Kiểm tra bộ đếm số lần tên địa danh thực sự bị thay đổi sau chuẩn hóa"""
    bo = ChuanHoaDiaDanh()
    bo.chuan_hoa("Hà Nội")
    bo.chuan_hoa("hanoi")
    assert bo.so_lan_sua == 1
    assert "so_lan_sua=1" in repr(bo)

def test_cau_hinh_thieu_khoa():
    """Kiểm tra báo lỗi CauHinhLoi khi từ điển cấu hình thiếu khóa bắt buộc"""
    thieu = dict(CAU_HINH_MAU)
    del thieu["gia_toi_da"]
    with pytest.raises(CauHinhLoi, match="gia_toi_da"):
        CauHinh(thieu)

def test_cau_hinh_sai_kieu():
    """Kiểm tra báo lỗi CauHinhLoi khi giá trị cấu hình không đúng kiểu dữ liệu"""
    sai = dict(CAU_HINH_MAU, cot_trung="province_name")
    with pytest.raises(CauHinhLoi, match="cot_trung"):
        CauHinh(sai)

def test_cau_hinh_khoang_nguoc():
    """Kiểm tra báo lỗi CauHinhLoi khi giá trị tối thiểu lớn hơn giá trị tối đa"""
    nguoc = dict(CAU_HINH_MAU, dien_tich_toi_thieu=5000)
    with pytest.raises(CauHinhLoi):
        CauHinh(nguoc)

def test_cau_hinh_tu_tep(tmp_path):
    """Kiểm tra đọc và phân tích cấu hình từ tệp yaml"""
    tep = tmp_path / "cau_hinh.yaml"
    dong = ["cot_bat_buoc: [price, area, province_name, published_at]",
            "cot_trung: [province_name, area, price]",
            "loai_nha_o: [Nha pho]",
            "gia_toi_thieu: 100",
            "gia_toi_da: 1000",
            "dien_tich_toi_thieu: 10",
            "dien_tich_toi_da: 500"]
    tep.write_text("\n".join(dong), encoding="utf-8")
    cau_hinh = CauHinh.tu_tep(tep)
    assert cau_hinh.lay("gia_toi_da") == 1000
    assert cau_hinh.lay("loai_nha_o") == ["Nha pho"]

def test_cau_hinh_khong_co_tep(tmp_path):
    """Kiểm tra báo lỗi CauHinhLoi khi đường dẫn tệp cấu hình không tồn tại"""
    with pytest.raises(CauHinhLoi):
        CauHinh.tu_tep(tmp_path / "khong_ton_tai.yaml")