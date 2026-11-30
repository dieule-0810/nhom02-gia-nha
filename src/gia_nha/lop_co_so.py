# src/gia_nha/lop_co_so.py, ma mau, chep nguyen
"""Lop truu tuong va cac lop ngoai le dung chung cho ca goi."""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class DuLieuLoi(Exception):
    """Ngoai le goc cua nhom; moi loi du lieu chu dong phat ra deu thuoc lop nay."""




class ThieuCotError(DuLieuLoi):
    """Bang thieu mot hoac nhieu cot bat buoc."""




class BangRongError(DuLieuLoi):
    """Bang khong co dong nao o cho can it nhat mot dong."""




class DinhDangLoi(DuLieuLoi):
    """Tep khong thuoc loai nguon nao ma goi doc duoc."""




class KhoaKhongKhopError(DuLieuLoi):
    """Bang ben phai trung khoa, hoac ti le dong khong ghep duoc vuot nguong."""

