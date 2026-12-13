# src/gia_nha/nap.py
"""Ba lop doc nguon va ham cong khai nap_du_lieu."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from .cau_hinh import CauHinh, CauHinhLoi
from .lam_sach import ChuanHoaDiaDanh
from .lop_co_so import DinhDangLoi, NguonDuLieu, ThieuCotError


class NguonParquet(NguonDuLieu):
    """Doc va noi doc cac phan shard_*.parquet cua tin rao, chi lay cot trong cot_tin_rao."""

    COT_BAT_BUOC = ("description", "property_type_name", "province_name", "district_name",
                    "ward_name", "street_name", "project_name", "price", "area",
                    "bedroom_count", "published_at")

    def __init__(self, duong_dan: str | Path, cot: list[str] | None = None) -> None:
        """Khoi tao nguon du lieu Parquet va kiem tra cac cot bat buoc.

        Tham so:
            duong_dan: duong dan toi tep .parquet hoac thu muc chua cac tep .parquet.
            cot: danh sach ten cot can nap; mac dinh lay tu cau_hinh.cot_tin_rao.

        Ngoai le:
            CauHinhLoi: khi danh sach cot thieu it nhat mot cot trong COT_BAT_BUOC.
        """
        super().__init__(duong_dan)
        self.cot = list(cot) if cot is not None else list(CauHinh.tu_tep().cot_tin_rao)
        thieu = set(self.COT_BAT_BUOC) - set(self.cot)
        if thieu:
            raise CauHinhLoi(f"cot_tin_rao thieu cot ma goi can: {sorted(thieu)}")

    @classmethod
    def nhan_ra(cls, duong_dan: Path) -> bool:
        """Kiem tra duong dan co phai nguon Parquet hop le hay khong.

        Tham so:
            duong_dan: duong dan tep hoac thu muc can kiem tra.

        Tra ve:
            True neu la tep .parquet hoac thu muc co it nhat mot tep .parquet; nguoc lai False.
        """
        if duong_dan.is_file():
            return duong_dan.suffix.lower() == ".parquet"
        if duong_dan.is_dir():
            return any(duong_dan.glob("*.parquet"))
        return False

    def _doc_mot_tep(self, tep: Path) -> pd.DataFrame:
        """Doc mot tep Parquet, chi lay cac cot co that trong tep.

        Tham so:
            tep: duong dan tep .parquet.

        Tra ve:
            Bang du lieu cua tep, gom cac cot trong `self.cot` ma tep co.

        Ngoai le:
            ThieuCotError: khi tep thieu cot trong COT_BAT_BUOC (ghi ro ten tep va ten cot).
        """
        # Xem ten cot trong tep truoc, vi read_parquet(columns=...) gap cot thieu se bao loi
        # cua pyarrow chu khong phai ThieuCotError.
        cot_trong_tep = pq.read_schema(tep).names
        thieu = [c for c in self.COT_BAT_BUOC if c not in cot_trong_tep]
        if thieu:
            raise ThieuCotError(f"{tep.as_posix()} thieu cot bat buoc: {', '.join(thieu)}")
        cot_doc = [c for c in self.cot if c in cot_trong_tep]
        return pd.read_parquet(tep, columns=cot_doc)

    def _doc_tho(self) -> pd.DataFrame:
        """Doc cac tep Parquet theo thu tu ten va noi thanh mot bang du lieu.

        Tra ve:
            Bang du lieu gom cac cot trong `self.cot`,
            hoac bang rong neu khong co tep shard_*.parquet.

        Ngoai le:
            ThieuCotError: khi mot tep thieu cot bat buoc.
        """
        if self.duong_dan.is_dir():
            tep = sorted(self.duong_dan.glob("shard_*.parquet"))  # tin rao tho
        else:
            tep = [self.duong_dan]
        if not tep:  # thu muc co .parquet nhung khong co shard_*: de doc() bao BangRongError
            return pd.DataFrame(columns=self.cot)
        cac_phan = [self._doc_mot_tep(t) for t in tep]
        return pd.concat(cac_phan, ignore_index=True)


class NguonJsonStat(NguonDuLieu):
    """Doc bang thu nhap JSON-stat cua Cuc Thong ke thanh bang doc: mot dong mot tinh-nam."""

    COT_BAT_BUOC = ("ten_tinh", "nam", "la_so_bo", "thu_nhap_nghin_dong")

    @classmethod
    def nhan_ra(cls, duong_dan: Path) -> bool:
        """Kiem tra duong dan co phai tep JSON-stat xuat tu PX-Web hay khong.

        Tham so:
            duong_dan: duong dan tep can kiem tra.

        Tra ve:
            True neu la tep .json hop le co khoa cap ngoai 'dataset'; nguoc lai False.
        """
        if not (duong_dan.is_file() and duong_dan.suffix.lower() == ".json"):
            return False
        try:
            with open(duong_dan, encoding="utf-8") as f:
                du_lieu = json.loads(f.read().rstrip("\x00"))
        except (OSError, ValueError):
            return False
        return isinstance(du_lieu, dict) and "dataset" in du_lieu

    @staticmethod
    def tach_nam(nhan: str) -> tuple[int, bool]:
        """Tach nhan nam cua PX-Web thanh so nam va co so bo.

        Tham so:
            nhan: nhan nam, vi du "2024" hoac "So bo 2025".

        Tra ve:
            Cap (nam, la_so_bo), vi du (2025, True).

        Ngoai le:
            DinhDangLoi: khi nhan khong chua nam bon chu so.
        """
        kq = re.search(r"\d{4}", nhan)
        if kq is None:
            raise DinhDangLoi(f"Nhan nam khong chua nam bon chu so: {nhan!r}")
        thuong = nhan.lower()
        la_so_bo = "sơ bộ" in thuong or "so bo" in thuong
        return int(kq.group()), la_so_bo

    def _doc_tho(self) -> pd.DataFrame:
        """Doc tep JSON-stat va trai phang gia tri theo chieu tinh va nam thanh bang doc.

        Tra ve:
            Bang du lieu gom cac cot trong `COT_BAT_BUOC`,
            voi `thu_nhap_nghin_dong` kieu float64.

        Ngoai le:
            DinhDangLoi: khi `dataset.dimension.id` khong dung thu tu
                hoac kich thuoc `value` khong khop.
        """
        with open(self.duong_dan, encoding="utf-8") as f:
            noi_dung = f.read().rstrip("\x00")
        ds = json.loads(noi_dung).get("dataset", {})
        if ds.get("dimension", {}).get("id") != ["Tỉnh/Thành phố", "Năm"]:
            raise DinhDangLoi(
                f"{self!r}: dataset.dimension.id khong phai ['Tỉnh/Thành phố', 'Năm']"
            )
        # Trai phang value theo dimension.id, tach nam cho nhan nam,
        # roi chuyen sang so bang to_numeric(errors="coerce")
        thu_tu = {}
        for ten in ("Tỉnh/Thành phố", "Năm"):
            cat = ds["dimension"][ten]["category"]
            chi_so = cat["index"]
            ma = list(chi_so) if isinstance(chi_so, list) else sorted(chi_so, key=chi_so.get)
            nhan = cat.get("label", {})
            thu_tu[ten] = [nhan.get(m, m) for m in ma]

        cac_tinh = thu_tu["Tỉnh/Thành phố"]
        cac_nam = [self.tach_nam(n) for n in thu_tu["Năm"]]
        gia_tri = ds.get("value", [])
        so_o_can = len(cac_tinh) * len(cac_nam)
        if len(gia_tri) != so_o_can:
            raise DinhDangLoi(
                f"{self!r}: so o gia_tri {len(gia_tri)} khong bang so tinh x so nam {so_o_can}"
            )

        dong = []
        so_luong_nam = len(cac_nam)
        for i, tinh in enumerate(cac_tinh):
            for j, (nam, so_bo) in enumerate(cac_nam):
                chi_so = i * so_luong_nam + j
                dong.append((tinh, nam, so_bo, gia_tri[chi_so]))

        df = pd.DataFrame(dong, columns=list(self.COT_BAT_BUOC))
        df["thu_nhap_nghin_dong"] = pd.to_numeric(
            df["thu_nhap_nghin_dong"], errors="coerce"
        ).astype("float64")
        return df


class NguonBangTra(NguonDuLieu):
    """Doc converter_2025.json thanh bang khoa_tinh_cu, khoa_tinh_moi (63 dong)."""

    COT_BAT_BUOC = ("khoa_tinh_cu", "khoa_tinh_moi")

    def __init__(self, duong_dan: str | Path, tien_to: list[str] | None = None) -> None:
        """Khoi tao nguon bang tra va lay danh sach tien to ten tinh can bo.

        Tham so:
            duong_dan: duong dan tep converter_2025.json.
            tien_to: cac tien to bo khi tao khoa tinh; mac dinh lay tu cau_hinh.tien_to_tinh.
        """
        super().__init__(duong_dan)
        if tien_to is None:
            tien_to = CauHinh.tu_tep().tien_to_tinh
        self.tien_to = tuple(tien_to)

    @classmethod
    def nhan_ra(cls, duong_dan: Path) -> bool:
        """Kiem tra duong dan co phai tep bang tra chua khoa DICT_PROVINCE hay khong.

        Tham so:
            duong_dan: duong dan tep can kiem tra.

        Tra ve:
            True neu la tep .json hop le chua khoa 'DICT_PROVINCE'; nguoc lai False.
        """
        if not (duong_dan.is_file() and duong_dan.suffix.lower() == ".json"):
            return False
        try:
            with open(duong_dan, encoding="utf-8") as f:
                du_lieu = json.loads(f.read().rstrip("\x00"))
        except (OSError, ValueError):
            return False
        return isinstance(du_lieu, dict) and "DICT_PROVINCE" in du_lieu

    def _doc_tho(self) -> pd.DataFrame:
        """Dao cau truc DICT_PROVINCE thanh bang anh xa khoa tinh cu sang khoa tinh moi.

        Tra ve:
            Bang du lieu gom hai cot `khoa_tinh_cu` va `khoa_tinh_moi`.
        """
        with open(self.duong_dan, encoding="utf-8") as f:
            tu_dien = json.loads(f.read().rstrip("\x00"))["DICT_PROVINCE"]

        dong = []
        for moi, ds_cu in tu_dien.items():
            khoa_moi = ChuanHoaDiaDanh.khoa(moi, self.tien_to)
            for cu in ds_cu:
                khoa_cu = ChuanHoaDiaDanh.khoa(cu, self.tien_to)
                dong.append((khoa_cu, khoa_moi))

        return pd.DataFrame(dong, columns=list(self.COT_BAT_BUOC))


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
