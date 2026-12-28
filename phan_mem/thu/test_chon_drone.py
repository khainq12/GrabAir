"""Thử phần 3. Chạy: python -m pytest"""
import random

import pytest

import chon_drone as cd
import duong_bay
import may_chu
import tham_so as ts
from nhan_don import DIEM, TRUNG_TAM, TU

PTIT, BENH_VIEN, AEON, YEN_NGHIA = DIEM[:4]


@pytest.fixture(autouse=True)
def khong_vung_cam_va_dat_lai(monkeypatch):
    monkeypatch.setattr(duong_bay, "VUNG_CAM", [])
    cd.dat_lai()
    yield
    cd.dat_lai()


def dat(*ds):
    cd.DRONE[:] = [{"ma": f"D{i}", "ten": f"Drone {i}", "dang_o": o["ma"], "pin": pin, "ban": ban}
                   for i, (o, pin, ban) in enumerate(ds, 1)]


def ma_chon(gui=PTIT, nhan=BENH_VIEN, kg=0.5):
    chon, _ = cd.chon_drone(gui, nhan, kg)
    return chon and chon["ma"]


def test_pin_mot_chang_tinh_tay():
    # 2 km, 1 kg: 2 x (5 + 2) + 2 = 16
    assert cd.pin_mot_chang(2, 1) == 16
    assert cd.pin_mot_chang(0, 1) == 0


def test_lay_chiec_gan_nhat():
    dat((AEON, 100, False), (PTIT, 60, False))
    assert ma_chon() == "D2"


def test_bang_nhau_thi_lay_chiec_nhieu_pin_hon():
    dat((PTIT, 60, False), (PTIT, 80, False))
    assert ma_chon() == "D2"


def test_chiec_gan_dang_ban_thi_lay_chiec_xa():
    dat((PTIT, 100, True), (BENH_VIEN, 100, False))
    assert ma_chon() == "D2"


def test_dung_muc_du_phong_thi_di_thieu_mot_chut_thi_khong():
    dat((PTIT, 100, False))
    can = cd.chon_drone(PTIT, BENH_VIEN, 0.5)[1][0]["pin_can"]
    dat((PTIT, can + ts.PIN_DU_PHONG + 0.01, False))
    assert ma_chon() == "D1"
    dat((PTIT, can + ts.PIN_DU_PHONG - 0.01, False))
    assert ma_chon() is None


def test_hang_nang_ton_pin_hon():
    can = [cd.chon_drone(PTIT, AEON, kg)[1][0]["pin_can"] for kg in (0.1, 2.5)]
    assert can[0] < can[1]


def test_300_lan_ngau_nhien_drone_duoc_chon_luon_ve_toi_trung_tam():
    rd, co = random.Random(3), 0
    for _ in range(300):
        dat(*[(rd.choice(DIEM), rd.uniform(0, 100), rd.random() < 0.3) for _ in range(5)])
        gui, nhan = rd.choice(TRUNG_TAM), rd.choice(TU)
        kg = rd.uniform(0.1, 2.5)
        chon, _ = cd.chon_drone(gui, nhan, kg)
        if not chon:
            continue
        co += 1
        drone = next(d for d in cd.DRONE if d["ma"] == chon["ma"])
        pin, cho = drone["pin"], next(d for d in DIEM if d["ma"] == drone["dang_o"])
        assert not drone["ban"]
        for toi, nang in ((gui, 0), (nhan, kg), (cd.ve_dau(nhan), 0)):     # bay lại từng chặng, trừ pin dần
            km = cd.do_dai_km(cho, toi)
            if km:
                pin -= km * (ts.PIN_MOI_KM + nang * ts.PIN_THEM_MOI_KG) + ts.PIN_LEN_XUONG
            cho = toi
        assert pin >= ts.PIN_DU_PHONG - 1e-6
    assert co > 100


def test_het_drone_thi_don_khong_nhan():
    web = may_chu.app.test_client()
    don = {"can_nang_kg": 0.5, "nguoi_gui": PTIT["vi_tri"], "nguoi_nhan": BENH_VIEN["vi_tri"]}
    assert web.post("/don", json=don).json["nhan"]
    for d in cd.DRONE:
        assert web.post("/drone", json={"ma": d["ma"], "pin": d["pin"], "ban": True}).status_code == 200
    kq = web.post("/don", json=don).json
    assert not kq["nhan"] and kq["drone"] is None
    assert [d["ten"] for d in kq["dieu_kien"] if not d["dat"]] == ["Có drone rảnh và đủ pin"]
    web.post("/drone/dat-lai")
    assert web.post("/don", json=don).json["nhan"]


@pytest.mark.parametrize("d", [{}, {"ma": "D9", "pin": 50, "ban": False}, {"ma": "D1", "pin": 120, "ban": False},
                               {"ma": "D1", "pin": 50, "ban": "co"}])
def test_sua_drone_sai_du_lieu(d):
    assert may_chu.app.test_client().post("/drone", json=d).status_code == 400
