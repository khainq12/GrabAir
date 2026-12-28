"""CỔNG CHO DRONE: máy tính nhỏ trên drone nhắn vào đây vài lần mỗi giây.

Drone gửi: tôi ở đâu, còn bao nhiêu pin, xong chặng chưa.
Máy chủ trả lời: bay chặng nào, theo đường nào, vùng nào đang cấm.
Mất sóng thì drone tự tính đường về trung tâm gần nhất, vì lúc đó không hỏi máy chủ được.
"""
import hmac
import time

from flask import Blueprint, jsonify, request

import chang_bay
import chon_drone
import csdl
import drone_ao
import duong_bay
import tham_so as ts
from nhan_don import TRUNG_TAM, diem_gan_nhat, khoang_cach_m

cong = Blueprint("drone", __name__, url_prefix="/api/drone")


khoa_da_doc = {}        # drone nhắn vài lần mỗi giây, nhớ khoá để khỏi hỏi CSDL từng lần. Đổi khoá thì bật lại máy chủ


def dung_khoa(ma, khoa):
    if ma not in khoa_da_doc:
        co = csdl.hoi("SELECT khoa_bi_mat FROM drone WHERE ma = ? AND khoa_bi_mat IS NOT NULL", ma)
        if not co:
            return False
        khoa_da_doc[ma] = co[0]["khoa_bi_mat"]
    return hmac.compare_digest(khoa_da_doc[ma].encode(), khoa.encode())


@cong.post("/<ma>/tin")
def nhan_tin(ma):
    """Một lần drone nhắn về."""
    if not dung_khoa(ma, request.headers.get("X-Khoa-Drone", "")):
        return jsonify(loi="Sai khoá drone"), 401
    try:
        d = request.get_json()
        vi_tri, pin = [float(v) for v in d["vi_tri"]], float(d["pin"])
        if len(vi_tri) != 2 or not (-90 <= vi_tri[0] <= 90 and -180 <= vi_tri[1] <= 180 and 0 <= pin <= 100):
            raise ValueError
        dang_bay, xong_chang, con_diem = bool(d["dang_bay"]), d.get("xong_chang"), int(d.get("con_diem") or 0)
        dang_theo = (d.get("chang"), d.get("ban"))      # drone đang bay theo đường nào
    except Exception:
        return jsonify(loi="Thiếu hoặc sai dữ liệu"), 400

    with drone_ao.KHOA:
        drone = next(x for x in chon_drone.DRONE if x["ma"] == ma)
        if not drone["that"]:
            if drone["chang"]:
                return jsonify(loi="Drone ảo cùng mã đang bay, chờ nó về đã"), 409
            if not dang_bay and khoang_cach_m(vi_tri, diem_gan_nhat(vi_tri)["vi_tri"]) > ts.SAI_SO_TOI_NOI_M:
                return jsonify(loi="Drone không đỗ ở trung tâm hay tủ nào"), 409
            ket_noi(drone, vi_tri, dang_bay)
        co_song_lai = drone["mat_song"]
        drone["nghe_luc"], drone["mat_song"] = time.monotonic(), False
        drone["vi_tri"], drone["pin"] = vi_tri, pin

        chang = chang_dang_bay(drone)
        if chang and dang_bay:
            chang["cho_giay"] = 0
        toi_noi = chang and khoang_cach_m(vi_tri, chang["toi"]["vi_tri"]) < ts.SAI_SO_TOI_NOI_M
        if toi_noi and (xong_chang == chang["ma"] or (not dang_bay and chang["cho_giay"] <= 0)):   # đã bay và đã đỗ đúng chỗ
            drone_ao.het_chang(drone)
        elif chang and co_song_lai:
            drone_ao.tinh_lai_duong(drone)          # trong lúc mất sóng nó có thể đã bay chỗ khác
        elif chang and chang["duong"] and dang_theo == (chang["ma"], chang["ban"]) and 0 < con_diem < len(chang["duong"]):
            chang["duong"] = [vi_tri, *chang["duong"][-con_diem:]]      # bỏ những chỗ rẽ đã đi qua
        if not drone["chang"] and not drone["hong"]:
            drone["ban"] = False
        return jsonify(tra_loi(drone))


def chang_dang_bay(drone):
    """Chặng drone phải bay lúc này. None nếu không có việc, hoặc đang ở trung tâm chờ shipper mang hàng tới."""
    return drone["chang"][0] if drone["chang"] and not drone_ao.cho_hang(drone) else None


def ket_noi(drone, vi_tri, dang_bay):
    """Drone thật vừa bật lên: thay cho drone ảo cùng mã."""
    drone["that"] = True
    drone["dang_o"] = diem_gan_nhat(vi_tri)["ma"]
    if dang_bay:        # máy chủ vừa khởi động lại trong lúc nó đang bay: gọi về trung tâm
        drone["ban"], drone["don"] = True, {"so": None, "giay": 0, "xong": True}
        drone["chang"] = [chang_bay.chang_moi("Quay về trung tâm", diem_gan_nhat(vi_tri, TRUNG_TAM), 0, vi_tri, dang_bay=True)]


def tra_loi(drone):
    """Việc cần làm tiếp. Không có chặng nào thì drone đỗ yên."""
    chang = chang_dang_bay(drone)
    return {
        "ha_canh_ngay": drone["hong"],
        "chang": chang and {"ma": chang["ma"], "ban": chang["ban"], "viec": chang["ten"], "toi": chang["toi"]["ma"], "kg": chang["kg"],
                            "do_cao_m": ts.DO_CAO_BAY_M, "duong": chang["duong"]},
        "tram": diem_gan_nhat(drone["vi_tri"], TRUNG_TAM)["vi_tri"],
        "vung_cam": [{"tam": v["tam"], "ban_kinh_m": v["ban_kinh_m"]} for v in duong_bay.VUNG_CAM],
    }


def nghe_ngong():
    """Lâu không nghe drone thật nhắn thì coi như mất sóng."""
    for drone in chon_drone.DRONE:
        if drone["that"] and time.monotonic() - drone["nghe_luc"] > ts.MAT_LIEN_LAC_GIAY:
            drone["mat_song"] = drone["ban"] = True
