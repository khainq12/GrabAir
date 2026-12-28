"""Thử phần 4. Chạy: python -m pytest"""
import random

import pytest

import chon_drone as cd
import csdl
import drone_ao as da
import duong_bay
import may_chu
import tham_so as ts
from nhan_don import DIEM, TRUNG_TAM, TU, khoang_cach_m, kiem_tra_don

PTIT, BENH_VIEN, AEON, YEN_NGHIA = DIEM[:4]
VAN_PHU = DIEM[4]


@pytest.fixture(autouse=True)
def dat_lai(monkeypatch):
    monkeypatch.setattr(duong_bay, "VUNG_CAM", [])
    csdl.tao_bang(cd.DRONE)
    with csdl.mo_csdl() as kn:
        for bang in ("lan_quet", "nhat_ky", "quyen_mo_tu", "giao_tan_nha", "don_hang"):
            kn.execute(f"DELETE FROM {bang}")
    da.dat_lai()
    yield
    da.dat_lai()


def dat_don(gui=PTIT, nhan=BENH_VIEN, kg=0.5):
    kq = kiem_tra_don(kg, gui["vi_tri"], nhan["vi_tri"])
    kq["drone"], _ = cd.chon_drone(kq["noi_gui"], kq["noi_nhan"], kg)
    if not kq["nhan"] or not kq["drone"]:
        return None, kq
    da.giao(kq, kg)
    return next(d for d in cd.DRONE if d["ma"] == kq["drone"]["ma"]), kq


def don_cuoi():
    """Đơn mới nhất, kèm QR của khách và của shipper."""
    don = csdl.don_gan_day(1)[0]
    qr = {q["vai_tro"]: q["ma_qr"] for q in don["quyen"]}
    return {**don, "ma_qr": qr.get("khach"), "qr_shipper": qr.get("shipper")}


def bay_het(drone, moi_nhip=lambda: None, toi_da=100_000):
    for _ in range(toi_da):
        if not drone["chang"]:
            return
        da.nhich(drone, 1)
        moi_nhip()
    raise AssertionError("bay mãi không xong")


def test_ca_chuyen_dung_thoi_gian_dung_pin_va_ve_trung_tam():
    cd.DRONE[0]["pin"] = 100        # đầy sẵn thì lúc chờ shipper không sạc thêm, dễ so
    drone, kq = dat_don()
    pin_dau = drone["pin"]
    assert drone["ban"]
    bay_het(drone)
    don = don_cuoi()
    assert don["trang_thai"] == "Chờ lấy" and not drone["ban"] and drone["dang_o"] == cd.ve_dau(BENH_VIEN)["ma"]
    assert don["phut_giao"] == pytest.approx(kq["phut_tong"], abs=0.1)
    assert pin_dau - drone["pin"] == pytest.approx(kq["drone"]["pin_can"], abs=0.01)


def test_drone_o_xa_thi_bay_toi_lay_truoc():
    drone, _ = dat_don(gui=VAN_PHU, nhan=AEON)
    assert [c["ten"] for c in drone["chang"]] == ["Đang giao", "Về trung tâm"]      # Drone 3 ở sẵn Văn Phú
    da.dat_lai()
    cd.DRONE[2]["ban"] = True
    drone, _ = dat_don(gui=VAN_PHU, nhan=AEON)
    assert [c["ten"] for c in drone["chang"]] == ["Tới lấy hàng", "Đang giao", "Về trung tâm"]


def test_hai_don_lien_tiep_dung_hai_drone_khac_nhau():
    a, _ = dat_don()
    b, _ = dat_don()
    assert a["ma"] != b["ma"]


def test_150_chuyen_ngau_nhien_them_vung_cam_giua_chung_van_tranh_duoc(monkeypatch):
    rd, xong, cho = random.Random(5), 0, 0
    for _ in range(150):
        monkeypatch.setattr(duong_bay, "VUNG_CAM", [])
        da.dat_lai()
        gui, nhan = rd.choice(TRUNG_TAM), rd.choice(TU)
        drone, _ = dat_don(gui, nhan, rd.uniform(0.1, 2.5))
        if not drone:
            continue
        for _ in range(rd.randint(1, 500)):
            da.nhich(drone, 1)
        vung = {"tam": [rd.uniform(20.950, 20.990), rd.uniform(105.747, 105.787)], "ban_kinh_m": rd.uniform(100, 500)}
        if rd.random() < 0.3:       # thỉnh thoảng đè hẳn lên một trung tâm hoặc tủ để chặn hết đường
            vung["tam"] = rd.choice(DIEM)["vi_tri"]
        duong_bay.VUNG_CAM.append(vung)
        da.tinh_lai_duong()
        da_ra = False       # vùng cấm có thể đặt trúng ngay chỗ drone đang bay: cho nó thoát ra trước
        for _ in range(6000):
            if not drone["chang"] or drone["chang"][0]["duong"] is None:
                break
            da.nhich(drone, 1)
            if drone["chang"] and drone["chang"][0]["duong"] is not None:
                ngoai = khoang_cach_m(vung["tam"], drone["vi_tri"]) >= vung["ban_kinh_m"] + ts.CACH_VUNG_CAM_M - 1
                assert ngoai or not da_ra       # đã ra ngoài thì không được vào lại
                da_ra = da_ra or ngoai
        if drone["chang"]:
            cho_dung = drone["vi_tri"]
            da.nhich(drone, 10)
            assert drone["vi_tri"] == cho_dung      # không có đường thì đứng yên
            cho += 1
        else:
            xong += 1
    assert xong > 50 and cho > 5


def test_xoa_vung_cam_thi_drone_dang_cho_bay_tiep():
    drone, _ = dat_don()
    duong_bay.VUNG_CAM.append({"tam": BENH_VIEN["vi_tri"], "ban_kinh_m": 300})
    da.tinh_lai_duong()
    da.nhich(drone, 60)
    assert drone["vi_tri"] == PTIT["vi_tri"]
    duong_bay.VUNG_CAM.clear()
    da.tinh_lai_duong()
    bay_het(drone)
    assert don_cuoi()["trang_thai"] == "Chờ lấy"


def test_qua_may_chu():
    web = may_chu.app.test_client()
    don = {"can_nang_kg": 0.5, "nguoi_gui": PTIT["vi_tri"], "nguoi_nhan": BENH_VIEN["vi_tri"]}
    assert web.post("/don", json=don).json["nhan"] and not csdl.don_gan_day(9)              # chỉ hỏi thì chưa giao
    assert web.post("/giao", json=don).json["so_don"] == don_cuoi()["so"]
    assert web.post("/drone", json={"ma": "D1", "pin": 50, "ban": False}).status_code == 400   # đang bay
    assert web.post("/giao", json={**don, "can_nang_kg": 9}).json["nhan"] is False and len(csdl.don_gan_day(9)) == 1
    assert web.post("/giao", json={}).status_code == 400
    tt = web.get("/trang-thai").json
    assert tt["drone"][0]["viec"] == "Đang giao" and len(tt["don"]) == 1
    web.post("/drone/dat-lai")
    assert web.get("/trang-thai").json["don"][0]["trang_thai"] == "Đã huỷ"


def test_do_o_trung_tam_thi_sac_day_100_thi_dung():
    drone = cd.DRONE[1]             # Drone 2, 40%, đang ở trung tâm
    da.nhich(drone, 10 * 60)        # 10 phút
    assert drone["pin"] == pytest.approx(40 + 10 * ts.PIN_SAC_MOI_PHUT)
    da.nhich(drone, 10_000)
    assert drone["pin"] == 100


def test_do_o_tu_thi_khong_sac():
    drone = cd.DRONE[3]
    drone["dang_o"] = "T2"          # tủ AEON
    da.nhich(drone, 10_000)
    assert drone["pin"] == 60


def test_het_pin_thi_cho_sac_xong_lai_di_duoc():
    for d in cd.DRONE:
        d["ban"] = d["ma"] != "D2"
    assert dat_don()[0] is None     # Drone 2 chưa đủ pin
    da.nhich(cd.DRONE[1], 5 * 60)
    assert dat_don()[0]["ma"] == "D2"
