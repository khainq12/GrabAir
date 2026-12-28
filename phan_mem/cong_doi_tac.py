"""CỔNG CHO ỨNG DỤNG ĐỐI TÁC: ứng dụng của họ gọi vào đây để giao hàng bằng drone.

Mỗi lần gọi phải kèm chữ ký. Hai bên cùng giữ một khoá bí mật, khoá không bao giờ được gửi đi.
Đơn đổi trạng thái thì GrabAir tự báo lại cho họ (xem bao_mai).
"""
import hashlib
import hmac
import json
import time
from functools import wraps

import requests
from flask import Blueprint, g, jsonify, request

import chon_drone
import csdl
import dieu_phoi
import drone_ao
import qua_han
import tan_nha
import tham_so as ts
from nhan_don import khoang_cach_m

cong = Blueprint("doi_tac", __name__, url_prefix="/api/v1")


# ---- Chữ ký ----
def chu_ky(khoa, thoi_gian, viec, than):
    """Trộn khoá bí mật với nội dung. Sửa một chữ trong nội dung là chữ ký khác hẳn."""
    return hmac.new(khoa.encode(), f"{thoi_gian}\n{viec}\n".encode() + than, hashlib.sha256).hexdigest()


def ten_viec(yeu_cau):
    return f"{yeu_cau.method} {yeu_cau.path}"


def can_chu_ky(ham):
    """Kiểm tra trước khi cho vào: ai gọi, có đúng chữ ký không, có phải tin cũ gửi lại không."""
    @wraps(ham)
    def kiem_tra(*a, **k):
        ma, luc, ky = (request.headers.get(x, "") for x in ("X-Doi-Tac", "X-Thoi-Gian", "X-Chu-Ky"))
        doi_tac = csdl.hoi("SELECT ma, khoa_bi_mat FROM doi_tac WHERE ma = ? AND khoa_bi_mat IS NOT NULL", ma)
        dung = bool(doi_tac) and hmac.compare_digest(
            chu_ky(doi_tac[0]["khoa_bi_mat"], luc, ten_viec(request), request.get_data()).encode(), ky.encode())
        if not dung:
            return jsonify(loi="Sai chữ ký"), 401
        if not luc.isdigit() or abs(time.time() - int(luc)) > ts.TIN_CU_GIAY:
            return jsonify(loi="Tin quá cũ hoặc sai giờ"), 401
        g.doi_tac = ma
        return ham(*a, **k)
    return kiem_tra


# ---- Những việc đối tác gọi được ----
def doc_don(d):
    so = [float(v) for v in (d["can_nang_kg"], *d["noi_gui"], *d["noi_nhan"])]
    if len(d["noi_gui"]) != 2 or len(d["noi_nhan"]) != 2 or not all(abs(v) < 1000 for v in so):
        raise ValueError
    return so[0], so[1:3], so[3:5]


def ly_do_tu_choi(kq):
    return next((f"{d['ten']}: {d['chi_tiet']}" for d in kq["dieu_kien"] if not d["dat"]), None)


@cong.post("/hoi-thu")
@can_chu_ky
def hoi_thu():
    """Hỏi trước khi khách bấm đặt: giao được không, mất bao lâu?"""
    try:
        d = doc_don(request.get_json())
    except Exception:
        return jsonify(loi="Thiếu hoặc sai dữ liệu"), 400
    with drone_ao.KHOA:
        kq = dieu_phoi.xet_don(*d)
    return jsonify(giao_duoc=kq["nhan"], ly_do=ly_do_tu_choi(kq), phut=kq["phut_tong"] if kq["nhan"] else None,
                   phut_shipper=kq["phut_shipper"] if kq["nhan"] else None, phut_bay=kq["phut_bay"] if kq["nhan"] else None,
                   trung_tam=kq["noi_gui"]["ten"], nhan_tai=kq["noi_nhan"]["ten"])


@cong.post("/don")
@can_chu_ky
def tao_don():
    """Tạo đơn. Gửi lại cùng ma_don thì trả về đơn cũ, không tạo thêm."""
    try:
        d = request.get_json()
        kg, gui, nhan = doc_don(d)
        n, ma_don = d["nguoi_nhan"], str(d["ma_don"])
        khach = [str(n[k]).strip() for k in ("ma", "ho_ten", "sdt")] + [str(n.get("dia_chi") or "")]
        if not 1 <= len(ma_don) <= 50 or not all(khach[:3]) or [len(v) > m for v, m in zip(khach, (50, 100, 15, 200))].count(True):
            raise ValueError
    except Exception:
        return jsonify(loi="Thiếu hoặc sai dữ liệu"), 400
    with drone_ao.KHOA:
        if tim_don(ma_don):
            return jsonify(tom_tat(tim_don(ma_don)))
        kq = dieu_phoi.xet_don(kg, gui, nhan)
        if not kq["nhan"]:
            return jsonify(loi="Không giao bằng drone được", ly_do=ly_do_tu_choi(kq)), 409
        id_khach = csdl.luu_khach(g.doi_tac, *khach)
        if id_khach is None:
            return jsonify(loi="Mã người nhận này là của shipper"), 400
        drone_ao.giao(kq, kg, id_khach, ma_don)
        return jsonify(tom_tat(tim_don(ma_don))), 201


@cong.get("/don/<ma_don>")
@can_chu_ky
def xem_don(ma_don):
    """Đơn tới đâu rồi, drone đang ở đâu, QR là gì?"""
    don = tim_don(ma_don)
    if not don:
        return jsonify(loi="Không có đơn này"), 404
    with drone_ao.KHOA:
        return jsonify(tom_tat(don))


@cong.post("/don/<ma_don>/tan-nha")
@can_chu_ky
def dat_tan_nha(ma_don):
    """Khách đặt thêm shipper mang từ tủ về nhà."""
    return lam_voi_don(ma_don, tan_nha.dat)


@cong.post("/don/<ma_don>/gia-han")
@can_chu_ky
def gia_han(ma_don):
    """Khách chưa ra lấy kịp, xin thêm giờ. Mỗi đơn một lần."""
    return lam_voi_don(ma_don, qua_han.gia_han)


@cong.post("/don/<ma_don>/huy")
@can_chu_ky
def huy(ma_don):
    """Huỷ đơn: được khi hàng chưa rời chỗ gửi, hoặc đã nằm trong tủ."""
    return lam_voi_don(ma_don, dieu_phoi.huy)


def lam_voi_don(ma_don, viec):
    """Tìm đơn rồi làm một việc với nó. viec trả về câu lỗi, None là được."""
    don = tim_don(ma_don)
    if not don:
        return jsonify(loi="Không có đơn này"), 404
    with drone_ao.KHOA:
        loi = viec(don["so"])
    return (jsonify(loi=loi), 409) if loi else jsonify(ok=True)


def tim_don(ma_don):
    """Đối tác nào chỉ thấy đơn của đối tác đó."""
    don = csdl.hoi("""SELECT d.so FROM don_hang d JOIN nguoi_dung n ON n.id = d.nguoi_nhan
                      WHERE d.ma_don_ben_ho = ? AND n.ma_doi_tac = ?""", ma_don, g.doi_tac)
    return csdl.mot_don(don[0]["so"]) if don else None


def phut_con_lai(drone):
    """Còn bao nhiêu phút nữa hàng tới tủ? None nếu đang vướng, chưa tính được."""
    giay = 0
    for chang in drone["chang"]:
        if chang["duong"] is None:
            return None
        if chang["ten"] == "Đang giao":                 # drone tới sớm thì cũng phải chờ shipper mang hàng tới
            giay = max(giay, drone["don"]["cho_hang"])
        met = sum(khoang_cach_m(a, b) for a, b in zip(chang["duong"], chang["duong"][1:]))
        giay += max(0, chang["cho_giay"]) + met / ts.TOC_DO_M_GIAY
        if chang["ten"] == "Đang giao":
            return round(giay / 60, 1)
    return None


def tom_tat(don):
    """Những gì đối tác được biết về một đơn."""
    kq = {"ma_don": don["ma_don_ben_ho"], "so_don": don["so"], "trang_thai": don["trang_thai"], "ly_do": don["ly_do"],
          "trung_tam": don["tu"], "tu_nhan": don["den"], "o_tu": don["so_o"], "drone": don["drone"],
          "han_lay": don["han_lay"] and str(don["han_lay"]), "da_gia_han": don["da_gia_han"],
          "tan_nha": don["tan_nha"], "vi_tri_drone": None, "phut_con_lai": None,
          "qr": [{"cua": q["ho_ten"], "vai_tro": q["vai_tro"], "ma": q["ma_qr"]} for q in don["quyen"]
                 if q["vai_tro"] != "nhan_vien"]}         # QR của nhân viên mình thì không đưa cho họ
    for m in chon_drone.DRONE:
        if m.get("don") and m["don"]["so"] == don["so"] and don["trang_thai"] in ("Shipper đang lấy hàng", "Đang đi giao"):
            kq["vi_tri_drone"], kq["phut_con_lai"] = m["vi_tri"], phut_con_lai(m)
            kq["phut_shipper"] = round(m["don"]["cho_hang"] / 60, 1)           # shipper còn chừng này phút phải tới trung tâm
    return kq


# ---- Tự báo lại cho đối tác ----
def bao_mot_luot(gui=requests.post):
    """Gửi các dòng nhật ký chưa báo. Bên họ không nhận được thì để đó, lượt sau gửi lại."""
    tin = csdl.hoi("""SELECT TOP 50 k.id, k.luc, k.su_kien, d.ma_don_ben_ho, d.trang_thai, p.ma, p.khoa_bi_mat, p.dia_chi_bao
                      FROM nhat_ky k
                      JOIN don_hang d   ON d.so = k.so_don
                      JOIN nguoi_dung n ON n.id = d.nguoi_nhan
                      JOIN doi_tac p    ON p.ma = n.ma_doi_tac
                      WHERE k.bao_luc IS NULL AND d.ma_don_ben_ho IS NOT NULL AND p.dia_chi_bao IS NOT NULL
                        AND k.luc > DATEADD(HOUR, -24, SYSDATETIME())
                      ORDER BY k.id""")
    hong = set()
    for t in tin:
        if t["ma"] in hong:                 # vừa gửi hỏng thì thôi, giữ đúng thứ tự
            continue
        than = json.dumps({"id": t["id"], "ma_don": t["ma_don_ben_ho"], "trang_thai": t["trang_thai"],
                           "su_kien": t["su_kien"], "luc": str(t["luc"])}, ensure_ascii=False).encode()
        luc = str(int(time.time()))
        try:
            tra_loi = gui(t["dia_chi_bao"], data=than, timeout=3, allow_redirects=False, headers={
                "Content-Type": "application/json", "X-Thoi-Gian": luc,
                "X-Chu-Ky": chu_ky(t["khoa_bi_mat"], luc, "BAO", than)})
            if not 200 <= tra_loi.status_code < 300:
                raise requests.RequestException
        except requests.RequestException:
            hong.add(t["ma"])
            continue
        with csdl.mo_csdl() as kn:
            kn.execute("UPDATE nhat_ky SET bao_luc = ? WHERE id = ?", csdl.bay_gio(), t["id"])
    return not hong


def bao_mai():
    """Chạy ngầm. Bên họ hỏng thì chờ 5 giây rồi thử lại."""
    while True:
        try:
            on = bao_mot_luot()
        except Exception as e:              # CSDL trục trặc cũng không được chết luồng này
            print("Báo đối tác bị lỗi:", type(e).__name__)
            on = False
        time.sleep(0.5 if on else 5)
