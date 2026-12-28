"""PHẦN 2. ĐƯỜNG BAY: bay đường nào ngắn nhất mà không vào vùng cấm?

Vào : điểm đầu, điểm cuối, danh sách vùng cấm (mỗi vùng là một hình tròn).
Ra  : danh sách các điểm phải bay qua, hoặc None nếu không có đường.
"""
import heapq
import json
import math
from pathlib import Path

import tham_so as ts

VUNG_CAM = json.loads((Path(__file__).parent / "du_lieu" / "vung_cam.json").read_text(encoding="utf-8"))

MET_MOI_DO = 111_320
SO_COC = 12     # số cọc cắm quanh mỗi vùng cấm


def sang_met(vi_tri, goc):
    """Đổi [vĩ độ, kinh độ] thành (x, y) tính bằng mét, coi điểm goc là (0, 0)."""
    co = math.cos(math.radians(goc[0]))
    return (vi_tri[1] - goc[1]) * MET_MOI_DO * co, (vi_tri[0] - goc[0]) * MET_MOI_DO


def sang_do(diem, goc):
    """Đổi ngược lại, từ mét về [vĩ độ, kinh độ]."""
    co = math.cos(math.radians(goc[0]))
    return [goc[0] + diem[1] / MET_MOI_DO, goc[1] + diem[0] / MET_MOI_DO / co]


def cach_doan_thang(tam, a, b):
    """Đoạn bay a-b có lúc nào gần tâm nhất thì cách bao nhiêu mét?"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    dai2 = dx * dx + dy * dy
    # t = 0 là ở a, t = 1 là ở b, t = 0.5 là ở giữa
    t = 0 if dai2 == 0 else ((tam[0] - a[0]) * dx + (tam[1] - a[1]) * dy) / dai2
    t = max(0, min(1, t))
    return math.dist(tam, (a[0] + t * dx, a[1] + t * dy))


def bay_thang_duoc(a, b, vung):
    """Đoạn a-b có tránh được mọi vùng cấm không?"""
    return all(cach_doan_thang(tam, a, b) >= r - 0.01 for tam, r in vung)


def tim_duong(dau, cuoi, vung_cam):
    # Bước 1: đổi sang mét, nới mỗi vùng cấm rộng thêm một khoảng an toàn
    vung = [(sang_met(v["tam"], dau), v["ban_kinh_m"] + ts.CACH_VUNG_CAM_M) for v in vung_cam]

    # Bước 2: các điểm có thể đi qua = điểm đầu, điểm cuối, và các cọc quanh mỗi vùng cấm
    diem = [sang_met(dau, dau), sang_met(cuoi, dau)]
    for (x, y), r in vung:
        r_coc = r / math.cos(math.pi / SO_COC)      # cắm hơi xa ra để nối hai cọc không cắt vào vùng
        for i in range(SO_COC):
            goc = 2 * math.pi * i / SO_COC
            diem.append((x + r_coc * math.cos(goc), y + r_coc * math.sin(goc)))

    # Bước 3: tìm đường ngắn nhất (thuật toán Dijkstra)
    # Luôn xét điểm gần điểm đầu nhất trước, lan dần tới khi chạm điểm cuối.
    cho_xet = [(0, 0, [0])]         # (đã bay bao nhiêu mét, đang ở điểm số mấy, đã qua những điểm nào)
    da_xong = set()
    while cho_xet:
        da_bay, i, qua = heapq.heappop(cho_xet)
        if i == 1:                  # điểm số 1 là điểm cuối
            return [dau, *(sang_do(diem[k], dau) for k in qua[1:-1]), cuoi]
        if i in da_xong:
            continue
        da_xong.add(i)
        for j in range(len(diem)):
            if j not in da_xong and bay_thang_duoc(diem[i], diem[j], vung):
                heapq.heappush(cho_xet, (da_bay + math.dist(diem[i], diem[j]), j, qua + [j]))
    return None                     # đã thử hết mà không tới được


da_tinh = {}        # đường giữa các trung tâm và tủ dùng đi dùng lại, nhớ để khỏi tính nhiều lần


def giua_hai_diem(a, b):
    """Đường bay giữa hai điểm cố định. Vùng cấm đổi thì khoá đổi theo, nên tự tính lại."""
    khoa = (a["ma"], b["ma"], ts.CACH_VUNG_CAM_M, str([(v["tam"], v["ban_kinh_m"]) for v in VUNG_CAM]))
    if khoa not in da_tinh:
        if len(da_tinh) > 500:
            da_tinh.clear()
        da_tinh[khoa] = tim_duong(a["vi_tri"], b["vi_tri"], VUNG_CAM)
    return da_tinh[khoa] and list(da_tinh[khoa])


def tim_duong_dang_bay(cho, cuoi, vung_cam):
    """Như tim_duong, nhưng nếu drone đang lọt trong vùng cấm mới thì ra khỏi đó trước."""
    vung = [(sang_met(v["tam"], cho), v["ban_kinh_m"] + ts.CACH_VUNG_CAM_M) for v in vung_cam]
    dang_lot = [(tam, r) for tam, r in vung if math.hypot(*tam) < r - 0.01]
    if not dang_lot:
        return tim_duong(cho, cuoi, vung_cam)
    # Thử 36 hướng quanh vùng đang lọt vào, lấy chỗ thoát gần nhất
    cua = [(x + (r + 1) * math.cos(math.radians(g)), y + (r + 1) * math.sin(math.radians(g)))
           for (x, y), r in dang_lot for g in range(0, 360, 10)]
    cua = [c for c in cua if all(math.dist(c, tam) >= r for tam, r in vung)]
    if not cua:
        return None
    ra = sang_do(min(cua, key=lambda c: math.hypot(*c)), cho)
    tiep = tim_duong(ra, cuoi, vung_cam)
    return [cho, *tiep] if tiep else None
