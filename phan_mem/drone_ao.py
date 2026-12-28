"""PHẦN 4. DRONE ẢO: drone đang ở đâu, còn bao nhiêu pin?

Cứ mỗi nhịp (0,1 giây), mỗi drone đang bay nhích thêm một đoạn và bị trừ pin.
Drone thật thì không nhích ở đây: vị trí và pin do nó gửi về qua cong_drone.py.
"""
import threading
import time

import chang_bay
import chon_drone
import csdl
import duong_bay
import mo_tu
import su_co
import tham_so as ts
from nhan_don import DIEM, dai_m

KHOA = threading.Lock()         # không cho hai việc cùng sửa danh sách drone một lúc


def dat_lai():
    """Huỷ các đơn còn dở, đưa mọi drone về chỗ ban đầu."""
    csdl.huy_don(csdl.DANG_GIU_O, "đặt lại")
    drone_ve_cho_cu()


def khoi_dong():
    """Bật máy chủ: đơn đang bay dở thì huỷ, hàng đã nằm trong tủ thì giữ nguyên."""
    csdl.tao_bang(chon_drone.DRONE)
    csdl.huy_don("(N'Shipper đang lấy hàng', N'Đang đi giao')", "máy chủ tắt giữa chừng")


def drone_ve_cho_cu():
    chon_drone.dat_lai()
    for drone in chon_drone.DRONE:
        drone["vi_tri"] = next(d["vi_tri"] for d in DIEM if d["ma"] == drone["dang_o"])
        drone["chang"] = []     # các chặng còn phải bay
        drone["don"] = None     # đơn đang chở
        drone["mat_song"] = False
        drone["hong"] = False   # đã hạ cánh khẩn cấp, chờ người tới lấy
        drone["cho_doi"] = 0    # đã đứng chờ bao nhiêu giây
        drone["that"] = False   # True khi có drone thật nối vào
        drone["nghe_luc"] = 0   # lần cuối nghe drone thật nhắn


def giao(kq, kg, khach=None, ma_don_ben_ho=None):
    """Giao đơn cho drone đã chọn: chia chuyến đi thành các chặng."""
    drone = next(d for d in chon_drone.DRONE if d["ma"] == kq["drone"]["ma"])
    dang_o = next(d for d in DIEM if d["ma"] == drone["dang_o"])
    for ten, toi, nang in (("Tới lấy hàng", kq["noi_gui"], 0),
                           ("Đang giao", kq["noi_nhan"], kg),
                           ("Về trung tâm", chon_drone.ve_dau(kq["noi_nhan"]), 0)):
        if toi is not dang_o:   # đang ở sẵn đó thì bỏ qua chặng này
            drone["chang"].append(chang_bay.chang_moi(ten, toi, nang, dang_o["vi_tri"]))
            dang_o = toi
    so = csdl.them_don(drone["ma"], kq["noi_gui"]["ma"], kq["noi_nhan"]["ma"], kg,
                       khach or csdl.cac_khach()[0]["id"], ma_don_ben_ho, kq["cua_hang"])      # ghi vào CSDL
    cho = kq["phut_shipper"] * 60       # shipper lấy hàng ở cửa hàng rồi chạy tới trung tâm mất chừng này giây
    drone["ban"] = True
    drone["don"] = {"so": so, "giay": 0, "xong": False, "cho_hang": cho, "tong_cho": cho, "cua_hang": kq["cua_hang"], "trung_tam": kq["noi_gui"]}
    return so


def cho_hang(drone):
    """Drone đã ở trung tâm nhưng shipper chưa mang hàng tới."""
    return bool(drone["chang"]) and drone["chang"][0]["ten"] == "Đang giao" and drone["don"].get("cho_hang", 0) > 0


def hang_toi_trung_tam(so_don):
    """Shipper đã đưa hàng tới trung tâm: drone được cất cánh. Trả về câu lỗi, None là được."""
    don = next((d["don"] for d in chon_drone.DRONE if d["don"] and d["don"]["so"] == so_don), None)
    if don is None or don["xong"] or don["cho_hang"] <= 0:
        return "Đơn này không còn chờ shipper"
    don["cho_hang"] = 0
    csdl.hang_toi_trung_tam(so_don, don["trung_tam"]["ten"])
    return None


def nhich(drone, giay):
    """Cho một drone bay thêm chừng này giây."""
    don = drone["don"]
    if don and not don["xong"]:
        don["giay"] += giay
        if don["cho_hang"] > giay:              # shipper đang trên đường tới trung tâm
            don["cho_hang"] -= giay
        elif don["cho_hang"] > 0 and ts.SHIPPER_AO:     # shipper ảo: hết giờ chạy xe thì coi như tới nơi
            hang_toi_trung_tam(don["so"])
    if not drone["chang"] or cho_hang(drone):   # đang đỗ: ở trung tâm thì sạc, ở tủ thì không
        if drone["dang_o"] in chon_drone.MA_TRUNG_TAM and not drone["hong"] and not drone["that"]:
            drone["pin"] = min(100, drone["pin"] + giay / 60 * ts.PIN_SAC_MOI_PHUT)
        if not drone["chang"]:
            return
    chang = drone["chang"][0]
    if su_co.kiem_tra(drone, don, giay):        # phần 5: có sự cố thì nhịp này không bay tiếp
        return
    if drone["that"] or cho_hang(drone):        # drone thật tự bay, mình chỉ theo dõi. Chưa có hàng thì chưa cất cánh
        return

    # Việc 1: cất cánh
    if chang["cho_giay"] > 0:
        chang["cho_giay"] -= giay
        if chang["cho_giay"] <= 0:
            drone["pin"] -= ts.PIN_LEN_XUONG
        return

    # Việc 2: bay tiếp
    met = chang_bay.di_tiep(chang["duong"], ts.TOC_DO_M_GIAY * giay)
    drone["pin"] -= met / 1000 * (ts.PIN_MOI_KM + chang["kg"] * ts.PIN_THEM_MOI_KG)
    drone["vi_tri"] = chang["duong"][0]
    if len(chang["duong"]) == 1:
        het_chang(drone)


def het_chang(drone):
    """Việc 3: tới nơi rồi thì chuyển sang chặng sau. Drone thật báo tới nơi cũng gọi vào đây."""
    chang, don = drone["chang"].pop(0), drone["don"]
    drone["dang_o"] = chang["toi"]["ma"]
    if chang["ten"] == "Đang giao":
        don["xong"] = True
        mo_tu.hang_toi_tu(don["so"], don["giay"] / 60)       # phần 5: tạo QR mở tủ
    if not drone["chang"]:
        drone["ban"], drone["don"] = drone["mat_song"], None    # còn mất sóng thì chưa nhận đơn


def tinh_lai_duong(chi_drone=None):
    """Vùng cấm vừa thay đổi: tìm lại đường cho mọi drone đang bay, tính từ chỗ nó đang ở."""
    for drone in [chi_drone] if chi_drone else chon_drone.DRONE:
        cho = drone["vi_tri"]
        for chang in drone["chang"]:
            tim = duong_bay.tim_duong if chang["cho_giay"] > 0 else duong_bay.tim_duong_dang_bay
            chang["duong"] = tim(cho, chang["toi"]["vi_tri"], duong_bay.VUNG_CAM)
            chang["ban"] += 1
            cho = chang["toi"]["vi_tri"]


def chay_mai():
    """Vòng lặp chạy ngầm, cứ 0,1 giây nhích mọi drone một lần."""
    import cong_drone       # nạp ở đây vì hai file gọi lẫn nhau
    truoc = time.monotonic()
    while True:
        time.sleep(0.1)
        nay = time.monotonic()
        with KHOA:
            cong_drone.nghe_ngong()
            for drone in chon_drone.DRONE:
                nhich(drone, (nay - truoc) * ts.NHANH_GAP)
        truoc = nay


drone_ve_cho_cu()
