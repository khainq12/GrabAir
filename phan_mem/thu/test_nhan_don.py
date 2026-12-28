"""Thử phần 1. Chạy: python -m pytest"""
import pytest

import may_chu
import tham_so as ts
from nhan_don import DIEM, khoang_cach_m, kiem_tra_don

PTIT, BENH_VIEN, AEON, YEN_NGHIA = (d["vi_tri"] for d in DIEM)


def rot(kq):
    return [d["ten"] for d in kq["dieu_kien"] if not d["dat"]]


def test_don_binh_thuong_thi_nhan():
    assert kiem_tra_don(0.5, PTIT, BENH_VIEN)["nhan"]


@pytest.mark.parametrize("kg, nhan", [(1.5, True), (1.51, False), (0, False), (-1, False)])
def test_can_nang(kg, nhan):
    assert kiem_tra_don(kg, PTIT, BENH_VIEN)["nhan"] is nhan


def test_nguoi_nhan_qua_xa_tu():
    xa = [BENH_VIEN[0] - 0.006, BENH_VIEN[1]]   # khoảng 670 m về phía nam
    assert rot(kiem_tra_don(0.5, PTIT, xa)) == ["Người nhận ở gần trạm hoặc tủ"]


def test_hai_dau_cung_mot_diem():
    assert rot(kiem_tra_don(0.5, PTIT, PTIT)) == ["Hai đầu là hai điểm khác nhau"]


def test_bay_qua_xa():
    assert rot(kiem_tra_don(0.5, PTIT, YEN_NGHIA)) == ["Quãng bay không quá xa"]


def test_doi_tham_so_thi_ket_qua_doi(monkeypatch):
    monkeypatch.setattr(ts, "CAN_NANG_TOI_DA_KG", 3)
    assert kiem_tra_don(2, PTIT, BENH_VIEN)["nhan"]


def test_khoang_cach_dung():
    assert khoang_cach_m([21, 105], [22, 105]) == pytest.approx(111_320)


@pytest.mark.parametrize("don", [{}, {"can_nang_kg": "abc", "nguoi_gui": PTIT, "nguoi_nhan": AEON},
                                 {"can_nang_kg": 1, "nguoi_gui": [21], "nguoi_nhan": AEON},
                                 {"can_nang_kg": 1, "nguoi_gui": [21, 105, 1], "nguoi_nhan": [21]}])
def test_don_sai_du_lieu_thi_bao_loi(don):
    assert may_chu.app.test_client().post("/don", json=don).status_code == 400
