"""PHẦN 5C. GIAO TẬN NHÀ: khách không ra tủ được thì đặt thêm shipper mang tới nhà."""
import csdl
import qua_han


def dat(so_don):
    """Khách đặt thêm dịch vụ. Đặt được khi hàng đang trên đường tới tủ hoặc hàng còn trong tủ. Trả về câu lỗi, None là được."""
    with csdl.mo_csdl() as kn:
        # UPDLOCK: giữ đơn này lại, trong lúc đang đặt thì không ai quét lấy hàng được
        don = kn.execute("""SELECT d.trang_thai, d.han_lay, n.dia_chi FROM don_hang d WITH (UPDLOCK)
                            JOIN nguoi_dung n ON n.id = d.nguoi_nhan WHERE d.so = ?""", so_don).fetchone()
        o_tu = don is not None and don.trang_thai in ("Chờ lấy", "Chờ thu hồi") and don.han_lay is not None     # hạn trống là đơn đã huỷ
        if don is None or not (o_tu or don.trang_thai in ("Shipper đang lấy hàng", "Đang đi giao")):
            return "Đơn này không đặt giao tận nhà được nữa"
        if kn.execute("SELECT 1 FROM giao_tan_nha WHERE so_don = ?", so_don).fetchone():
            return "Đơn này đã đặt giao tận nhà rồi"
        # Dùng thật thì ứng dụng đối tác chọn shipper. Bản thử lấy shipper mẫu đầu tiên
        shipper = kn.execute("SELECT MIN(id) FROM nguoi_dung WHERE vai_tro = 'shipper'").fetchone()[0]
        kn.execute("INSERT INTO giao_tan_nha (so_don, shipper, dia_chi, trang_thai, dat_luc) VALUES (?, ?, ?, N'Chờ lấy ở tủ', ?)",
                   so_don, shipper, don.dia_chi or "Chưa có địa chỉ", csdl.bay_gio())
        csdl.ghi_nhat_ky(kn, so_don, "Khách đặt giao tận nhà")
        if o_tu:                                # hàng đã ở tủ thì cấp QR cho shipper ngay, và thêm giờ để shipper kịp tới
            csdl.cap_qr(kn, so_don, shipper)
            qua_han.them_gio(kn, so_don)
    return None


def xong(so_don):
    """Shipper đã đưa hàng tới nhà."""
    with csdl.mo_csdl() as kn:
        sua = kn.execute("UPDATE don_hang SET trang_thai = N'Đã giao tận nhà' WHERE so = ? AND trang_thai = N'Shipper đang giao'", so_don)
        if sua.rowcount != 1:
            return "Đơn này không ở bước shipper đang giao"
        kn.execute("UPDATE giao_tan_nha SET trang_thai = N'Đã giao', xong_luc = ? WHERE so_don = ?", csdl.bay_gio(), so_don)
        csdl.ghi_nhat_ky(kn, so_don, "Shipper đã giao tận nhà")
    return None
