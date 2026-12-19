"""Cấu hình chung cho pytest.

Gói gia_nha không được cài bằng pip, nên đưa src/ vào sys.path
để các tệp kiểm thử import được gia_nha. pytest tự nạp tệp này
trước mọi tệp kiểm thử.
"""
import dataclasses
import sys
from pathlib import Path

import pytest

THU_MUC_GOC = Path(__file__).resolve().parents[1]
THU_MUC_SRC = THU_MUC_GOC / "src"

if str(THU_MUC_SRC) not in sys.path:
    sys.path.insert(0, str(THU_MUC_SRC))

from gia_nha.cau_hinh import CauHinh


@pytest.fixture
def cfg():
    """cau_hinh.yaml thật, chỉ hạ số tin tối thiểu vì tệp mẫu có 8 dòng."""
    return dataclasses.replace(CauHinh.tu_tep(), so_tin_toi_thieu=1)


@pytest.fixture(autouse=True)
def dung_cfg_kiem_thu(monkeypatch, cfg):
    """Hàm nào gọi CauHinh.tu_tep() (tong_hop, tra_loi_cau_hoi, ve_bieu_do...) cũng nhận cfg."""
    monkeypatch.setattr(CauHinh, "tu_tep", classmethod(lambda cls, *a, **k: cfg))


@pytest.fixture
def df_mau(cfg):
    """8 dòng của Mốc kiểm IV.3, nạp theo đúng nhánh mã chay.py dùng."""
    # import tại đây để các kiểm thử khác vẫn chạy được khi nap.py chưa viết xong
    from gia_nha import nap_du_lieu

    return nap_du_lieu(cfg.thu_muc_du_lieu_mau / cfg.nguon["tin_rao"])


@pytest.fixture
def cfg_nho(cfg, monkeypatch):
    """Cấu hình hạ các ngưỡng số tin cho vừa bảng mẫu 60 dòng."""
    phan_tich = {
        **cfg.phan_tich,
        "so_tin_toi_thieu_loai": 2,
        "so_tin_toi_thieu_thang": 2,
    }
    nho = dataclasses.replace(cfg, so_tin_toi_thieu=1, phan_tich=phan_tich)
    monkeypatch.setattr(CauHinh, "tu_tep", classmethod(lambda cls, *a, **k: nho))
    return nho
