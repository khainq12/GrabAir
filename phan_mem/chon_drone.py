"""PHẦN 3. CHỌN DRONE: chiếc nào đi, có đủ pin không?

Một chuyến có 3 chặng: tới chỗ lấy hàng -> giao hàng -> bay về trạm.
Vào : nơi gửi, nơi nhận, cân nặng.
Ra  : drone được chọn (hoặc None), và kết quả xét từng drone.
"""
import json
from pathlib import Path

import duong_bay
import tham_so as ts
from nhan_don import DIEM, khoang_cach_m

FILE_DRONE = Path(__file__).parent / "du_lieu" / "drone.json"
DRONE = json.loads(FILE_DRONE.read_text(encoding="utf-8"))
TRAM = next(d for d in DIEM if d["loai"] == "tram")     # nơi drone về sạc


def do_dai_km(a, b):
    """Bay từ điểm a tới điểm b dài bao nhiêu km? None nếu không có đường."""
    if a is b:
        return 0
    duong = duong_bay.tim_duong(a["vi_tri"], b["vi_tri"], duong_bay.VUNG_CAM)
    if duong is None:
        return None
    return sum(khoang_cach_m(p, q) for p, q in zip(duong, duong[1:])) / 1000


def pin_mot_chang(km, kg):
    """Bay một chặng hết bao nhiêu % pin?"""
    if km == 0:
        return 0                # đang ở sẵn đó, không phải bay
    return km * (ts.PIN_MOI_KM + kg * ts.PIN_THEM_MOI_KG) + ts.PIN_LEN_XUONG


def chon_drone(noi_gui, noi_nhan, kg):
    km_giao = do_dai_km(noi_gui, noi_nhan)
    km_ve = do_dai_km(noi_nhan, TRAM)

    # Bước 1: xét từng drone
    ket_qua = []
    for drone in DRONE:
        dang_o = next(d for d in DIEM if d["ma"] == drone["dang_o"])
        km_toi = do_dai_km(dang_o, noi_gui)
        can = con = None
        if None in (km_toi, km_giao, km_ve):
            ly_do = "không có đường bay"
        else:
            can = pin_mot_chang(km_toi, 0) + pin_mot_chang(km_giao, kg) + pin_mot_chang(km_ve, 0)
            con = drone["pin"] - can
            if drone["ban"]:
                ly_do = "đang bận"
            elif con < ts.PIN_DU_PHONG:
                ly_do = "không đủ pin"
            else:
                ly_do = None    # không có lý do gì để loại
        ket_qua.append({"ma": drone["ma"], "ten": drone["ten"], "dang_o": dang_o["ten"], "pin": drone["pin"],
                        "km_toi": km_toi, "pin_can": can, "pin_con": con, "ly_do": ly_do})

    # Bước 2: trong các drone đi được, lấy chiếc gần chỗ lấy hàng nhất. Bằng nhau thì lấy chiếc nhiều pin hơn
    di_duoc = [k for k in ket_qua if k["ly_do"] is None]
    chon = min(di_duoc, key=lambda k: (k["km_toi"], -k["pin"])) if di_duoc else None
    return chon, ket_qua


def dat_lai():
    """Đưa pin và trạng thái các drone về như trong file."""
    DRONE[:] = json.loads(FILE_DRONE.read_text(encoding="utf-8"))
