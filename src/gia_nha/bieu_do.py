"""Ve bieu do tra loi cau hoi phan tich, luu PNG vao thu muc ket qua.

Dung matplotlib.figure.Figure (khong qua pyplot) nen nhap mo-dun khong doi backend.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from pathlib import Path

import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, LogLocator, MaxNLocator

from .cau_hinh import CauHinh
from .phan_tich import NHA, THANG_MOI_NAM, TY, PhanTichGiaNha

logger = logging.getLogger(__name__)

TRIEU = 1e6

# Bang mau: bon mau phan loai, mau nhat, mau chu, luoi
XANH, CAM, NGOC, VANG = "#257de0", "#f47230", "#00b894", "#f2a600"
XANH_NHAT, XAM = "#b6d5f8", "#9c9c9c"
CHU, CHU_PHU, LUOI = "#191919", "#666666", "#e6e6e6"

KIEU = {
    "font.size": 9,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.titlelocation": "left",
    "axes.edgecolor": "#cccccc",
    "axes.labelcolor": CHU_PHU,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": LUOI,
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
    "xtick.color": CHU_PHU,
    "ytick.color": CHU_PHU,
    "text.color": CHU,
    "legend.frameon": False,
    "legend.fontsize": 8,
    "lines.linewidth": 2,
}


def _so_thuong(*cac_truc) -> None:
    """Truc log ghi so thuong (2, 5, 10) thay vi 10^0."""
    for truc in cac_truc:
        truc.set_major_locator(LogLocator(base=10, subs=(1, 2, 3, 5, 7)))
        truc.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        truc.set_minor_formatter(FuncFormatter(lambda v, _: ""))


def _so(x: float, chu_so: int = 1) -> str:
    """Ghi so theo kieu Viet Nam: dau phay thap phan."""
    return f"{x:.{chu_so}f}".replace(".", ",")


def _nghin(n: int) -> str:
    """Ghi so nguyen theo kieu Viet Nam: dau cham ngan hang nghin."""
    return f"{n:,}".replace(",", ".")


def _ghi_chu(fig: Figure, chu: str) -> None:
    """Dong ghi chu nho o chan hinh (nguon, nguong, canh bao)."""
    fig.text(0.01, 0.005, chu, fontsize=7.5, color=CHU_PHU, ha="left", va="bottom")


class VeBieuDo:
    """Ve cac hinh tra loi cau hoi tu mot doi tuong PhanTichGiaNha."""

    def __init__(self, cau_hinh: CauHinh, phan_tich: PhanTichGiaNha) -> None:
        """Khoi tao.

        Tham so:
            cau_hinh: cau hinh doc tu cau_hinh.yaml (lay dpi).
            phan_tich: doi tuong da chuan bi du lieu, cung cap cac bang de ve.
        """
        self.cau_hinh = cau_hinh
        self.pt = phan_tich
        self.nguong = cau_hinh.so_tin_toi_thieu

    @property
    def cac_hinh(self) -> dict[str, Callable[[], Figure | None]]:
        """Ten tep (khong duoi) -> phuong thuc ve; phuong thuc tra None khi khong du so lieu.

        Tra ve:
            Tu dien ten tep -> phuong thuc ve, theo thu tu h01 den h09.
        """
        hinh = {
            "h01_gia_trung_vi_34_tinh": self.gia_trung_vi_34_tinh,
            "h02_so_nam_thu_nhap_34_tinh": self.so_nam_34_tinh,
            "h03_so_nam_tinh_cu_va_tinh_moi": self.so_nam_tinh_cu_va_tinh_moi,
            "h05_thu_nhap_va_gia": self.thu_nhap_va_gia,
            "h07_thu_hang_theo_thang": self.thu_hang_theo_thang,
            "h09_chi_so_gia_theo_thang": self.chi_so_gia_theo_thang,
        }
        if self.pt.can_chuan.du_du_lieu:
            hinh["h04_so_nam_nha_pho_chuan"] = self.so_nam_nha_pho_chuan
            hinh["h06_phan_ra_so_voi_tinh_lon"] = self.phan_ra_so_voi_tinh_lon
            hinh["h08_gia_chuan_theo_quan"] = self.gia_chuan_theo_quan
        return dict(sorted(hinh.items()))

    def ve_tat_ca(self, thu_muc_ra: str | Path) -> list[Path]:
        """Ve moi hinh du so lieu va luu PNG.

        Tham so:
            thu_muc_ra: thu muc luu hinh; tao neu chua co.

        Tra ve:
            Danh sach duong dan cac tep da luu, theo thu tu ten.
        """
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        da_luu = []
        with mpl.rc_context(KIEU):
            for ten, ve in self.cac_hinh.items():
                fig = ve()
                if fig is None:
                    logger.info("Bỏ qua hình %s: không đủ số liệu", ten)
                    continue
                tep = thu_muc / f"{ten}.png"
                fig.savefig(tep, dpi=self.cau_hinh.dpi, bbox_inches="tight", facecolor="white")
                da_luu.append(tep)
        return da_luu

    # ----- Gia va so nam thu nhap theo 34 tinh moi -----

    def _cot_ngang(self, gia_tri: pd.Series, nhan: list[str]) -> tuple[Figure, mpl.axes.Axes]:
        """Cot ngang moi tinh moi mot cot, ghi nhan o dau cot; tinh it tin to nhat."""
        du_tin = self.pt.bang_34["du_tin"].reindex(gia_tri.index)
        fig = Figure(figsize=(7.5, 0.24 * len(gia_tri) + 1.4))
        ax = fig.add_subplot()
        ax.barh(gia_tri.index, gia_tri, color=np.where(du_tin, XANH, XANH_NHAT), height=0.7)
        for y, (v, chu) in enumerate(zip(gia_tri, nhan)):
            ax.text(v, y, f" {chu}", va="center", fontsize=7, color=CHU_PHU)
        ax.set_ylabel("tỉnh mới")
        ax.grid(axis="y", visible=False)
        return fig, ax

    def gia_trung_vi_34_tinh(self) -> Figure:
        """Cot ngang gia trung vi cua tinh moi.

        Tra ve:
            Hinh de luu PNG.
        """
        b = self.pt.bang_34.sort_values("gia_trung_vi")
        gia = b["gia_trung_vi"] / TY
        nhan = [f"{_so(g)}  ({_nghin(n)} tin)" for g, n in zip(gia, b["so_tin"])]
        fig, ax = self._cot_ngang(gia, nhan)
        ax.margins(x=0.25, y=0.01)
        ax.set_xlabel("giá rao bán trung vị (tỷ đồng)")
        du = gia[b["du_tin"]]
        ax.set_title(
            f"Giá rao bán trung vị theo tỉnh mới: cao nhất / thấp nhất = "
            f"{_so(du.max() / du.min())} lần ({len(du)} tỉnh đủ tin)"
        )
        _ghi_chu(
            fig,
            f"Cột nhạt: tỉnh dưới {self.nguong} tin, không xếp hạng. "
            "Gồm ba loại nhà ở. Giá rao, không phải giá giao dịch.",
        )
        return fig

    def so_nam_34_tinh(self) -> Figure:
        """Cot ngang so nam thu nhap cua can nha gia trung vi.

        Tra ve:
            Hinh de luu PNG.
        """
        so_nam = self.pt.bang_34["so_nam_thu_nhap"].sort_values()
        fig, ax = self._cot_ngang(so_nam, [f"{v:.0f}" for v in so_nam])
        ax.margins(x=0.1, y=0.01)
        ax.set_xlabel(f"số năm thu nhập (giá trung vị / thu nhập năm {self.cau_hinh.nam_thu_nhap})")
        ax.set_title("Căn nhà giá trung vị đắt bằng bao nhiêu năm thu nhập của một lao động")
        _ghi_chu(
            fig,
            f"Cột nhạt: tỉnh dưới {self.nguong} tin. Thu nhập tỉnh mới = trung bình "
            "giản đơn các tỉnh cũ (ước tính). Không phải số năm tiết kiệm.",
        )
        return fig

    def so_nam_tinh_cu_va_tinh_moi(self) -> Figure | None:
        """Hai diem noi nhau cho moi tinh cu: so nam tinh rieng va so cua tinh moi.

        Tra ve:
            Hinh de luu PNG; None neu khong du so lieu.
        """
        dc = self.pt.doi_chieu_tinh_cu()
        dc = dc[dc["du_tin"]]
        if dc.empty:
            return None
        fig = Figure(figsize=(8, 0.26 * len(dc) + 1.5))
        ax = fig.add_subplot()
        y = np.arange(len(dc))
        ax.hlines(y, dc["so_nam_rieng"], dc["so_nam_tinh_moi"], color="#d0d0d0", lw=2)
        for cot, mau, dau, nhan in (
            ("so_nam_rieng", XANH, "o", "tỉnh cũ tính riêng"),
            ("so_nam_tinh_moi", CAM, "s", "số của tỉnh mới gán cho nó"),
        ):
            ax.scatter(dc[cot], y, color=mau, marker=dau, s=36, zorder=3, label=nhan,
                       edgecolor="white", linewidth=1)
        ax.set_yticks(y, [f"{t} → {m}" for t, m in zip(dc["ten"], dc["tinh_moi"])], fontsize=7.5)
        ax.grid(axis="y", visible=False)
        ax.set_xscale("log")
        _so_thuong(ax.xaxis)
        ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2)
        ax.set_xlabel("số năm thu nhập (trục log)")
        ax.set_ylabel("tỉnh cũ → tỉnh mới")
        lech = self.pt.tham_so["nguong_lech"] * 100
        so = int((dc["lech_so_nam_%"].abs() > lech).sum())
        ax.set_title(
            f"Số năm thu nhập: {so}/{len(dc)} tỉnh cũ lệch quá {lech:.0f}% khi lấy số tỉnh mới",
            pad=26,
        )
        _ghi_chu(
            fig,
            "Mỗi tỉnh cũ: giá trung vị và thu nhập của chính nó, so với giá trung vị "
            "và thu nhập (trung bình giản đơn) của tỉnh mới.",
        )
        return fig

    def so_nam_nha_pho_chuan(self) -> Figure:
        """So nam thu nhap mua nha pho chuan (trung vi, CI 95%) va so nam theo gia tho.

        Tra ve:
            Hinh de luu PNG.
        """
        cc = self.pt.can_chuan
        b = cc.bang_tinh(NHA).sort_values("so_nam_chuan")
        fig = Figure(figsize=(8, 0.26 * len(b) + 1.6))
        ax = fig.add_subplot()
        y = np.arange(len(b))
        ax.hlines(y, b["so_nam_ci_thap"], b["so_nam_ci_cao"], color=XANH_NHAT, lw=5, zorder=1)
        for chon, mau, chu in ((b["du_tin"], XANH, "căn chuẩn (trung vị, vạch: CI 95%)"),
                               (~b["du_tin"], XAM, "căn chuẩn, tỉnh ít tin")):
            ax.scatter(b.loc[chon, "so_nam_chuan"], y[chon], color=mau, s=30, zorder=3, label=chu)
        ax.scatter(b["so_nam_tho"], y, color=CAM, marker="|", s=120, zorder=2,
                   label="giá trung vị thô của nhà phố")
        nhan = [f"{t} ({_nghin(n)} tin)" + ("" if du else " *")
                for t, n, du in zip(b.index, b["so_tin"], b["du_tin"])]
        ax.set_yticks(y, nhan, fontsize=7.5)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel(f"số năm thu nhập của một lao động (thu nhập {self.cau_hinh.nam_thu_nhap})")
        ax.set_ylabel("tỉnh mới")
        ax.legend(loc="lower right")
        ax.set_title(f"Số năm thu nhập để mua {cc.mo_ta_can(NHA)}")
        _ghi_chu(fig, f"* dưới {cc.ts['so_tin_toi_thieu']} tin nhà phố, chấm xám. Thu nhập tỉnh "
                      "mới: trung bình giản đơn các tỉnh cũ. CI chỉ gồm sai số chọn mẫu.")
        return fig

    # ----- Vi sao chenh -----

    def thu_nhap_va_gia(self) -> Figure:
        """Thu nhap va gia trung vi: 34 tinh moi va 63 tinh cu du tin, truc log.

        Tra ve:
            Hinh de luu PNG.
        """
        b34, b63 = self.pt.bang_34, self.pt.bang_63
        du, it = b34[b34["du_tin"]], b34[~b34["du_tin"]]
        cu = b63[b63["du_tin"]]
        fig = Figure(figsize=(7.5, 5.5))
        ax = fig.add_subplot()

        def toa_do(b: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
            """Thu nhap (trieu dong/thang) va gia (ty dong)."""
            return b["thu_nhap_nam"] / THANG_MOI_NAM / TRIEU, b["gia_trung_vi"] / TY

        ax.scatter(*toa_do(cu), s=36, facecolor="none", edgecolor=CAM, linewidth=1.2, zorder=2,
                   label=f"tỉnh cũ đủ tin ({len(cu)})")
        ax.scatter(*toa_do(du), s=40, color=XANH, edgecolor="white", zorder=3,
                   label=f"tỉnh mới đủ tin ({len(du)})")
        ax.scatter(*toa_do(it), s=40, color=XANH_NHAT, edgecolor="white", zorder=3,
                   label="tỉnh mới ít tin")
        theo_gia = b34.sort_values("gia_trung_vi")
        ghi_ten = pd.concat([theo_gia.head(2), theo_gia.tail(3)])
        for ten, x, y in zip(ghi_ten.index, *toa_do(ghi_ten)):
            ax.annotate(ten, (x, y), fontsize=7.5, xytext=(-5, 3), textcoords="offset points",
                        ha="right", color=CHU_PHU)
        ax.set_xscale("log")
        ax.set_yscale("log")
        _so_thuong(ax.xaxis, ax.yaxis)
        ax.set_xlabel("thu nhập bình quân một lao động (triệu đồng/tháng, log)")
        ax.set_ylabel("giá rao bán trung vị (tỷ đồng, log)")
        ax.legend(loc="upper left")
        tq = self.pt.giai_thich.tuong_quan().set_index("pham_vi")["spearman_gia"]
        ax.set_title(
            f"Thu nhập và giá nhà theo tỉnh: Spearman {_so(tq['34 tỉnh mới đủ tin'], 2)} "
            f"(tỉnh mới), {_so(tq['63 tỉnh cũ đủ tin'], 2)} (tỉnh cũ)"
        )
        _ghi_chu(
            fig,
            "Gộp tỉnh làm mối liên hệ trông chặt hơn. Tương quan giữa các tỉnh, "
            "không nói nhân quả.",
        )
        return fig

    def phan_ra_so_voi_tinh_lon(self) -> Figure | None:
        """Cot chong: chenh log gia nha pho so voi tinh lon = co cau + thu nhap + vi tri khac.

        Tra ve:
            Hinh de luu PNG; None neu khong du so lieu.
        """
        pr, ps = self.pt.giai_thich.phan_ra()
        if pr.empty:
            return None
        tinh_lon = self.pt.tham_so["tinh_lon"][0]
        fig = Figure(figsize=(8, 0.26 * len(pr) + 1.8))
        ax = fig.add_subplot()
        y = np.arange(len(pr))
        duong, am = np.zeros(len(pr)), np.zeros(len(pr))
        # ps xep theo cung thu tu ba thanh phan: co cau, thu nhap, vi tri ngoai thu nhap
        for cot, mau, (nhan, pct) in zip(("co_cau", "thu_nhap", "vi_tri_khac"),
                                         (VANG, XANH, NGOC), ps["dong_gop_pct"].items()):
            v = pr[cot].to_numpy()
            ax.barh(y, v, left=np.where(v >= 0, duong, am), color=mau, height=0.7,
                    label=f"{nhan} ({_so(pct, 0)}% phương sai)")
            duong, am = np.where(v >= 0, duong + v, duong), np.where(v < 0, am + v, am)
        ax.scatter(pr["log_tho"], y, color=CHU, marker="D", s=14, zorder=4,
                   label="tổng: chênh log giá trung vị thô")
        ax.axvline(0, color=CHU_PHU, lw=0.8)
        ax.set_yticks(y, pr.index, fontsize=7.5)
        ax.grid(axis="y", visible=False)
        ax.legend(loc="lower right")
        ax.set_xlabel(f"log(giá {tinh_lon} / giá tỉnh) (0,69 = gấp đôi; 2,3 = gấp 10)")
        ax.set_ylabel("tỉnh mới")
        ax.set_title(f"Vì sao nhà phố ở mỗi tỉnh rẻ hơn {tinh_lon}")
        _ghi_chu(fig, "Phân rã đại số, không phải nhân quả. Phần thu nhập là hệ số mô hình × "
                      "log thu nhập, mang cả những gì đi cùng thu nhập (quy mô đô thị).")
        return fig

    def gia_chuan_theo_quan(self) -> Figure | None:
        """Gia nha pho chuan theo quan/huyen trong moi tinh moi va trung vi tinh.

        Tra ve:
            Hinh de luu PNG; None neu khong du so lieu.
        """
        cc, gt = self.pt.can_chuan, self.pt.giai_thich
        q = gt.theo_quan()
        b = cc.bang_tinh(NHA)
        b = b[b["du_tin"]].sort_values("gia_chuan")
        if q.empty or b.empty:
            return None
        fig = Figure(figsize=(10, 4.8))
        ax = fig.add_subplot()
        vi_tri = {t: i for i, t in enumerate(b.index)}
        q = q[q["tinh_moi"].isin(vi_tri)]
        ax.scatter(q["tinh_moi"].map(vi_tri), q["gia_chuan"] / TY, s=10, color=XANH, alpha=0.5,
                   label="quận/huyện")
        ax.scatter(range(len(b)), b["gia_chuan"] / TY, marker="_", s=250, color=CAM, lw=3,
                   label="trung vị tỉnh")
        ax.set_xticks(range(len(b)), b.index, rotation=60, ha="right", fontsize=7.5)
        ax.set_yscale("log")
        _so_thuong(ax.yaxis)
        ax.grid(axis="x", visible=False)
        ax.set_xlabel("tỉnh mới")
        ax.set_ylabel("giá nhà phố chuẩn (tỷ đồng, log)")
        ax.legend(loc="upper left")
        ty_le = gt.ty_le_phuong_sai()
        ax.set_title(
            f"Giá nhà phố chuẩn theo quận/huyện: quận giải thích {_so(100 * ty_le['quan'], 0)}% "
            f"phương sai, tỉnh chỉ {_so(100 * ty_le['tinh'], 0)}%"
        )
        # Tinh nao chenh giua cac quan nhieu hon chenh giua tinh dat nhat va re nhat
        giua_tinh = b["gia_chuan"].max() / b["gia_chuan"].min()
        g = q.groupby("tinh_moi")["gia_chuan"]
        trong_tinh = g.max() / g.min()
        vuot = trong_tinh[trong_tinh > giua_tinh]
        so_sanh = "; ".join(f"{t} chênh {_so(v)} lần giữa các quận" for t, v in vuot.items())
        _ghi_chu(
            fig,
            f"Quận/huyện có từ {cc.ts['so_tin_quan']} tin nhà phố. Tỉnh đắt nhất / rẻ nhất chênh "
            f"{_so(giua_tinh)} lần; tỉnh vượt mức này: {so_sanh or 'không có'}.",
        )
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        return fig

    # ----- Theo thang -----

    def thu_hang_theo_thang(self) -> Figure | None:
        """Thu hang gia theo thang va ti so max/min theo thang (63 va 34).

        Tra ve:
            Hinh de luu PNG; None neu khong du so lieu.
        """
        db = self.pt.dien_bien
        m34 = db.trung_vi_thang("tinh_moi")
        if len(m34) < 3 or m34.shape[1] < 2:
            return None
        on_dinh = db.on_dinh_theo_thang()
        thang = list(m34.columns)
        hang = m34.rank(ascending=False)
        fig = Figure(figsize=(12, 5))
        trai, phai = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.5, 1]})
        for t, h in hang.iterrows():
            cuoi = h.iloc[-1]
            noi_bat = cuoi <= 3 or cuoi >= len(hang) - 1  # ba tinh dau, hai tinh cuoi
            trai.plot(thang, h, color=XANH if noi_bat else "#c8c8c8", lw=1.8 if noi_bat else 1,
                      marker="o", ms=2.5)
            trai.annotate(t, (len(thang) - 1, cuoi), fontsize=7, va="center", xytext=(5, 0),
                          textcoords="offset points", color=CHU if noi_bat else CHU_PHU)
        trai.invert_yaxis()
        trai.yaxis.set_major_locator(MaxNLocator(integer=True))
        trai.set_ylabel("hạng giá trung vị (1 = cao nhất)")
        trai.grid(axis="x", visible=False)
        trai.set_title(f"Thứ hạng giá trung vị theo tháng ({len(hang)} tỉnh mới đủ tin mọi tháng)")
        for cot, so_tinh, mau, nhan in (
            ("ty_so_63_tinh", "so_tinh_cu", CAM, "tỉnh cũ"),
            ("ty_so_34_tinh", "so_tinh_moi", XANH, "tỉnh mới"),
        ):
            phai.plot(thang, on_dinh[cot], color=mau, marker="o", ms=3,
                      label=f"{on_dinh[so_tinh].iloc[0]} {nhan}")
        phai.set_ylim(bottom=0)
        phai.set_ylabel("giá trung vị cao nhất / thấp nhất (lần)")
        phai.legend(loc="lower left")
        phai.set_title("Tỷ số cao nhất / thấp nhất của giá trung vị")
        for ax in (trai, phai):
            ax.tick_params(axis="x", rotation=45)
            ax.set_xlabel("tháng đăng tin")
        _ghi_chu(
            fig,
            f"Chỉ đơn vị có từ {self.pt.tham_so['so_tin_toi_thieu_thang']} tin mỗi tháng. "
            "Spearman thứ hạng giữa hai tháng bất kỳ ≥ "
            f"{_so(db.spearman_giua_thang().min().min(), 2)}.",
        )
        fig.tight_layout(rect=(0, 0.04, 1, 1))
        return fig

    def chi_so_gia_theo_thang(self) -> Figure | None:
        """Chi so gia/m2: trung vi chung va chi so co dinh quan x loai nha.

        Tra ve:
            Hinh de luu PNG; None neu khong du so lieu.
        """
        cs = self.pt.dien_bien.chi_so_gia()
        if len(cs) < 2 or cs["co_dinh_quan_x_loai"].isna().all():
            return None
        fig = Figure(figsize=(8, 4.2))
        ax = fig.add_subplot()
        for cot, mau, nhan in (
            ("co_dinh_quan_x_loai", XANH, "so trong cùng quận và cùng loại nhà"),
            ("trung_vi_chung", CAM, "trung vị chung của mọi tin"),
        ):
            ax.plot(cs.index, cs[cot], color=mau, marker="o", ms=4, label=nhan)
            ax.annotate(_so(cs[cot].iloc[-1]), (len(cs) - 1, cs[cot].iloc[-1]), xytext=(7, 0),
                        textcoords="offset points", va="center", fontsize=8, color=CHU)
        ax.axhline(100, color=XAM, lw=0.8)
        ax.tick_params(axis="x", rotation=45)
        ax.set_xlabel("tháng đăng tin")
        ax.set_ylabel(f"chỉ số giá/m² rao bán ({cs.index[0]} = 100)")
        ax.legend(loc="upper left")
        ax.set_title("Giá/m² theo tháng: trung vị chung và giá trong cùng quận, cùng loại nhà")
        _ghi_chu(
            fig,
            f"Đường xanh: {int(cs['so_o'].iloc[0])} ô quận × loại nhà có từ "
            f"{self.pt.tham_so['so_tin_toi_thieu_loai']} tin mỗi tháng "
            f"({_so(cs['ty_le_tin_%'].iloc[0], 0)}% số tin), trọng số cố định.\n"
            f"Giá rao, mới {len(cs)} tháng, có Tết, chưa tách mùa vụ; không suy ra giá giao dịch "
            "hay tác động của sáp nhập. Trục tung không bắt đầu từ 0.",
        )
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        return fig


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Ve cac bieu do tra loi cau hoi va luu PNG.

    Tham so:
        df: bang du lieu da lam sach (da ghep tinh moi va thu nhap).
        thu_muc_ra: thu muc luu hinh; tao neu chua co.

    Tra ve:
        Danh sach duong dan cac tep PNG da luu.

    Ngoai le:
        BangRongError: khi df khong co dong nao (chua ghi tep nao).
        ThieuCotError: khi df thieu cot can cho phan tich (chua ghi tep nao).
    """
    cau_hinh = CauHinh.tu_tep()
    return VeBieuDo(cau_hinh, PhanTichGiaNha(cau_hinh, df)).ve_tat_ca(thu_muc_ra)
