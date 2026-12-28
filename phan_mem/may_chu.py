"""MÁY CHỦ: nhận yêu cầu từ trang web, gọi đúng phần xử lý, trả kết quả.

Chạy: python may_chu.py   rồi mở http://localhost:5000
"""
import json
import math
import os
import threading
from pathlib import Path

from flask import Flask, Response, jsonify, render_template_string, request, send_from_directory

import chon_drone
import cong_doi_tac
import cong_drone
import csdl
import dieu_phoi
import drone_ao
import duong_bay
import mo_tu
import nhan_don
import qua_han
import tan_nha

THU_MUC = Path(__file__).parent
app = Flask(__name__)
app.register_blueprint(cong_doi_tac.cong)
app.register_blueprint(cong_drone.cong)


@app.get("/")
def trang_chu():
    return send_from_directory(THU_MUC / "trang", "dieu_phoi.html")


@app.get("/trang/<ten>")
def tep_giao_dien(ten):
    return send_from_directory(THU_MUC / "trang", ten)


@app.get("/ban-do")
def ban_do():
    """Đường và sông để vẽ nền, trung tâm và tủ, vùng cấm, drone."""
    nen = json.loads((THU_MUC / "du_lieu" / "ban_do.json").read_text(encoding="utf-8"))
    return jsonify(nen=nen, diem=nhan_don.DIEM, vung_cam=duong_bay.VUNG_CAM, drone=chon_drone.DRONE,
                   cach_vung_cam_m=nhan_don.ts.CACH_VUNG_CAM_M, ban_kinh_m=nhan_don.ts.BAN_KINH_PHUC_VU_M,
                   nhanh_gap=nhan_don.ts.NHANH_GAP, khach=csdl.cac_khach())


def doc_don():
    """Mở đơn được gửi lên, kiểm tra dữ liệu. Sai thì báo lỗi."""
    d = request.get_json()
    so = [float(x) for x in (d["can_nang_kg"], *d["nguoi_gui"], *d["nguoi_nhan"])]
    if len(d["nguoi_gui"]) != 2 or len(d["nguoi_nhan"]) != 2 or not all(math.isfinite(x) for x in so):
        raise ValueError
    return so[0], so[1:3], so[3:5]


@app.post("/don")
def don():
    """Hỏi thử: đơn này giao được không? Chưa cho drone bay."""
    try:
        d = doc_don()
    except Exception:
        return jsonify(loi="Đơn thiếu hoặc sai dữ liệu"), 400
    with drone_ao.KHOA:
        return jsonify(dieu_phoi.xet_don(*d))


@app.post("/giao")
def giao():
    """Giao thật: xét lại đơn, được thì cho drone bay (phần 4)."""
    try:
        d = doc_don()
        khach = request.get_json().get("khach")             # người nhận là ai, không gửi thì lấy khách mẫu đầu tiên
        if khach is not None and khach not in [k["id"] for k in csdl.cac_khach()]:
            raise ValueError
    except Exception:
        return jsonify(loi="Đơn thiếu hoặc sai dữ liệu"), 400
    with drone_ao.KHOA:
        return jsonify(dieu_phoi.giao(*d, khach))


def mo_ta(m):
    """Một câu nói drone đang làm gì."""
    if m["hong"]:
        return "Đã hạ cánh khẩn cấp, cần người tới lấy"
    if not m["chang"]:
        ten = next(d["ten"] for d in nhan_don.DIEM if d["ma"] == m["dang_o"])
        sac = not m["that"] and m["dang_o"] in chon_drone.MA_TRUNG_TAM and m["pin"] < 100
        return f"ở {ten}" + (", đang sạc" if sac else "") + (", mất sóng" if m["mat_song"] else "")
    chang = m["chang"][0]
    if drone_ao.cho_hang(m) and not m["cho_doi"]:
        return f"Ở {m['don']['trung_tam']['ten']}, chờ shipper mang hàng tới"
    if m["cho_doi"] > 0:
        return "Đứng chờ: " + ("mất sóng" if m["mat_song"] else "vùng cấm chặn đường")
    return ("Mất sóng, tự bay. " if m["mat_song"] else "") + f"{chang['ten']}, tới {chang['toi']['ten']}" + \
        (" (cất cánh)" if chang["cho_giay"] > 0 else "")


def shipper(don):
    """Shipper đang chạy từ cửa hàng tới trung tâm: đang ở đâu, còn mấy phút? Bản thử coi như chạy thẳng, đều."""
    if not don or don["xong"] or don["cho_hang"] <= 0:
        return None
    a, b, t = don["cua_hang"], don["trung_tam"]["vi_tri"], 1 - don["cho_hang"] / don["tong_cho"]
    return {"cua_hang": a, "trung_tam": b, "vi_tri": [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])], "phut": don["cho_hang"] / 60}


@app.get("/trang-thai")
def trang_thai():
    """Trang web hỏi liên tục: các drone đang ở đâu, đơn nào xong rồi?"""
    with drone_ao.KHOA:
        ds = []
        for m in chon_drone.DRONE:
            chang = m["chang"][0] if m["chang"] else None
            ds.append({"ma": m["ma"], "ten": m["ten"], "dang_o": m["dang_o"], "pin": max(0, m["pin"]), "ban": m["ban"],
                       "vi_tri": m["vi_tri"], "viec": chang and chang["ten"], "mo_ta": mo_ta(m),
                       "mat_song": m["mat_song"], "hong": m["hong"], "that": m["that"], "phut_con": cong_doi_tac.phut_con_lai(m),
                       "so_don": m["don"] and m["don"]["so"], "cho_doi": m["cho_doi"] > 0, "kg": chang and chang["kg"], "toi": chang and chang["toi"]["ten"],
                       "duong": chang and chang["duong"], "cat_canh": bool(chang and chang["cho_giay"] > 0),
                       "cho_hang": drone_ao.cho_hang(m), "shipper": shipper(m["don"]),
                       "sac": not chang and not m["hong"] and not m["that"] and m["dang_o"] in chon_drone.MA_TRUNG_TAM and m["pin"] < 100})
    return jsonify(drone=ds, don=csdl.don_de_xem(20), o_tu=csdl.cac_o())


@app.post("/drone")
def sua_drone():
    """Đổi pin hoặc trạng thái bận của một drone, để thử tình huống."""
    try:
        d = request.get_json()
        drone = next(x for x in chon_drone.DRONE if x["ma"] == d["ma"])
        pin = float(d["pin"])
        if not 0 <= pin <= 100 or not isinstance(d["ban"], bool):
            raise ValueError
    except Exception:
        return jsonify(loi="Dữ liệu drone thiếu hoặc sai"), 400
    if drone.get("that"):
        return jsonify(loi="Drone thật tự báo pin, không sửa tay được"), 400
    if drone.get("chang") or drone.get("hong"):
        return jsonify(loi="Drone đang bay hoặc đang chờ người tới lấy"), 400
    drone["pin"], drone["ban"] = pin, d["ban"]
    return jsonify(chon_drone.DRONE)


@app.post("/su-co")
def tao_su_co():
    """Giả làm sự cố cho một drone, để xem nó xử lý thế nào."""
    try:
        d = request.get_json()
        drone = next(x for x in chon_drone.DRONE if x["ma"] == d["ma"])
        if d["loai"] not in ("mat_song", "co_song", "tut_pin"):
            raise ValueError
    except Exception:
        return jsonify(loi="Dữ liệu sự cố thiếu hoặc sai"), 400
    if drone["that"]:
        return jsonify(loi="Drone thật: muốn thử mất sóng thì tắt chương trình trên drone"), 400
    with drone_ao.KHOA:
        if d["loai"] == "tut_pin":
            drone["pin"] = max(0, drone["pin"] - 30)
        else:
            drone["mat_song"] = d["loai"] == "mat_song"
            if not drone["chang"] and not drone["hong"]:
                drone["ban"] = drone["mat_song"]
    return jsonify(ok=True)


@app.post("/mo-tu")
def quet_o_tu():
    """Máy quét ở tủ gọi vào đây. Tủ nào, đọc được mã gì -> có mở không, mở ô mấy."""
    try:
        d = request.get_json()
        tu, ma = str(d["tu"]), str(d["ma"]).strip()
        if tu not in [x["ma"] for x in nhan_don.TU] or not ma or len(ma) > 100:
            raise ValueError
    except Exception:
        return jsonify(loi="Thiếu mã hoặc sai tủ"), 400
    return jsonify(mo_tu.mo(tu, ma))


@app.get("/qr/<int:id_quyen>")
def anh_qr(id_quyen):
    """Ảnh QR của một người. Dùng thật thì chỉ hiện trong ứng dụng, sau khi người đó đăng nhập."""
    quyen = csdl.hoi("SELECT ma_qr FROM quyen_mo_tu WHERE id = ?", id_quyen)
    if not quyen:
        return jsonify(loi="Không có QR này"), 404
    return Response(mo_tu.ve_qr(quyen[0]["ma_qr"]), mimetype="image/png")


@app.post("/don/<int:so_don>/<viec>")
def lam_voi_don(so_don, viec):
    """Khách đặt giao tận nhà, shipper báo đã giao xong, khách xin thêm giờ, hoặc trung tâm đã nhận hàng của shipper."""
    lam = {"dat": tan_nha.dat, "xong": tan_nha.xong, "gia-han": qua_han.gia_han,
           "toi-trung-tam": drone_ao.hang_toi_trung_tam}.get(viec)
    if lam is None:
        return jsonify(loi="Không có việc này"), 404
    with drone_ao.KHOA:
        loi = lam(so_don)
    return (jsonify(loi=loi), 400) if loi else jsonify(ok=True)


@app.post("/doc-qr")
def doc_qr():
    """Trang web gửi ảnh từ camera, trả về mã đọc được."""
    return jsonify(ma=mo_tu.doc_qr(request.get_data()))


@app.get("/csdl")
def xem_csdl():
    """Trang xem các bảng trong CSDL, mỗi bảng 20 dòng mới nhất."""
    bang = {t: csdl.hoi(f"SELECT TOP 20 * FROM {t} ORDER BY 1 DESC")
            for t in ("don_hang", "giao_tan_nha", "quyen_mo_tu", "lan_quet", "nhat_ky",
                      "nguoi_dung", "doi_tac", "o_tu", "diem", "drone")}
    for d in bang["doi_tac"] + bang["drone"]:
        d["khoa_bi_mat"] = "(giấu)"
    return render_template_string((THU_MUC / "trang" / "csdl.html").read_text(encoding="utf-8"), bang=bang)


@app.post("/drone/dat-lai")
def dat_lai_drone():
    with drone_ao.KHOA:
        drone_ao.dat_lai()
    return jsonify(chon_drone.DRONE)


@app.post("/vung-cam")
def them_vung_cam():
    """Thêm một vùng cấm lúc đang chạy. Tắt máy chủ là mất."""
    try:
        d = request.get_json()
        vi_do, kinh_do, r = float(d["tam"][0]), float(d["tam"][1]), float(d["ban_kinh_m"])
        if not all(math.isfinite(x) for x in (vi_do, kinh_do)) or not 10 <= r <= 5000:
            raise ValueError
    except Exception:
        return jsonify(loi="Vùng cấm thiếu hoặc sai dữ liệu"), 400
    if len(duong_bay.VUNG_CAM) >= 15:
        return jsonify(loi="Đã đủ 15 vùng cấm, hãy xoá bớt"), 400
    with drone_ao.KHOA:
        duong_bay.VUNG_CAM.append({"ten": "Vùng vừa thêm", "tam": [vi_do, kinh_do], "ban_kinh_m": r, "tam_thoi": True})
        drone_ao.tinh_lai_duong()       # drone đang bay phải né ngay
    return jsonify(duong_bay.VUNG_CAM)


@app.delete("/vung-cam")
def xoa_vung_cam():
    """Xoá các vùng vừa thêm, giữ lại vùng có trong file."""
    with drone_ao.KHOA:
        duong_bay.VUNG_CAM[:] = [v for v in duong_bay.VUNG_CAM if not v.get("tam_thoi")]
        drone_ao.tinh_lai_duong()
    return jsonify(duong_bay.VUNG_CAM)


if __name__ == "__main__":
    if os.environ.get("WERKZEUG_RUN_MAIN"):     # Flask chạy file này hai lần (một bản chỉ để canh sửa mã), việc ngầm chỉ được chạy một lần
        drone_ao.khoi_dong()
        for viec in (drone_ao.chay_mai,         # cho drone ảo bay
                     cong_doi_tac.bao_mai,      # báo tin cho đối tác
                     qua_han.xem_mai):          # rà hàng không ai lấy
            threading.Thread(target=viec, daemon=True).start()
    app.run(port=5000, use_reloader=True)   # tự khởi động lại khi sửa mã
