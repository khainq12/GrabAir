"""PHẦN 5B. SỰ CỐ: yếu pin, mất sóng, bị chặn đường thì làm gì?

Luật chung: chờ một chút, không được thì về trung tâm gần nhất, không về nổi thì hạ ở tủ gần nhất,
không tới nổi tủ nào thì hạ cánh tại chỗ và gọi người.
"""
import chang_bay
import csdl
import tham_so as ts
from nhan_don import DIEM, TRUNG_TAM, khoang_cach_m

KHAN_CAP = ("Quay về trung tâm", "Hạ cánh tạm")


def pin_con_lai(pin, cac_chang):
    """Bay hết các chặng này thì còn bao nhiêu % pin?"""
    for chang in cac_chang:
        if chang["duong"] is None:
            break                       # chặng này chưa có đường, chưa tính được
        km = sum(khoang_cach_m(a, b) for a, b in zip(chang["duong"], chang["duong"][1:])) / 1000
        pin -= km * (ts.PIN_MOI_KM + chang["kg"] * ts.PIN_THEM_MOI_KG)
        if chang["cho_giay"] > 0:
            pin -= ts.PIN_LEN_XUONG
    return pin


def kiem_tra(drone, don, giay):
    """Gọi mỗi nhịp, trước khi bay tiếp. Trả về True nếu nhịp này drone không được bay tiếp."""
    chang = drone["chang"][0]

    # Sự cố 1: yếu pin
    can_con = 0 if chang["ten"] in KHAN_CAP else ts.PIN_BAO_DONG
    if pin_con_lai(drone["pin"], drone["chang"]) < can_con - 0.01:
        doi_ke_hoach(drone, don, "yếu pin")
        return True

    # Sự cố 2: mất sóng khi đang đi giao. Đang trên đường về thì cứ về tiếp
    # Sự cố 3: vùng cấm chặn hết đường
    if drone["mat_song"] and chang["ten"] in ("Tới lấy hàng", "Đang giao"):
        ly_do = "mất sóng"
    elif chang["duong"] is None:
        ly_do = "bị chặn đường"
    else:
        drone["cho_doi"] = 0
        return False                    # không có gì, bay tiếp

    drone["cho_doi"] += giay
    if chang["cho_giay"] <= 0 and not drone["that"]:    # đang trên không thì đứng yên vẫn tốn pin. Drone thật tự báo pin
        drone["pin"] -= giay / 60 * ts.PIN_DUNG_YEN
    if drone["cho_doi"] > ts.CHO_TOI_DA_PHUT * 60:
        doi_ke_hoach(drone, don, ly_do)
    return True


def doi_ke_hoach(drone, don, ly_do):
    """Bỏ kế hoạch cũ, tìm chỗ hạ cánh an toàn."""
    chang = drone["chang"][0]
    drone["cho_doi"] = 0
    if not don["xong"]:                 # hàng chưa giao xong thì nhờ shipper
        don["xong"] = True
        csdl.chuyen_shipper(don["so"], ly_do)

    # Còn ở dưới đất thì khỏi bay nữa
    if chang["cho_giay"] > 0:
        drone["chang"], drone["don"], drone["ban"] = [], None, drone["mat_song"]
        return

    # Đang bay: thử về các trung tâm trước, rồi tới mọi điểm, từ gần tới xa
    def xa(diem):
        return khoang_cach_m(drone["vi_tri"], diem["vi_tri"])
    for diem, can_con in [(d, ts.PIN_BAO_DONG) for d in sorted(TRUNG_TAM, key=xa)] + [(d, 0) for d in sorted(DIEM, key=xa)]:
        moi = chang_bay.chang_moi("Quay về trung tâm" if diem in TRUNG_TAM else "Hạ cánh tạm",
                                  diem, chang["kg"], drone["vi_tri"], dang_bay=True)
        if moi["duong"] and pin_con_lai(drone["pin"], [moi]) >= can_con:
            drone["chang"] = [moi]
            return

    # Không tới nổi đâu cả
    drone["chang"], drone["don"], drone["ban"], drone["hong"] = [], None, True, True
