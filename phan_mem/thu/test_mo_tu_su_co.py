"""Thử phần 5. Chạy: python -m pytest"""
import random
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import cv2
import numpy as np
import pyodbc
import pytest

import chon_drone as cd
import csdl
import drone_ao as da
import duong_bay
import may_chu
import mo_tu
import tan_nha
import tham_so as ts
from nhan_don import TRUNG_TAM, TU, khoang_cach_m
from test_drone_ao import AEON, BENH_VIEN, PTIT, bay_het, dat_don, dat_lai, don_cuoi  # noqa: F401


def giao_xong(gui=PTIT, nhan=BENH_VIEN):
    drone, _ = dat_don(gui, nhan)
    bay_het(drone)
    return don_cuoi()


def bay_ra(drone, giay=200):
    if drone["don"]["cho_hang"] > 0:        # bỏ qua lúc chờ shipper, tính giây từ khi drone có hàng
        da.hang_toi_trung_tam(drone["don"]["so"])
    for _ in range(giay):
        da.nhich(drone, 1)


# ---- Mở tủ ----
def test_quet_dung_thi_mo_dung_o_va_chi_mot_lan():
    don = giao_xong()
    kq = mo_tu.mo("T1", don["ma_qr"])
    assert kq["mo"] and kq["so_o"] == don["so_o"]
    assert don_cuoi()["trang_thai"] == "Đã lấy"
    assert not mo_tu.mo("T1", don["ma_qr"])["mo"]


def test_hai_don_cung_tu_thi_hai_o_khac_nhau_quet_ma_nao_mo_o_do():
    a, b = giao_xong(), giao_xong()
    assert a["so_o"] != b["so_o"] and a["ma_qr"] != b["ma_qr"]
    assert mo_tu.mo("T1", b["ma_qr"])["so_o"] == b["so_o"]
    assert mo_tu.mo("T1", a["ma_qr"])["so_o"] == a["so_o"]


def test_sai_tu_sai_ma_het_han_deu_khong_mo_va_deu_ghi_lai():
    don = giao_xong()
    assert "Tủ Bệnh viện" in mo_tu.mo("T2", don["ma_qr"])["cau"]
    assert not mo_tu.mo("T1", "GA-0000")["mo"]
    tre = don["toi_luc"] + timedelta(minutes=ts.QR_HET_HAN_PHUT, seconds=1)
    assert not mo_tu.mo("T1", don["ma_qr"], tre)["mo"]
    assert [d["mo_duoc"] for d in csdl.hoi("SELECT * FROM lan_quet")] == [0, 0, 0]


def test_tu_day_thi_khong_nhan_don_lay_hang_xong_lai_nhan():
    for _ in range(ts.SO_O_MOI_TU):
        for d in cd.DRONE:
            d["pin"] = 100
        don = giao_xong()
    hoi = {"can_nang_kg": 0.5, "nguoi_gui": PTIT["vi_tri"], "nguoi_nhan": BENH_VIEN["vi_tri"]}
    for d in cd.DRONE:
        d["pin"] = 100
    web = may_chu.app.test_client()
    kq = web.post("/don", json=hoi).json
    assert not kq["nhan"] and [d["ten"] for d in kq["dieu_kien"] if not d["dat"]] == ["Tủ nhận còn ô trống"]
    mo_tu.mo("T1", don["ma_qr"])
    assert web.post("/don", json=hoi).json["nhan"]


def test_hai_nguoi_quet_cung_luc_chi_mot_nguoi_mo_duoc():
    for _ in range(10):
        ma = giao_xong()["ma_qr"]
        with ThreadPoolExecutor(8) as nhom:
            kq = list(nhom.map(lambda _: mo_tu.mo("T1", ma)["mo"], range(8)))
        assert sum(kq) == 1
        for d in cd.DRONE:
            d["pin"] = 100


def test_bat_lai_may_chu_thi_hang_trong_tu_van_con():
    don = giao_xong()
    for d in cd.DRONE:
        d["pin"] = 100
    dat_don()
    da.khoi_dong()
    assert [d["trang_thai"] for d in csdl.don_gan_day(2)] == ["Đã huỷ", "Chờ lấy"]
    assert mo_tu.mo("T1", don["ma_qr"])["mo"]


def test_csdl_tu_chan_hai_don_giu_cung_mot_o():
    dat_don()
    with pytest.raises(pyodbc.IntegrityError), csdl.mo_csdl() as kn:
        kn.execute("""INSERT INTO don_hang (nguoi_nhan, ma_drone, diem_gui, diem_nhan, so_o, can_nang_kg, trang_thai, tao_luc)
                      VALUES (1, 'D2', 'T0', 'T1', 1, 0.5, N'Đang đi giao', GETDATE())""")


def test_50_qr_chup_nghieng_mo_van_doc_dung():
    """Giả ảnh chụp: thu nhỏ, xoay, làm mờ, thêm hạt nhiễu."""
    rd, dung = np.random.default_rng(1), 0
    for _ in range(50):
        ma = "GA-" + rd.bytes(8).hex().upper()
        qr = cv2.imdecode(np.frombuffer(mo_tu.ve_qr(ma), np.uint8), 0)
        nen = np.full((480, 640), 170, np.uint8)
        ma_tran = cv2.getRotationMatrix2D((qr.shape[1] / 2, qr.shape[0] / 2), rd.uniform(-25, 25), rd.uniform(0.9, 1.3))
        ma_tran[:, 2] += (320 - qr.shape[1] / 2, 240 - qr.shape[0] / 2)
        anh = cv2.warpAffine(qr, ma_tran, (640, 480), nen, borderMode=cv2.BORDER_TRANSPARENT)
        anh = cv2.GaussianBlur(anh, (3, 3), 0) + rd.normal(0, 8, anh.shape)
        doc = mo_tu.doc_qr(cv2.imencode(".jpg", np.clip(anh, 0, 255).astype(np.uint8))[1].tobytes())
        assert doc in ("", ma)          # thà không đọc được, chứ không được đọc sai
        dung += doc == ma
    print("QR đọc được:", dung, "/ 50")
    assert dung >= 45


def test_chua_giao_toi_thi_chua_co_ma():
    dat_don()
    assert don_cuoi()["ma_qr"] is None


# ---- Giao tận nhà ----
@pytest.mark.parametrize("dat_truoc", [True, False])
def test_shipper_co_qr_rieng_lay_hang_roi_giao_tan_nha(dat_truoc):
    drone, _ = dat_don()
    so = don_cuoi()["so"]
    if dat_truoc:
        assert tan_nha.dat(so) is None      # đặt lúc drone còn đang bay
    bay_het(drone)
    if not dat_truoc:
        assert tan_nha.dat(so) is None      # đặt lúc hàng đã ở tủ
    assert tan_nha.dat(so)                  # đặt lần hai thì không được
    don = don_cuoi()
    assert don["qr_shipper"] and don["qr_shipper"] != don["ma_qr"]
    assert tan_nha.xong(so)                 # chưa lấy hàng thì chưa báo xong được
    assert mo_tu.mo("T1", don["qr_shipper"])["mo"]
    assert don_cuoi()["trang_thai"] == "Shipper đang giao"
    assert not mo_tu.mo("T1", don["ma_qr"])["mo"]       # shipper lấy rồi thì QR của khách hết tác dụng
    assert tan_nha.xong(so) is None
    assert (don_cuoi()["trang_thai"], don_cuoi()["tan_nha"]) == ("Đã giao tận nhà", "Đã giao")


def test_khach_tu_lay_truoc_thi_qr_shipper_het_tac_dung():
    don = giao_xong()
    tan_nha.dat(don["so"])
    qr_shipper = don_cuoi()["qr_shipper"]
    assert mo_tu.mo("T1", don["ma_qr"])["mo"]
    assert not mo_tu.mo("T1", qr_shipper)["mo"] and don_cuoi()["tan_nha"] == "Đã huỷ"


def test_khach_va_shipper_quet_cung_luc_chi_mot_nguoi_lay_duoc():
    for _ in range(10):
        don = giao_xong()
        tan_nha.dat(don["so"])
        hai_ma = [don["ma_qr"], don_cuoi()["qr_shipper"]] * 3
        with ThreadPoolExecutor(6) as nhom:
            assert sum(nhom.map(lambda ma: mo_tu.mo("T1", ma)["mo"], hai_ma)) == 1
        assert len(csdl.hoi("SELECT 1 AS x FROM quyen_mo_tu WHERE so_don = ? AND dung_luc IS NOT NULL", don["so"])) == 1
        for d in cd.DRONE:
            d["pin"] = 100


def test_giao_cho_dung_khach_duoc_chon():
    web = may_chu.app.test_client()
    b = csdl.cac_khach()[1]
    gui = {"can_nang_kg": 0.5, "nguoi_gui": PTIT["vi_tri"], "nguoi_nhan": BENH_VIEN["vi_tri"]}
    assert web.post("/giao", json={**gui, "khach": 9999}).status_code == 400
    assert web.post("/giao", json={**gui, "khach": b["id"]}).json["nhan"]
    so = don_cuoi()["so"]
    assert don_cuoi()["khach"] == b["ho_ten"]
    assert web.post(f"/don/{so}/dat").status_code == 200
    assert web.post(f"/don/{so}/dat").status_code == 400
    assert web.post("/don/999999/xong").status_code == 400


# ---- Sự cố ----
def test_mat_song_roi_co_lai_thi_giao_tiep():
    drone, _ = dat_don()
    bay_ra(drone)
    drone["mat_song"] = True
    cho = drone["vi_tri"]
    bay_ra(drone, 60)
    assert drone["vi_tri"] == cho           # đứng chờ
    drone["mat_song"] = False
    bay_het(drone)
    assert don_cuoi()["trang_thai"] == "Chờ lấy"


def test_mat_song_lau_thi_tu_ve_tram_va_nho_shipper():
    drone, _ = dat_don()
    bay_ra(drone)
    drone["mat_song"] = True
    bay_het(drone)
    assert drone["dang_o"] in cd.MA_TRUNG_TAM and don_cuoi()["trang_thai"] == "Chuyển cho shipper"
    assert don_cuoi()["ly_do"] == "mất sóng" and drone["ban"]        # còn mất sóng thì chưa nhận đơn


def test_yeu_pin_thi_quay_ve():
    drone, _ = dat_don(PTIT, AEON)
    bay_ra(drone, 180)
    drone["pin"] = 30
    da.nhich(drone, 1)
    assert drone["chang"][0]["ten"] == "Quay về trung tâm"
    bay_het(drone)
    assert drone["dang_o"] in cd.MA_TRUNG_TAM and drone["pin"] >= 0 and don_cuoi()["ly_do"] == "yếu pin"


def test_khong_ve_noi_tram_thi_ha_o_tu_gan_nhat():
    drone, _ = dat_don(PTIT, AEON)
    while khoang_cach_m(drone["vi_tri"], AEON["vi_tri"]) > 500:
        da.nhich(drone, 1)
    drone["pin"] = 8
    da.nhich(drone, 1)
    assert drone["chang"][0]["ten"] == "Hạ cánh tạm"
    bay_het(drone)
    assert drone["dang_o"] == "T2" and drone["pin"] >= 0


def test_gan_het_sach_pin_thi_ha_tai_cho():
    drone, _ = dat_don(PTIT, AEON)
    bay_ra(drone, 280)
    drone["pin"] = 1
    da.nhich(drone, 1)
    assert drone["hong"] and drone["ban"] and not drone["chang"]
    da.nhich(drone, 1000)
    assert drone["pin"] == 1                # không tự sạc ngoài trung tâm


def test_vung_cam_dat_trung_drone_thi_no_bay_ra():
    drone, _ = dat_don(PTIT, AEON)
    bay_ra(drone, 280)
    duong_bay.VUNG_CAM.append({"tam": drone["vi_tri"], "ban_kinh_m": 300})
    da.tinh_lai_duong()
    bay_het(drone)
    assert don_cuoi()["trang_thai"] == "Chờ lấy"


def test_400_chuyen_ngau_nhien_co_su_co_khong_lan_nao_bay_khi_het_pin(monkeypatch):
    rd, dem = random.Random(11), {}
    for _ in range(400):
        monkeypatch.setattr(duong_bay, "VUNG_CAM", [])
        da.dat_lai()
        for d in cd.DRONE:
            d["pin"], d["ban"] = rd.uniform(50, 100), False
        drone, _ = dat_don(rd.choice(TRUNG_TAM), rd.choice(TU), rd.uniform(0.1, 2.5))
        if not drone:
            continue
        luc, loai = rd.randint(1, 600), rd.choice(["pin", "song", "cam", "ca ba"])
        for giay in range(20_000):
            if not drone["chang"]:
                break
            if giay == luc:
                if loai in ("pin", "ca ba"):
                    drone["pin"] = max(0, drone["pin"] - rd.uniform(10, 60))
                if loai in ("song", "ca ba"):
                    drone["mat_song"] = True
                if loai in ("cam", "ca ba"):
                    duong_bay.VUNG_CAM.append({"tam": [rd.uniform(20.950, 20.990), rd.uniform(105.747, 105.787)],
                                               "ban_kinh_m": rd.uniform(100, 700)})
                    da.tinh_lai_duong()
            da.nhich(drone, 1)
            assert drone["pin"] > -0.2      # sai số tối đa của một nhịp
        assert not drone["chang"], "bay mãi không xong"
        don = don_cuoi()
        assert don["trang_thai"] in ("Chờ lấy", "Chuyển cho shipper")
        ket = "hạ tại chỗ" if drone["hong"] else don["trang_thai"]
        dem[ket] = dem.get(ket, 0) + 1
    print(dem)
    assert len(dem) == 3


def test_qua_may_chu_su_co_va_mo_tu():
    web = may_chu.app.test_client()
    drone, _ = dat_don()
    so = don_cuoi()["so"]
    assert not don_cuoi()["quyen"] and web.get("/qr/0").status_code == 404    # chưa tới tủ thì chưa có QR
    assert web.post("/su-co", json={"ma": drone["ma"], "loai": "mat_song"}).status_code == 200
    da.nhich(drone, 1)
    assert "chờ" in web.get("/trang-thai").json["drone"][0]["mo_ta"]
    web.post("/su-co", json={"ma": drone["ma"], "loai": "co_song"})
    bay_het(drone)
    ma = web.post("/doc-qr", data=web.get(f"/qr/{don_cuoi()['quyen'][0]['id']}").data).json["ma"]
    assert ma == don_cuoi()["ma_qr"]
    assert web.post("/mo-tu", json={"tu": "T1", "ma": ma}).json == {
        "mo": True, "so_o": 1, "cau": f"Chào Khách thử A (số đuôi 101). Mở ô số 1, đơn {so}"}
    assert web.post("/doc-qr", data=b"khong phai anh").json["ma"] == ""
    for sai in ({}, {"tu": "T9", "ma": "1"}, {"tu": "T1", "ma": ""}):
        assert web.post("/mo-tu", json=sai).status_code == 400
    assert web.post("/su-co", json={"ma": "D1", "loai": "no"}).status_code == 400
    assert "Mở ô 1" in web.get("/csdl").text
