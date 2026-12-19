"""Diem vao duy nhat cua chuong trinh.

Cach goi (tu thu muc goc kho):
    python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
    python chay.py --giai-doan nap
    python chay.py --giai-doan lam-sach
    python chay.py --giai-doan phan-tich
    python chay.py --giai-doan bieu-do
"""
from __future__ import annotations

import argparse
import json
import logging
import platform
import random
import sys
import time
from pathlib import Path

GOC = Path(__file__).resolve().parent
# Goi gia_nha nam trong src/ va khong cai bang pip, nen them src/ vao duong tim mo-dun
sys.path.insert(0, str(GOC / "src"))

# Chay bang Python ngoai .venv thi thieu thu vien: bao mot dong, khong in truy vet
try:
    import numpy as np
    import pandas as pd
    import yaml

    from gia_nha.cau_hinh import CauHinh, CauHinhLoi
    from gia_nha.lam_sach import ChuanHoaDiaDanh, ChuanHoaHuong, GhepNguon, LamSachTinRao
    from gia_nha.lop_co_so import DuLieuLoi
    from gia_nha.nap import nap_du_lieu
except ModuleNotFoundError as loi_nhap:
    sys.exit(f"[loi] Thiếu thư viện {loi_nhap.name}: hãy kích hoạt .venv "
             "rồi chạy pip install -r requirements.txt")

logger = logging.getLogger("chay")

CAC_GIAI_DOAN = ["nap", "lam-sach", "phan-tich", "bieu-do"]

# Cac khoa cap ngoai cung cua tom_tat.json, dung thu tu muc 5.4
KHOA_TOM_TAT = ["nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho",
                "so_dong_sach", "thong_ke_lam_sach", "ket_qua", "hinh", "bang", "seed",
                "phien_ban_python", "thoi_gian_chay_giay"]


class ThieuDauVaoLoi(DuLieuLoi):
    """Giai doan can tep do giai doan truoc tao ra nhung tep chua co."""


class QuyTrinh:
    """Chay tung giai doan, ghi ket qua vao data/interim, data/processed va ket_qua."""

    def __init__(self, cau_hinh: CauHinh, cau_hinh_them: dict) -> None:
        """Khoi tao quy trinh.

        Tham so:
            cau_hinh: cau hinh doc tu cau_hinh.yaml.
            cau_hinh_them: cac khoa chi chay.py dung (cot_tong_hop, tom_tat).
        """
        self.cau_hinh = cau_hinh
        self.cau_hinh_them = cau_hinh_them
        self.thu_muc_interim = GOC / cau_hinh.dau_ra["interim"]
        self.thu_muc_processed = GOC / cau_hinh.dau_ra["processed"]
        self.thu_muc_ket_qua = GOC / cau_hinh.dau_ra["ket_qua"]
        # Giu bang trong bo nho de --giai-doan tat-ca khong phai doc lai tu tep
        self._bang_nap: dict[str, pd.DataFrame] = {}
        self._sach: pd.DataFrame | None = None
        # Doi tuong PhanTichGiaNha cua giai doan phan-tich, de bieu-do dung lai khi chay tat-ca
        self._phan_tich = None
        self._tom_tat: dict = {}

    @property
    def tep_tin_rao_sach(self) -> Path:
        """Tep tin rao da lam sach, sinh o giai doan lam-sach."""
        return self.thu_muc_processed / "tin_rao_sach.parquet"

    @property
    def tep_tom_tat(self) -> Path:
        """Tep tom_tat.json trong thu muc ket qua."""
        return self.thu_muc_ket_qua / "tom_tat.json"

    def chay(self, giai_doan: str) -> None:
        """Chay mot giai doan, hoac ca bon neu giai_doan la "tat-ca".

        Tham so:
            giai_doan: mot trong "nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca".
        """
        cac_ham = {
            "nap": self.nap,
            "lam-sach": self.lam_sach,
            "phan-tich": self.phan_tich,
            "bieu-do": self.bieu_do,
        }
        cac_buoc = CAC_GIAI_DOAN if giai_doan == "tat-ca" else [giai_doan]
        for ten in cac_buoc:
            logger.info("Bắt đầu giai đoạn %s", ten)
            cac_ham[ten]()
            print(f"[xong] {ten}")

    def nap(self) -> None:
        """Doc ba nguon du lieu tho va luu ban noi lai vao data/interim."""
        self.thu_muc_interim.mkdir(parents=True, exist_ok=True)
        nguon_du_lieu = []
        for ten, duong_dan_con in self.cau_hinh.nguon.items():
            duong_dan = self.cau_hinh.thu_muc_du_lieu / duong_dan_con
            df = nap_du_lieu(GOC / duong_dan)
            logger.info("Nạp %s (%s): %d dòng, %d cột",
                        ten, duong_dan.as_posix(), len(df), df.shape[1])
            df.to_parquet(self.thu_muc_interim / f"{ten}.parquet", index=False)
            nguon_du_lieu.append({
                "ten": ten,
                "loai": duong_dan.suffix.lstrip(".") or "parquet",
                "duong_dan": duong_dan.as_posix(),
            })
            self._bang_nap[ten] = df
        self._tom_tat["nguon_du_lieu"] = nguon_du_lieu
        self._tom_tat["so_dong_tho"] = len(self._bang_nap["tin_rao"])

    def lam_sach(self) -> None:
        """Lam sach tin rao, lam sach thu nhap va bang tra, ghep ba nguon vao data/processed.

        Ngoai le:
            ThieuDauVaoLoi: khi chua chay giai doan nap.
        """
        tin_rao = self._lay_bang_nap("tin_rao")
        chuan_hoa_dia_danh = ChuanHoaDiaDanh(self.cau_hinh.bi_danh_tinh,
                                             self.cau_hinh.tien_to_tinh)
        bo_lam_sach = LamSachTinRao(self.cau_hinh, chuan_hoa_dia_danh,
                                    ChuanHoaHuong(self.cau_hinh.huong_ghep))
        # Lam sach va thong ke trong mot lan chay, khong chay lai cac buoc nhu thong_ke_lam_sach
        sach, thong_ke = bo_lam_sach.lam_sach_va_thong_ke(tin_rao)
        so_dong_tho = len(tin_rao)
        logger.info("Làm sạch tin rao: vào %d, ra %d, loại %d",
                    so_dong_tho, len(sach), so_dong_tho - len(sach))
        logger.info("Thống kê làm sạch: %s", thong_ke)

        bo_ghep = GhepNguon(self.cau_hinh, chuan_hoa_dia_danh)
        thu_nhap_sach = bo_ghep.lam_sach_thu_nhap(self._lay_bang_nap("thu_nhap"))
        tinh_tho = bo_lam_sach.doi_ten_cot(tin_rao)[self.cau_hinh.ten_cot["tinh"]]
        bang_tra_sach = bo_ghep.lam_sach_bang_tra(self._lay_bang_nap("bang_tra"), tinh_tho)
        del tinh_tho
        # Bang tho khong con dung toi; bo khoi bo nho truoc khi ghep va ghi tep
        del tin_rao
        self._bang_nap.pop("tin_rao")
        da_ghep = bo_ghep.ghep(sach, thu_nhap_sach, bang_tra_sach)

        self.thu_muc_processed.mkdir(parents=True, exist_ok=True)
        da_ghep.to_parquet(self.tep_tin_rao_sach, index=False)
        thu_nhap_sach.to_parquet(self.thu_muc_processed / "thu_nhap_sach.parquet", index=False)
        bang_tra_sach.to_parquet(self.thu_muc_processed / "bang_tra_sach.parquet", index=False)
        # Khong giu bang ghep trong bo nho: doc lai tep parquet (duoi 1 giay) cho cot chuoi kieu
        # Arrow, nhom nhanh hon nhieu so voi cot object o giai doan phan-tich
        self._sach = None
        self._tom_tat["so_dong_tho"] = so_dong_tho
        self._tom_tat["so_dong_sach"] = len(da_ghep)
        self._tom_tat["thong_ke_lam_sach"] = thong_ke

    def phan_tich(self) -> None:
        """Tong hop va tra loi cau hoi, ghi cac bang vao ket_qua/bang.

        Ngoai le:
            ThieuDauVaoLoi: khi chua chay giai doan lam-sach.
        """
        # Nhap o day de giai doan nap, lam-sach van chay khi phan_tich.py chua viet xong
        from gia_nha.phan_tich import PhanTichGiaNha

        sach = self._doc_bang_sach()
        phan_tich = PhanTichGiaNha(self.cau_hinh, sach, self._ten_tinh_cu())
        self._phan_tich = phan_tich
        theo = self.cau_hinh_them["cot_tong_hop"]
        cac_bang = {"b01_tong_hop": phan_tich.tong_hop(theo), **phan_tich.cac_bang()}
        thu_muc_bang = self.thu_muc_ket_qua / "bang"
        thu_muc_bang.mkdir(parents=True, exist_ok=True)
        cac_tep = []
        for ten, bang in cac_bang.items():
            tep = thu_muc_bang / f"{ten}.csv"
            # Bang co chi so co nghia (tinh, thang...) thi giu chi so;
            # utf-8-sig de Excel doc dung dau
            giu_chi_so = not isinstance(bang.index, pd.RangeIndex)
            bang.to_csv(tep, index=giu_chi_so, encoding="utf-8-sig")
            cac_tep.append(self._duong_dan_tuong_doi(tep))
            logger.info("Bảng %s: vào %d tin, ra %d dòng", ten, len(sach), len(bang))

        self._tom_tat["ket_qua"] = phan_tich.tra_loi()
        self._tom_tat["bang"] = cac_tep

    def bieu_do(self) -> None:
        """Ve bieu do tu bang sach vao ket_qua/hinh.

        Ngoai le:
            ThieuDauVaoLoi: khi chua chay giai doan lam-sach.
        """
        from gia_nha.bieu_do import VeBieuDo
        from gia_nha.phan_tich import PhanTichGiaNha

        thu_muc_hinh = self.thu_muc_ket_qua / "hinh"
        phan_tich = self._phan_tich  # tat-ca: dung lai cac bang da tinh o phan-tich
        if phan_tich is None:
            phan_tich = PhanTichGiaNha(self.cau_hinh, self._doc_bang_sach(), self._ten_tinh_cu())
        cac_hinh = VeBieuDo(self.cau_hinh, phan_tich).ve_tat_ca(thu_muc_hinh)
        logger.info("Vẽ %d biểu đồ", len(cac_hinh))
        self._tom_tat["hinh"] = [self._duong_dan_tuong_doi(h) for h in cac_hinh]

    def ghi_tom_tat(self, thoi_gian_giay: float) -> None:
        """Ghi ket_qua/tom_tat.json, giu lai phan cua cac giai doan khong chay lan nay.

        Tham so:
            thoi_gian_giay: thoi gian chay lan nay, tinh bang giay.
        """
        cu = {}
        if self.tep_tom_tat.is_file():
            cu = json.loads(self.tep_tom_tat.read_text(encoding="utf-8"))
        thong_tin = self.cau_hinh_them["tom_tat"]
        moi = {
            "nhom": thong_tin["nhom"],
            "thanh_vien": thong_tin["thanh_vien"],
            "cau_hoi": thong_tin["cau_hoi"],
            "seed": self.cau_hinh.seed,
            "phien_ban_python": platform.python_version(),
            "thoi_gian_chay_giay": round(thoi_gian_giay, 1),
        }
        tom_tat = {khoa: moi.get(khoa, self._tom_tat.get(khoa, cu.get(khoa)))
                   for khoa in KHOA_TOM_TAT}
        self.thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
        self.tep_tom_tat.write_text(
            json.dumps(tom_tat, ensure_ascii=False, indent=2, default=_doi_sang_json),
            encoding="utf-8",
        )

    def _doc_tep(self, tep: Path, giai_doan_truoc: str) -> pd.DataFrame:
        """Doc tep parquet do giai doan truoc tao; bao loi ro rang neu chua co."""
        if not tep.is_file():
            raise ThieuDauVaoLoi(
                f"Chưa có {self._duong_dan_tuong_doi(tep)}; "
                f"hãy chạy --giai-doan {giai_doan_truoc} trước"
            )
        return pd.read_parquet(tep)

    def _lay_bang_nap(self, ten: str) -> pd.DataFrame:
        """Lay bang cua mot nguon trong bo nho, neu chua co thi doc tu data/interim."""
        if ten not in self._bang_nap:
            self._bang_nap[ten] = self._doc_tep(self.thu_muc_interim / f"{ten}.parquet", "nap")
        return self._bang_nap[ten]

    def _doc_bang_sach(self) -> pd.DataFrame:
        """Lay bang sach trong bo nho, neu chua co thi doc tu data/processed."""
        if self._sach is None:
            self._sach = self._doc_tep(self.tep_tin_rao_sach, "lam-sach")
        return self._sach

    def _ten_tinh_cu(self) -> pd.Series | None:
        """Ten co dau cua tinh cu theo khoa, lay tu bang thu nhap sach (giai doan lam-sach ghi).

        Khong co tep thi tra ve None, phan tich dung khoa tinh cu thay cho ten.
        """
        tep = self.thu_muc_processed / "thu_nhap_sach.parquet"
        if not tep.exists():
            logger.info("Không thấy %s, bảng và hình ghi khóa tỉnh cũ", tep.name)
            return None
        thu_nhap = pd.read_parquet(tep, columns=["tinh_cu", "ten_tinh"])
        return thu_nhap.drop_duplicates("tinh_cu").set_index("tinh_cu")["ten_tinh"]

    @staticmethod
    def _duong_dan_tuong_doi(duong_dan: Path) -> str:
        """Doi duong dan thanh chuoi tuong doi tu goc kho, dang data/raw/..."""
        day_du = Path(duong_dan).resolve()
        if day_du.is_relative_to(GOC):
            return day_du.relative_to(GOC).as_posix()
        return day_du.as_posix()


def _doi_sang_json(gia_tri: object) -> object:
    """Doi so cua numpy/pandas sang so Python de json ghi duoc."""
    if hasattr(gia_tri, "item"):
        return gia_tri.item()
    return str(gia_tri)


def _doc_cau_hinh_them(tep: Path) -> dict:
    """Doc hai khoa chi chay.py dung: cot_tong_hop va tom_tat.

    Ngoai le:
        CauHinhLoi: khi thieu khoa.
    """
    du_lieu = yaml.safe_load(tep.read_text(encoding="utf-8"))
    for khoa in ("cot_tong_hop", "tom_tat"):
        if khoa not in du_lieu:
            raise CauHinhLoi(f"{tep.name} thiếu khóa {khoa}")
    thieu = {"nhom", "thanh_vien", "cau_hoi"} - set(du_lieu["tom_tat"])
    if thieu:
        raise CauHinhLoi(f"{tep.name}: khóa tom_tat thiếu {', '.join(sorted(thieu))}")
    return du_lieu


def _cai_nhat_ky(thu_muc_ket_qua: Path) -> None:
    """Ghi nhat ky lan chay nay vao ket_qua/nhat_ky.log (ghi de lan truoc)."""
    thu_muc_ket_qua.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=thu_muc_ket_qua / "nhat_ky.log",
        filemode="w",
        encoding="utf-8",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        force=True,
    )
    # matplotlib ghi nhieu dong INFO khong lien quan; chi giu canh bao
    logging.getLogger("matplotlib").setLevel(logging.WARNING)


def _doc_tham_so(cac_tham_so: list[str] | None = None) -> argparse.Namespace:
    """Doc tham so dong lenh; gia tri --giai-doan sai thi argparse thoat voi ma 2."""
    bo_doc = argparse.ArgumentParser(description="Chạy quy trình phân tích giá nhà.")
    bo_doc.add_argument("--giai-doan", required=True, choices=CAC_GIAI_DOAN + ["tat-ca"])
    bo_doc.add_argument("--cau-hinh", default="cau_hinh.yaml")
    return bo_doc.parse_args(cac_tham_so)


def main(cac_tham_so: list[str] | None = None) -> int:
    """Chay chuong trinh.

    Tham so:
        cac_tham_so: tham so dong lenh; None thi lay tu sys.argv.

    Tra ve:
        0 neu chay xong, 1 neu loi du lieu hoac cau hinh, 2 neu loi khac.
    """
    tham_so = _doc_tham_so(cac_tham_so)
    # Loi xay ra truoc khi cai nhat ky thi khong de logging tu in ra man hinh
    logger.addHandler(logging.NullHandler())
    bat_dau = time.perf_counter()
    try:
        tep_cau_hinh = Path(tham_so.cau_hinh)
        if not tep_cau_hinh.is_absolute():  # duong dan tuong doi tinh tu goc kho
            tep_cau_hinh = GOC / tep_cau_hinh
        cau_hinh = CauHinh.tu_tep(tep_cau_hinh)
        cau_hinh_them = _doc_cau_hinh_them(tep_cau_hinh)
        quy_trinh = QuyTrinh(cau_hinh, cau_hinh_them)
        _cai_nhat_ky(quy_trinh.thu_muc_ket_qua)
        logger.info("Chạy --giai-doan %s, cấu hình %s", tham_so.giai_doan, tham_so.cau_hinh)
        random.seed(cau_hinh.seed)
        np.random.seed(cau_hinh.seed)

        quy_trinh.chay(tham_so.giai_doan)
        quy_trinh.ghi_tom_tat(time.perf_counter() - bat_dau)
    except (DuLieuLoi, CauHinhLoi) as loi:
        logger.error("%s: %s", type(loi).__name__, loi)
        print(f"[loi] {type(loi).__name__}: {loi}", file=sys.stderr)
        return 1
    except Exception as loi:  # loi chua luong truoc: ghi truy vet vao nhat ky, khong in ra
        logger.exception("Lỗi không lường trước")
        print(f"[loi] {type(loi).__name__}: {loi} (chi tiết trong ket_qua/nhat_ky.log)",
              file=sys.stderr)
        return 2
    logger.info("Xong sau %.1f giây", time.perf_counter() - bat_dau)
    return 0


if __name__ == "__main__":
    sys.exit(main())
