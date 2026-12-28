"""PHẦN 1. NHẬN ĐƠN: drone có giao được đơn này không?

Một đơn đi qua 3 chặng: shipper lấy hàng ở cửa hàng -> trung tâm -> drone bay tới tủ nhận.
Vào : cân nặng, vị trí cửa hàng, vị trí người nhận.
Ra  : nhận hay không, từng điều kiện đạt hay không, đi qua trung tâm nào, mất mấy phút.
"""
import json
import math
from pathlib import Path

import duong_bay
import tham_so as ts

# Danh sách trung tâm (loai = tram) và tủ (loai = tu), đọc từ file để dễ thêm bớt
DIEM = json.loads((Path(__file__).parent / "du_lieu" / "diem.json").read_text(encoding="utf-8"))
TRUNG_TAM = [d for d in DIEM if d["loai"] == "tram"]    # nơi shipper đưa hàng tới, drone cất cánh và sạc
TU = [d for d in DIEM if d["loai"] == "tu"]             # nơi khách nhận hàng


def khoang_cach_m(a, b):
    """Đường thẳng giữa hai vị trí [vĩ độ, kinh độ], tính bằng mét."""
    bac_nam = (a[0] - b[0]) * 111_320                                 # 1 độ vĩ dài khoảng 111,32 km
    dong_tay = (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0]))  # càng xa xích đạo, 1 độ kinh càng ngắn
    return math.hypot(bac_nam, dong_tay)                              # định lý Pytago


def diem_gan_nhat(vi_tri, trong=DIEM):
    """Trung tâm hoặc tủ gần vị trí này nhất."""
    return min(trong, key=lambda d: khoang_cach_m(vi_tri, d["vi_tri"]))


def xe_may(a, b):
    """Shipper chạy xe từ a tới b: bao nhiêu mét, bao nhiêu phút. Đường phố vòng hơn đường thẳng."""
    met = khoang_cach_m(a, b) * ts.DUONG_PHO_VONG
    return met, met / 1000 / ts.TOC_DO_XE_MAY_KMH * 60


def dai_m(duong):
    """Đường bay dài bao nhiêu mét? Cộng từng đoạn lại."""
    return sum(khoang_cach_m(a, b) for a, b in zip(duong, duong[1:]))


def chon_trung_tam(cua_hang, noi_nhan):
    """Trong các trung tâm đi được, chọn nơi đưa hàng tới tủ sớm nhất. Không nơi nào được thì lấy nơi gần cửa hàng nhất."""
    di_duoc = []
    for tt in TRUNG_TAM:
        met_xe, phut_xe = xe_may(cua_hang, tt["vi_tri"])
        duong = duong_bay.giua_hai_diem(tt, noi_nhan)
        if duong and met_xe <= ts.SHIPPER_CHAY_TOI_DA_KM * 1000 and dai_m(duong) <= ts.QUANG_BAY_TOI_DA_KM * 1000:
            di_duoc.append((phut_xe + dai_m(duong) / ts.TOC_DO_M_GIAY / 60, tt["ma"], tt))
    return min(di_duoc)[2] if di_duoc else diem_gan_nhat(cua_hang, TRUNG_TAM)


def kiem_tra_don(can_nang_kg, cua_hang, nguoi_nhan):
    # Bước 1: tìm tủ gần khách nhất, rồi chọn trung tâm
    noi_nhan = diem_gan_nhat(nguoi_nhan, TU)
    noi_gui = chon_trung_tam(cua_hang, noi_nhan)
    di_bo_nhan = khoang_cach_m(nguoi_nhan, noi_nhan["vi_tri"])
    met_xe, phut_xe = xe_may(cua_hang, noi_gui["vi_tri"])
    bay_thang_m = khoang_cach_m(noi_gui["vi_tri"], noi_nhan["vi_tri"])

    # Phần 2 tìm đường tránh vùng cấm
    duong = duong_bay.giua_hai_diem(noi_gui, noi_nhan)
    bay_m = dai_m(duong) if duong else None

    # Bước 2: kiểm tra từng điều kiện
    dieu_kien = [
        ("Hàng đủ nhẹ", 0 < can_nang_kg <= ts.CAN_NANG_TOI_DA_KG,
         f"{can_nang_kg:g} kg, tối đa {ts.CAN_NANG_TOI_DA_KG:g} kg"),
        ("Cửa hàng ở gần một trung tâm", met_xe <= ts.SHIPPER_CHAY_TOI_DA_KM * 1000,
         f"shipper chạy {met_xe / 1000:.1f} km tới {noi_gui['ten']}, tối đa {ts.SHIPPER_CHAY_TOI_DA_KM:g} km"),
        ("Người nhận ở gần một tủ", di_bo_nhan <= ts.BAN_KINH_PHUC_VU_M,
         f"cách {noi_nhan['ten']} {di_bo_nhan:.0f} m, tối đa {ts.BAN_KINH_PHUC_VU_M} m"),
        ("Có đường tránh vùng cấm", duong is not None,
         f"luôn cách vùng cấm ít nhất {ts.CACH_VUNG_CAM_M} m" if duong else "vùng cấm chặn mất đường"),
    ]
    if duong:
        dieu_kien.append(("Quãng bay không quá xa", bay_m <= ts.QUANG_BAY_TOI_DA_KM * 1000,
                          f"{bay_m / 1000:.1f} km, tối đa {ts.QUANG_BAY_TOI_DA_KM:g} km"))

    # Bước 3: phải đạt TẤT CẢ thì mới nhận
    nhan = all(dat for _, dat, _ in dieu_kien)
    phut = bay_m / ts.TOC_DO_M_GIAY / 60 + ts.PHUT_LEN_XUONG if duong else None
    toi_trung_tam = phut_xe + ts.PHUT_NHAN_HANG
    return {
        "nhan": nhan,
        "cua_hang": cua_hang,
        "noi_gui": noi_gui,                                     # trung tâm nhận hàng của shipper
        "noi_nhan": noi_nhan,
        "duong": duong,
        "bay_thang_km": round(bay_thang_m / 1000, 2),
        "bay_km": round(bay_m / 1000, 2) if duong else None,
        "km_shipper": round(met_xe / 1000, 2),
        "phut_shipper": round(toi_trung_tam, 1),                # shipper chạy tới trung tâm và giao hàng cho họ
        "phut_bay": round(phut, 1) if duong else None,
        "phut_tong": round(toi_trung_tam + phut, 1) if duong else None,
        "phut_xe_may": round(xe_may(cua_hang, nguoi_nhan)[1], 1),   # để so: shipper chạy thẳng tới khách
        "dieu_kien": [{"ten": t, "dat": d, "chi_tiet": c.replace(".", ",")} for t, d, c in dieu_kien],
    }
