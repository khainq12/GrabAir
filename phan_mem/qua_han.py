"""PHẦN 5D. HÀNG KHÔNG AI LẤY: nhắc trước, hết giờ thì cử nhân viên tới tủ thu hồi.

Tới tủ -> còn 30 phút thì nhắc -> hết giờ thì "Chờ thu hồi" -> nhân viên quét QR lấy về trung tâm.
Trước khi nhân viên lấy đi, khách vẫn cứu được: gia hạn một lần, hoặc nhờ giao tận nhà.
Không tự nhắn cho khách: chỉ ghi nhật ký, cổng đối tác thấy dòng mới thì báo, ứng dụng của họ nhắn khách.
"""
import math
import time

import csdl
import tham_so as ts


def xem_mot_luot(bay_gio=None):
    """Rà các đơn đang chờ lấy: đơn nào sắp hết giờ thì nhắc, đơn nào hết giờ thì thu hồi."""
    bay_gio = bay_gio or csdl.bay_gio()
    with csdl.mo_csdl() as kn:
        # UPDATE kèm OUTPUT: vừa sửa vừa lấy ra các đơn vừa sửa, nên không đơn nào bị nhắc hai lần
        sap_het = kn.execute("""UPDATE don_hang SET nhac_luc = ? OUTPUT INSERTED.so, INSERTED.han_lay
                                WHERE trang_thai = N'Chờ lấy' AND nhac_luc IS NULL
                                  AND han_lay > ? AND han_lay <= DATEADD(MINUTE, ?, ?)""",
                             bay_gio, bay_gio, ts.NHAC_TRUOC_PHUT, bay_gio).fetchall()
        for so, han in sap_het:
            csdl.ghi_nhat_ky(kn, so, f"Nhắc khách: còn {math.ceil((han - bay_gio).total_seconds() / 60)} phút để lấy hàng")

        het_gio = kn.execute("""UPDATE don_hang SET trang_thai = N'Chờ thu hồi', ly_do = N'quá giờ lấy' OUTPUT INSERTED.so
                                WHERE trang_thai = N'Chờ lấy' AND han_lay < ?""", bay_gio).fetchall()
        for (so,) in het_gio:
            cu_nhan_vien(kn, so, "Quá giờ lấy")


def cu_nhan_vien(kn, so_don, vi_sao):
    """Cấp QR cho nhân viên tới tủ lấy hàng về trung tâm."""
    nhan_vien = kn.execute("SELECT MIN(id) FROM nguoi_dung WHERE vai_tro = 'nhan_vien'").fetchone()[0]
    csdl.cap_qr(kn, so_don, nhan_vien)
    csdl.ghi_nhat_ky(kn, so_don, f"{vi_sao}, nhân viên sẽ tới tủ thu hồi hàng")


def them_gio(kn, so_don):
    """Cho hàng nằm tủ thêm một lúc, tính từ hạn cũ hoặc từ bây giờ, lấy cái muộn hơn."""
    nay = csdl.bay_gio()
    kn.execute("""UPDATE don_hang SET trang_thai = N'Chờ lấy', ly_do = NULL, nhac_luc = NULL,
                                      han_lay = DATEADD(MINUTE, ?, IIF(han_lay > ?, han_lay, ?)) WHERE so = ?""",
               ts.GIA_HAN_PHUT, nay, nay, so_don)


def gia_han(so_don):
    """Khách xin thêm giờ, mỗi đơn một lần. Trả về câu lỗi, None là được."""
    with csdl.mo_csdl() as kn:
        # Hạn để trống là đơn đã huỷ, không gia hạn được
        sua = kn.execute("""UPDATE don_hang SET da_gia_han = 1
                            WHERE so = ? AND da_gia_han = 0 AND han_lay IS NOT NULL AND trang_thai IN (N'Chờ lấy', N'Chờ thu hồi')""", so_don)
        if sua.rowcount != 1:
            return "Đơn này không gia hạn được nữa"
        them_gio(kn, so_don)
        csdl.ghi_nhat_ky(kn, so_don, f"Khách gia hạn thêm {ts.GIA_HAN_PHUT} phút")
    return None


def huy_o_tu(so_don):
    """Đơn bị huỷ lúc hàng đã nằm trong tủ: QR của khách hết tác dụng, cử nhân viên thu hồi."""
    with csdl.mo_csdl() as kn:
        sua = kn.execute("""UPDATE don_hang SET trang_thai = N'Chờ thu hồi', ly_do = N'đối tác huỷ', han_lay = NULL
                            WHERE so = ? AND han_lay IS NOT NULL AND trang_thai IN (N'Chờ lấy', N'Chờ thu hồi')""", so_don)
        if sua.rowcount != 1:
            return "Đơn này không huỷ được nữa"
        kn.execute("UPDATE giao_tan_nha SET trang_thai = N'Đã huỷ' WHERE so_don = ?", so_don)
        cu_nhan_vien(kn, so_don, "Đối tác huỷ đơn")
    return None


def xem_mai():
    """Chạy ngầm, 2 giây rà một lượt."""
    while True:
        time.sleep(2)
        try:
            xem_mot_luot()
        except Exception as e:          # CSDL trục trặc một lúc thì lượt sau rà lại
            print("Rà hàng quá giờ bị lỗi:", e)
