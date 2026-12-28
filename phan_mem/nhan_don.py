"""PHẦN 1. NHẬN ĐƠN: drone có giao được đơn này không?

Vào : cân nặng, vị trí người gửi, vị trí người nhận.
Ra  : nhận hay không, từng điều kiện đạt hay không, bay mất mấy phút.
"""
import json
import math
from pathlib import Path

import duong_bay
import tham_so as ts

# Danh sách trạm và tủ, đọc từ file để dễ thêm bớt
DIEM = json.loads((Path(__file__).parent / "du_lieu" / "diem.json").read_text(encoding="utf-8"))


def khoang_cach_m(a, b):
    """Đường thẳng giữa hai vị trí [vĩ độ, kinh độ], tính bằng mét."""
    bac_nam = (a[0] - b[0]) * 111_320                                 # 1 độ vĩ dài khoảng 111,32 km
    dong_tay = (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0]))  # càng xa xích đạo, 1 độ kinh càng ngắn
    return math.hypot(bac_nam, dong_tay)                              # định lý Pytago


def diem_gan_nhat(vi_tri):
    """Trạm hoặc tủ gần vị trí này nhất."""
    return min(DIEM, key=lambda d: khoang_cach_m(vi_tri, d["vi_tri"]))


def kiem_tra_don(can_nang_kg, nguoi_gui, nguoi_nhan):
    # Bước 1: tìm trạm hoặc tủ gần hai đầu nhất
    noi_gui = diem_gan_nhat(nguoi_gui)
    noi_nhan = diem_gan_nhat(nguoi_nhan)
    di_bo_gui = khoang_cach_m(nguoi_gui, noi_gui["vi_tri"])
    di_bo_nhan = khoang_cach_m(nguoi_nhan, noi_nhan["vi_tri"])
    bay_thang_m = khoang_cach_m(noi_gui["vi_tri"], noi_nhan["vi_tri"])

    # Phần 2 tìm đường tránh vùng cấm. Độ dài = cộng từng đoạn lại
    duong = duong_bay.tim_duong(noi_gui["vi_tri"], noi_nhan["vi_tri"], duong_bay.VUNG_CAM)
    bay_m = sum(khoang_cach_m(a, b) for a, b in zip(duong, duong[1:])) if duong else None

    # Bước 2: kiểm tra từng điều kiện
    dieu_kien = [
        ("Hàng đủ nhẹ", 0 < can_nang_kg <= ts.CAN_NANG_TOI_DA_KG,
         f"{can_nang_kg:g} kg, tối đa {ts.CAN_NANG_TOI_DA_KG:g} kg"),
        ("Người gửi ở gần trạm hoặc tủ", di_bo_gui <= ts.BAN_KINH_PHUC_VU_M,
         f"cách {noi_gui['ten']} {di_bo_gui:.0f} m, tối đa {ts.BAN_KINH_PHUC_VU_M} m"),
        ("Người nhận ở gần trạm hoặc tủ", di_bo_nhan <= ts.BAN_KINH_PHUC_VU_M,
         f"cách {noi_nhan['ten']} {di_bo_nhan:.0f} m, tối đa {ts.BAN_KINH_PHUC_VU_M} m"),
        ("Hai đầu là hai điểm khác nhau", noi_gui is not noi_nhan,
         f"{noi_gui['ten']} → {noi_nhan['ten']}"),
        ("Có đường tránh vùng cấm", duong is not None,
         f"luôn cách vùng cấm ít nhất {ts.CACH_VUNG_CAM_M} m" if duong else "vùng cấm chặn mất đường"),
    ]
    if duong:
        dieu_kien.append(("Quãng bay không quá xa", bay_m <= ts.QUANG_BAY_TOI_DA_KM * 1000,
                          f"{bay_m / 1000:.1f} km, tối đa {ts.QUANG_BAY_TOI_DA_KM:g} km"))

    # Bước 3: phải đạt TẤT CẢ thì mới nhận
    nhan = all(dat for _, dat, _ in dieu_kien)
    phut = bay_m / ts.TOC_DO_M_GIAY / 60 + ts.PHUT_LEN_XUONG if duong else None
    return {
        "nhan": nhan,
        "noi_gui": noi_gui,
        "noi_nhan": noi_nhan,
        "duong": duong,
        "bay_thang_km": round(bay_thang_m / 1000, 2),
        "bay_km": round(bay_m / 1000, 2) if duong else None,
        "phut_bay": round(phut, 1) if duong else None,
        "dieu_kien": [{"ten": t, "dat": d, "chi_tiet": c.replace(".", ",")} for t, d, c in dieu_kien],
    }
