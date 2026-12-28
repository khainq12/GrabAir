"""PHẦN 5A. MỞ TỦ BẰNG QR: đưa QR vào máy quét, tủ tự mở đúng ô.

Hàng tới tủ thì mỗi người được phép lấy có một QR riêng: người nhận, và shipper nếu khách đặt giao tận nhà.
Hàng không ai lấy thì nhân viên thu hồi cũng có một QR (qua_han.py).
Ai quét trước thì lấy, QR của người còn lại hết tác dụng.
"""
from datetime import timedelta

import cv2
import numpy as np

import csdl
import tham_so as ts


# Mỗi vai trò: được lấy khi đơn đang ở trạng thái nào, lấy xong thì đơn thành gì, dịch vụ tận nhà thành gì
LAY_HANG = {"khach": ("Chờ lấy", "Đã lấy", "Đã huỷ"),           # khách tự tới lấy thì thôi giao tận nhà
            "shipper": ("Chờ lấy", "Shipper đang giao", "Đang giao"),
            "nhan_vien": ("Chờ thu hồi", "Đã thu hồi", "Đã huỷ")}


def hang_toi_tu(so_don, phut_giao):
    """Hàng vừa tới tủ: cấp QR cho người nhận, và cho shipper nếu đã đặt giao tận nhà."""
    nay = csdl.bay_gio()
    with csdl.mo_csdl() as kn:
        kn.execute("UPDATE don_hang SET trang_thai = N'Chờ lấy', phut_giao = ?, toi_luc = ?, han_lay = ? WHERE so = ?",
                   phut_giao, nay, nay + timedelta(minutes=ts.QR_HET_HAN_PHUT), so_don)
        for (nguoi,) in kn.execute("""SELECT nguoi_nhan FROM don_hang WHERE so = ?
                                      UNION ALL SELECT shipper FROM giao_tan_nha WHERE so_don = ?""", so_don, so_don).fetchall():
            csdl.cap_qr(kn, so_don, nguoi)
        csdl.ghi_nhat_ky(kn, so_don, "Hàng tới tủ, đã cấp QR")


def ve_qr(ma):
    """Đổi mã thành ảnh QR (PNG)."""
    anh = cv2.QRCodeEncoder_create().encode(ma)
    anh = cv2.copyMakeBorder(anh, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=255)
    anh = cv2.resize(anh, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    return cv2.imencode(".png", anh)[1].tobytes()


def doc_qr(anh_goc):
    """Đọc QR trong ảnh chụp từ camera. Không thấy QR thì trả về chuỗi rỗng."""
    anh = cv2.imdecode(np.frombuffer(anh_goc, np.uint8), cv2.IMREAD_GRAYSCALE)
    if anh is None:
        return ""
    # Có hai bộ đọc, bộ đầu không đọc được thì nhờ bộ sau
    return cv2.QRCodeDetector().detectAndDecode(anh)[0] or cv2.QRCodeDetectorAruco().detectAndDecode(anh)[0]


def mo(tu, ma, bay_gio=None):
    """Có người đưa QR vào tủ. Trả về: có mở không, mở ô mấy, câu thông báo."""
    bay_gio = bay_gio or csdl.bay_gio()
    # Từ QR tra ra: của ai, lấy đơn nào, đơn đó ở tủ nào
    q = next(iter(csdl.hoi("""SELECT q.id, n.ho_ten, n.vai_tro, RIGHT(n.sdt, 3) AS duoi_sdt,
                                     d.so, d.so_o, d.diem_nhan, d.trang_thai, d.han_lay, t.ten AS den
                              FROM quyen_mo_tu q
                              JOIN nguoi_dung n ON n.id = q.nguoi
                              JOIN don_hang d   ON d.so = q.so_don
                              JOIN diem t       ON t.ma = d.diem_nhan
                              WHERE q.ma_qr = ?""", ma)), None)

    can, thanh, tan_nha = LAY_HANG[q["vai_tro"]] if q else (None, None, None)

    # Hỏi 4 câu, vướng câu nào thì không mở
    if q is None:
        cau = "QR không đúng"
    elif q["diem_nhan"] != tu:
        cau = f"Hàng của bạn ở {q['den']}, không phải tủ này"
    elif can == "Chờ lấy" and q["trang_thai"] in ("Chờ lấy", "Chờ thu hồi") and q["han_lay"] and bay_gio > q["han_lay"]:
        cau = "Đã quá giờ lấy, mở ứng dụng để xem cách nhận lại"
    elif q["trang_thai"] != can:
        cau = "Hàng đã được lấy hoặc đơn đã huỷ" if can == "Chờ lấy" else "Đơn này không cần thu hồi"
    else:
        cau = None

    with csdl.mo_csdl() as kn:
        if cau is None:
            # Chỉ sửa nếu đơn VẪN như lúc vừa xem: hai người quét cùng lúc thì chỉ một người mở được
            sua = kn.execute("UPDATE don_hang SET trang_thai = ?, lay_luc = ? WHERE so = ? AND trang_thai = ?",
                             thanh, csdl.bay_gio(), q["so"], can)
            if sua.rowcount == 1:
                kn.execute("UPDATE quyen_mo_tu SET dung_luc = ? WHERE id = ?", csdl.bay_gio(), q["id"])
                kn.execute("UPDATE giao_tan_nha SET trang_thai = ? WHERE so_don = ?", tan_nha, q["so"])
                csdl.ghi_nhat_ky(kn, q["so"], f"Mở ô {q['so_o']}, {q['ho_ten']} đã lấy hàng")
            else:
                cau = "Hàng đã được lấy hoặc đơn đã huỷ"
        mo_duoc = cau is None
        cau = cau or f"Chào {q['ho_ten']} (số đuôi {q['duoi_sdt']}). Mở ô số {q['so_o']}, đơn {q['so']}"
        kn.execute("INSERT INTO lan_quet (ma_diem, quyen, luc, mo_duoc, ket_qua) VALUES (?, ?, ?, ?, ?)",
                   tu, q and q["id"], csdl.bay_gio(), mo_duoc, cau)
    return {"mo": mo_duoc, "so_o": q["so_o"] if mo_duoc else None, "cau": cau}
