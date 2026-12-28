"""Thử luồng: shipper lấy hàng ở cửa hàng -> trung tâm -> drone -> tủ. Chạy: python -m pytest"""
import random

import pytest

import chon_drone as cd
import csdl
import drone_ao as da
import duong_bay
import may_chu
import nhan_don
import tham_so as ts
from nhan_don import DIEM, TRUNG_TAM, TU, kiem_tra_don
from test_ket_noi import CapNoi, dat_lai, don_mau, goi  # noqa: F401

CUA_HANG, AEON = [20.9735, 105.7895], [20.9880, 105.7520]


def don():
    return csdl.don_gan_day(1)[0]


def drone_cho():
    return next(m for m in cd.DRONE if m["don"])


def test_chon_trung_tam_gan_va_cong_dung_thoi_gian():
    k = kiem_tra_don(0.5, CUA_HANG, AEON)
    assert k["nhan"] and k["noi_gui"]["ten"] == "Trung tâm PTIT" and k["noi_nhan"]["ten"] == "Tủ AEON Mall"
    assert k["phut_shipper"] == pytest.approx(k["km_shipper"] / ts.TOC_DO_XE_MAY_KMH * 60 + ts.PHUT_NHAN_HANG, abs=0.1)
    assert k["phut_tong"] == pytest.approx(k["phut_shipper"] + k["phut_bay"], abs=0.11)
    assert kiem_tra_don(0.5, [20.9600, 105.7640], AEON)["noi_gui"]["ten"] == "Trung tâm Văn Phú"


def test_500_don_ngau_nhien_luon_chon_trung_tam_nhanh_nhat():
    rd, nhan = random.Random(8), 0
    for _ in range(500):
        ch, tu = [rd.uniform(20.945, 20.995), rd.uniform(105.735, 105.8)], rd.choice(TU)
        k = kiem_tra_don(0.5, ch, tu["vi_tri"])
        phut = []
        for tt in TRUNG_TAM:                                        # tính lại từng trung tâm theo cách riêng
            xe, bay = nhan_don.khoang_cach_m(ch, tt["vi_tri"]) * 1.3 / 1000, cd.do_dai_km(tt, tu)
            if xe <= 3 and bay is not None and bay <= 5:
                phut.append(xe / 15 * 60 + 2 + bay * 1000 / 12 / 60 + 2)
        assert k["nhan"] == bool(phut) and (not phut or k["phut_tong"] == pytest.approx(min(phut), abs=0.11))
        nhan += k["nhan"]
    assert 100 < nhan < 500


def test_trung_tam_gan_bi_chan_thi_sang_noi_khac():
    ch, benh_vien = [20.9690, 105.7770], TU[0]["vi_tri"]            # ở giữa PTIT và Văn Phú
    dau = kiem_tra_don(0.5, ch, benh_vien)["noi_gui"]
    duong_bay.VUNG_CAM.append({"tam": dau["vi_tri"], "ban_kinh_m": 150})
    k = kiem_tra_don(0.5, ch, benh_vien)
    assert k["nhan"] and k["noi_gui"] is not dau


def test_cua_hang_xa_moi_trung_tam_thi_khong_nhan():
    k = kiem_tra_don(0.5, [20.9480, 105.7950], TU[0]["vi_tri"])
    assert [d["ten"] for d in k["dieu_kien"] if not d["dat"]] == ["Cửa hàng ở gần một trung tâm"]


def test_drone_khong_cat_canh_khi_shipper_chua_toi(monkeypatch):
    monkeypatch.setattr(ts, "SHIPPER_AO", False)                    # như chạy thật: phải có người bấm nút
    goi("POST", "/don", don_mau())
    m, web = drone_cho(), may_chu.app.test_client()
    cho, so = m["vi_tri"], don()["so"]
    for _ in range(200):
        da.nhich(m, 30)
    tt = web.get("/trang-thai").json
    assert m["vi_tri"] == cho and don()["trang_thai"] == "Shipper đang lấy hàng" and m["pin"] == 100   # chờ thì được sạc
    assert tt["drone"][0]["cho_hang"] and "chờ shipper" in tt["drone"][0]["mo_ta"] and tt["drone"][0]["shipper"]
    assert web.post(f"/don/{so}/toi-trung-tam").status_code == 200
    assert web.post(f"/don/{so}/toi-trung-tam").status_code == 400  # bấm hai lần
    assert don()["trang_thai"] == "Đang đi giao" and web.get("/trang-thai").json["drone"][0]["shipper"] is None
    while m["chang"]:
        da.nhich(m, 5)
    assert don()["trang_thai"] == "Chờ lấy"
    assert csdl.hoi("SELECT cua_hang_vi_do AS v, trung_tam_luc AS l FROM don_hang")[0]["v"] == don_mau()["noi_gui"][0]


def test_drone_that_chi_nhan_viec_bay_khi_da_co_hang(monkeypatch):
    monkeypatch.setattr(ts, "SHIPPER_AO", False)
    n = CapNoi("D1")
    n.nhip()
    for m in cd.DRONE:
        m["ban"] = m["ma"] != "D1"
    assert goi("POST", "/don", don_mau()).status_code == 201
    for _ in range(200):
        n.nhip()
    assert not n.may.dang_bay and n.ct.chang is None                # máy chủ chưa giao chặng nào
    assert da.hang_toi_trung_tam(don()["so"]) is None
    for _ in range(3000):
        n.nhip()
        if not n.drone["chang"]:
            break
    assert don()["trang_thai"] == "Chờ lấy"


def test_huy_luc_shipper_dang_lay_hang():
    goi("POST", "/don", don_mau())
    m, so = drone_cho(), don()["so"]
    da.nhich(m, 30)
    assert goi("POST", "/don/A1/huy", {}).status_code == 200
    assert don()["trang_thai"] == "Đã huỷ" and not m["ban"] and not m["chang"]
    assert da.hang_toi_trung_tam(so)                                # shipper tới sau khi huỷ thì drone không bay


def test_bat_lai_may_chu_thi_huy_don_shipper_dang_lay():
    goi("POST", "/don", don_mau())
    da.khoi_dong()
    assert don()["trang_thai"] == "Đã huỷ" and csdl.o_trong("T1") == 1      # ô tủ được trả lại


def test_hoi_thu_tra_du_thoi_gian_va_trung_tam():
    k = goi("POST", "/hoi-thu", don_mau()).json
    assert k["phut"] == pytest.approx(k["phut_shipper"] + k["phut_bay"], abs=0.11) and k["trung_tam"] == "Trung tâm PTIT"


def test_drone_o_xa_thi_bao_dung_gio():
    for m in cd.DRONE:
        m["ban"], m["pin"] = m["ma"] != "D4", 100                   # chỉ còn chiếc ở Dương Nội, phải bay về PTIT
    hen = goi("POST", "/hoi-thu", don_mau()).json
    assert hen["phut"] > hen["phut_shipper"] + hen["phut_bay"] + 1
    goi("POST", "/don", don_mau())
    m = drone_cho()
    while m["chang"]:
        da.nhich(m, 1)
    assert don()["phut_giao"] == pytest.approx(hen["phut"], abs=0.2)


def test_trung_tam_khong_co_o_tu():
    ma = {o["ma_diem"] for o in may_chu.app.test_client().get("/trang-thai").json["o_tu"]}
    assert ma == {d["ma"] for d in DIEM if d["loai"] == "tu"}
    assert may_chu.app.test_client().post("/mo-tu", json={"tu": "T0", "ma": "GA-1"}).status_code == 400
