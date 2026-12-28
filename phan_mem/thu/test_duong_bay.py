"""Thử phần 2. Chạy: python -m pytest"""
import random

import pytest

import drone_ao
import duong_bay
import may_chu
import tham_so as ts
from duong_bay import tim_duong
from nhan_don import DIEM, khoang_cach_m, kiem_tra_don

PTIT, BENH_VIEN, AEON, YEN_NGHIA = (d["vi_tri"] for d in DIEM[:4])


def dai(duong):
    return sum(khoang_cach_m(a, b) for a, b in zip(duong, duong[1:]))


def gan_nhat(duong, tam):
    """Đi dọc đường bay, cứ khoảng vài mét đo một lần. Cách đo này độc lập với cách tìm đường."""
    return min(khoang_cach_m(tam, [a[0] + (b[0] - a[0]) * i / 500, a[1] + (b[1] - a[1]) * i / 500])
               for a, b in zip(duong, duong[1:]) for i in range(501))


def test_khong_co_vung_cam_thi_bay_thang():
    assert tim_duong(PTIT, AEON, []) == [PTIT, AEON]


def test_vung_cam_o_xa_thi_van_bay_thang():
    assert tim_duong(PTIT, BENH_VIEN, [{"tam": AEON, "ban_kinh_m": 300}]) == [PTIT, BENH_VIEN]


@pytest.mark.parametrize("cuoi, tam", [(AEON, PTIT), (AEON, AEON)])
def test_diem_dau_hoac_cuoi_nam_trong_vung_cam_thi_khong_co_duong(cuoi, tam):
    assert tim_duong(PTIT, cuoi, [{"tam": tam, "ban_kinh_m": 200}]) is None


def test_200_ban_do_ngau_nhien_khong_lan_nao_vao_vung_cam():
    rd = random.Random(1)
    co_duong = 0
    for _ in range(200):
        dau, cuoi = rd.sample([PTIT, BENH_VIEN, AEON, YEN_NGHIA], 2)
        vung = [{"tam": [rd.uniform(20.950, 20.990), rd.uniform(105.747, 105.787)],
                 "ban_kinh_m": rd.uniform(100, 700)} for _ in range(rd.randint(1, 5))]
        duong = tim_duong(dau, cuoi, vung)
        if duong is None:
            continue
        co_duong += 1
        for v in vung:
            assert gan_nhat(duong, v["tam"]) >= v["ban_kinh_m"] + ts.CACH_VUNG_CAM_M - 1
        assert dai(duong) >= khoang_cach_m(dau, cuoi) - 1
    assert co_duong > 100


def test_don_phai_bay_vong_thi_dai_hon_bay_thang():
    kq = kiem_tra_don(0.5, PTIT, AEON)
    assert kq["nhan"] and kq["bay_km"] > kq["bay_thang_km"]


def test_khong_co_duong_thi_khong_nhan(monkeypatch):
    monkeypatch.setattr(duong_bay, "VUNG_CAM", [{"tam": AEON, "ban_kinh_m": 200}])
    kq = kiem_tra_don(0.5, PTIT, AEON)
    assert not kq["nhan"] and kq["duong"] is None and kq["phut_bay"] is None


def test_them_va_xoa_vung_cam(monkeypatch):
    monkeypatch.setattr(duong_bay, "VUNG_CAM", list(duong_bay.VUNG_CAM))
    drone_ao.drone_ve_cho_cu()      # chạy theo thứ tự nào cũng được
    web = may_chu.app.test_client()
    truoc = len(duong_bay.VUNG_CAM)
    assert web.post("/vung-cam", json={"tam": PTIT, "ban_kinh_m": 300}).status_code == 200
    assert len(duong_bay.VUNG_CAM) == truoc + 1
    assert not kiem_tra_don(0.5, PTIT, BENH_VIEN)["nhan"]
    web.delete("/vung-cam")
    assert len(duong_bay.VUNG_CAM) == truoc


@pytest.mark.parametrize("vung", [{}, {"tam": [21], "ban_kinh_m": 100}, {"tam": PTIT, "ban_kinh_m": -5}])
def test_vung_cam_sai_du_lieu(vung):
    assert may_chu.app.test_client().post("/vung-cam", json=vung).status_code == 400
