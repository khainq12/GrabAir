"""ỨNG DỤNG ĐỐI TÁC (bản mẫu): đóng vai một ứng dụng giao đồ có sẵn, thêm lựa chọn giao bằng GrabAir.

Chạy: python mau/ung_dung_doi_tac.py rồi mở http://127.0.0.1:5001
Chương trình này không đụng vào CSDL của GrabAir, chỉ gọi qua cổng như một công ty khác.
"""
import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

import cv2
import requests
from flask import Flask, Response, jsonify, request, send_from_directory

THU_MUC = Path(__file__).parent
GRABAIR = os.environ.get("GRABAIR_URL", "http://127.0.0.1:5000")
MA = "MAU"
app = Flask(__name__)
app.json.ensure_ascii = False
da_nhan, tin_nhan = set(), []       # các tin GrabAir báo về

# Khách và cửa hàng nằm sẵn trong ứng dụng của họ (dữ liệu mẫu)
KHACH = {"ma": "KH-APP-1", "ho_ten": "Khách thử C", "sdt": "0000000303", "dia_chi": "Nhà mẫu, cạnh Bệnh viện"}
HANG = {"ten": "Nhà thuốc mẫu", "mon": "Thuốc theo đơn", "kg": 0.5, "gui": [20.9800, 105.7850], "nhan": [20.9725, 105.7760]}


def khoa():
    return json.loads((THU_MUC / "khoa.json").read_text(encoding="utf-8"))[MA]


def ky(luc, viec, than):
    return hmac.new(khoa().encode(), f"{luc}\n{viec}\n".encode() + than, hashlib.sha256).hexdigest()


def goi(viec, duong, noi_dung=None):
    """Gọi GrabAir, kèm chữ ký."""
    than = json.dumps(noi_dung, ensure_ascii=False).encode() if noi_dung is not None else b""
    luc = str(int(time.time()))
    try:
        r = requests.request(viec, GRABAIR + "/api/v1" + duong, data=than, timeout=5, headers={
            "Content-Type": "application/json", "X-Doi-Tac": MA, "X-Thoi-Gian": luc,
            "X-Chu-Ky": ky(luc, f"{viec} /api/v1{duong}", than)})
        return jsonify(r.json()), r.status_code
    except requests.RequestException:
        return jsonify(loi="Chưa gọi được GrabAir. Kiểm tra máy chủ điều phối đã bật chưa"), 502


@app.get("/")
def trang():
    return send_from_directory(THU_MUC, "ung_dung_doi_tac.html")


@app.get("/hang")
def hang():
    return jsonify(khach=KHACH, hang=HANG)


@app.post("/hoi-thu")
def hoi_thu():
    return goi("POST", "/hoi-thu", {"can_nang_kg": HANG["kg"], "noi_gui": HANG["gui"], "noi_nhan": HANG["nhan"]})


@app.post("/dat")
def dat():
    """Khách bấm đặt. Mã đơn do trang tạo, nên bấm hai lần vẫn là một đơn."""
    ma = str(request.get_json().get("ma_don", ""))[:50] or "APP-" + secrets.token_hex(4)
    return goi("POST", "/don", {"ma_don": ma, "can_nang_kg": HANG["kg"], "noi_gui": HANG["gui"], "noi_nhan": HANG["nhan"], "nguoi_nhan": KHACH})


@app.get("/don/<ma>")
def xem(ma):
    return goi("GET", f"/don/{ma}")


@app.post("/don/<ma>/<viec>")
def lam(ma, viec):
    """Khách bấm nút: tan-nha (nhờ shipper), gia-han (xin thêm giờ), huy (huỷ đơn)."""
    if viec not in ("tan-nha", "gia-han", "huy"):
        return jsonify(loi="Không có việc này"), 404
    return goi("POST", f"/don/{ma}/{viec}", {})


@app.get("/qr/<ma_qr>")
def qr(ma_qr):
    """GrabAir gửi mã dạng chữ, ứng dụng tự vẽ thành hình QR."""
    anh = cv2.QRCodeEncoder_create().encode(ma_qr[:60])
    anh = cv2.copyMakeBorder(anh, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=255)
    anh = cv2.resize(anh, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST)
    return Response(cv2.imencode(".png", anh)[1].tobytes(), mimetype="image/png")


@app.post("/bao")
def bao():
    """GrabAir tự báo khi đơn đổi trạng thái. Kiểm tra chữ ký rồi mới tin."""
    luc = request.headers.get("X-Thoi-Gian", "")
    dung = hmac.compare_digest(ky(luc, "BAO", request.get_data()).encode(), request.headers.get("X-Chu-Ky", "").encode())
    if not dung or not luc.isdigit() or abs(time.time() - int(luc)) > 300:
        return jsonify(loi="Sai chữ ký"), 401
    tin = request.get_json()
    if tin["id"] not in da_nhan:        # cùng một tin tới hai lần thì chỉ tính một
        da_nhan.add(tin["id"])
        tin_nhan.append(tin)
    return jsonify(ok=True)


@app.get("/tin/<ma>")
def cac_tin(ma):
    return jsonify([t for t in tin_nhan if t["ma_don"] == ma])


if __name__ == "__main__":
    app.run(port=int(os.environ.get("CONG", 5001)))
