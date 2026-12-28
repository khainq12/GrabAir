"""CSDL: nơi lưu người dùng, đơn hàng, ô tủ và lịch sử. Tắt máy vẫn còn.

Dùng SQL Server trên máy này, đăng nhập bằng tài khoản Windows. Các bảng nằm ở du_lieu/bang.sql.
Xem bằng SSMS: máy chủ localhost\\MSSQLSERVER02, CSDL GrabAir.
"""
import json
import os
import secrets
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pyodbc

import tham_so as ts
from nhan_don import DIEM

THU_MUC = Path(__file__).parent / "du_lieu"
MAY_CHU = os.environ.get("GRABAIR_SQL", r"localhost\MSSQLSERVER02")
TEN = os.environ.get("GRABAIR_DB", "GrabAir")       # bài thử dùng CSDL riêng
DANG_GIU_O = "(N'Shipper đang lấy hàng', N'Đang đi giao', N'Chờ lấy', N'Chờ thu hồi')"      # đơn ở các trạng thái này thì đang giữ một ô tủ


def ket_noi(ten, **them):
    return pyodbc.connect(f"DRIVER={{ODBC Driver 17 for SQL Server}};SERVER={MAY_CHU};DATABASE={ten};"
                          "Trusted_Connection=yes", timeout=5, **them)


@contextmanager
def mo_csdl():
    """Mở CSDL, làm xong thì lưu. Có lỗi giữa chừng thì bỏ hết, không lưu nửa vời."""
    kn = ket_noi(TEN)
    try:
        yield kn
        kn.commit()
    except BaseException:
        kn.rollback()
        raise
    finally:
        kn.close()


def bay_gio():
    return datetime.now().replace(microsecond=0)


def tao_bang(cac_drone):
    """Lần đầu thì tạo CSDL và các bảng. Lần nào cũng chép trung tâm, tủ, ô, drone, người dùng mẫu vào nếu còn thiếu."""
    kn = ket_noi("master", autocommit=True)
    if not kn.execute("SELECT DB_ID(?)", TEN).fetchone()[0]:
        kn.execute(f"CREATE DATABASE [{TEN}]")
        kn.execute(f"ALTER DATABASE [{TEN}] SET READ_COMMITTED_SNAPSHOT ON")    # đang xem bằng SSMS cũng không làm phần mềm phải chờ
    kn.close()
    with mo_csdl() as kn:
        if not kn.execute("SELECT OBJECT_ID('don_hang')").fetchone()[0]:
            kn.execute((THU_MUC / "bang.sql").read_text(encoding="utf-8"))
        for doan in (THU_MUC / "nang_cap.sql").read_text(encoding="utf-8").split("\nGO\n"):
            kn.execute(doan)

        def them(bang, khoa, **cot):
            """Thêm một dòng nếu chưa có."""
            dk = " AND ".join(f"{k} = ?" for k in khoa)
            kn.execute(f"IF NOT EXISTS (SELECT 1 FROM {bang} WHERE {dk}) "
                       f"INSERT INTO {bang} ({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})",
                       *[cot[k] for k in khoa], *cot.values())

        for d in DIEM:
            kn.execute("UPDATE diem SET ten = ? WHERE ma = ? AND ten <> ?", d["ten"], d["ma"], d["ten"])
            them("diem", ["ma"], ma=d["ma"], loai=d["loai"], ten=d["ten"], vi_do=d["vi_tri"][0], kinh_do=d["vi_tri"][1])
            for so_o in range(1, ts.SO_O_MOI_TU + 1) if d["loai"] == "tu" else ():     # trung tâm không có ô tủ
                them("o_tu", ["ma_diem", "so_o"], ma_diem=d["ma"], so_o=so_o)
        for d in cac_drone:
            them("drone", ["ma"], ma=d["ma"], ten=d["ten"])
        them("doi_tac", ["ma"], ma="MAU", ten="Ứng dụng đối tác (mẫu)", dia_chi_bao="http://127.0.0.1:5001/bao")
        them("doi_tac", ["ma"], ma="GRABAIR", ten="GrabAir, nhân viên của mình")
        for n in json.loads((THU_MUC / "nguoi_dung.json").read_text(encoding="utf-8")):
            them("nguoi_dung", ["ma_doi_tac", "ma_ben_ho"], ma_doi_tac=n.get("doi_tac", "MAU"), ma_ben_ho=n["ma"], vai_tro=n["vai_tro"],
                 ho_ten=n["ho_ten"], sdt=n["sdt"], dia_chi=n["dia_chi"])
        tao_khoa(kn)


def tao_khoa(kn):
    """Mỗi đối tác, mỗi drone một khoá bí mật. Khoá của bản mẫu chép ra file cho chương trình mẫu dùng."""
    kn.execute("UPDATE doi_tac SET dia_chi_bao = 'http://127.0.0.1:5001/bao' WHERE ma = 'MAU' AND dia_chi_bao IS NULL")
    khoa = {}
    for bang in ("doi_tac", "drone"):
        for (ma, co) in kn.execute(f"SELECT ma, khoa_bi_mat FROM {bang} WHERE ma <> 'GRABAIR'").fetchall():
            khoa[ma] = co or secrets.token_hex(32)
            if not co:
                kn.execute(f"UPDATE {bang} SET khoa_bi_mat = ? WHERE ma = ?", khoa[ma], ma)
    if TEN == "GrabAir":
        (THU_MUC.parent / "mau" / "khoa.json").write_text(json.dumps(khoa, indent=1), encoding="utf-8")


def hoi(cau, *gia_tri):
    """Chạy một câu SELECT, trả về danh sách dòng."""
    with mo_csdl() as kn:
        kq = kn.execute(cau, *gia_tri)
        cot = [c[0] for c in kq.description]
        return [dict(zip(cot, d)) for d in kq.fetchall()]


def ghi_nhat_ky(kn, so_don, su_kien):
    kn.execute("INSERT INTO nhat_ky (so_don, luc, su_kien) VALUES (?, ?, ?)", so_don, bay_gio(), su_kien)


# ---- Đơn hàng ----
def cap_qr(kn, so_don, nguoi):
    """Cho một người quyền mở tủ lấy đơn này. Có rồi thì thôi."""
    ma = "GA-" + secrets.token_hex(8).upper()       # chuỗi ngẫu nhiên, ví dụ GA-9F3C01B7A2D45E68
    kn.execute("""IF NOT EXISTS (SELECT 1 FROM quyen_mo_tu WHERE so_don = ? AND nguoi = ?)
                  INSERT INTO quyen_mo_tu (so_don, nguoi, ma_qr, tao_luc) VALUES (?, ?, ?, ?)""", so_don, nguoi, so_don, nguoi, ma, bay_gio())


def cac_khach():
    return hoi("SELECT id, ho_ten, RIGHT(sdt, 3) AS duoi_sdt FROM nguoi_dung WHERE vai_tro = 'khach' ORDER BY id")


def o_trong(ma_diem):
    """Số của ô trống đầu tiên ở tủ này, None nếu tủ đầy."""
    return hoi(f"""SELECT MIN(so_o) AS so_o FROM o_tu
                   WHERE ma_diem = ? AND hong = 0
                     AND so_o NOT IN (SELECT so_o FROM don_hang WHERE diem_nhan = ? AND trang_thai IN {DANG_GIU_O})""",
               ma_diem, ma_diem)[0]["so_o"]


def luu_khach(ma_doi_tac, ma_ben_ho, ho_ten, sdt, dia_chi):
    """Khách của đối tác: chưa có thì thêm, có rồi thì cập nhật. Trả về id, None nếu mã này là của shipper."""
    with mo_csdl() as kn:
        co = kn.execute("SELECT id, vai_tro FROM nguoi_dung WHERE ma_doi_tac = ? AND ma_ben_ho = ?", ma_doi_tac, ma_ben_ho).fetchone()
        if co is None:
            return kn.execute("""INSERT INTO nguoi_dung (ma_doi_tac, ma_ben_ho, vai_tro, ho_ten, sdt, dia_chi)
                                 OUTPUT INSERTED.id VALUES (?, ?, 'khach', ?, ?, ?)""", ma_doi_tac, ma_ben_ho, ho_ten, sdt, dia_chi).fetchone()[0]
        if co.vai_tro != "khach":
            return None
        kn.execute("UPDATE nguoi_dung SET ho_ten = ?, sdt = ?, dia_chi = ? WHERE id = ?", ho_ten, sdt, dia_chi, co.id)
        return co.id


def them_don(ma_drone, diem_gui, diem_nhan, kg, nguoi_nhan, ma_don_ben_ho=None, cua_hang=(None, None)):
    """Ghi đơn mới và giữ một ô ở tủ nhận. diem_gui là trung tâm. Trả về số đơn."""
    so_o = o_trong(diem_nhan)
    with mo_csdl() as kn:
        so = kn.execute("""INSERT INTO don_hang (nguoi_nhan, ma_drone, diem_gui, diem_nhan, so_o, can_nang_kg, trang_thai, tao_luc, ma_don_ben_ho,
                                                 cua_hang_vi_do, cua_hang_kinh_do)
                           OUTPUT INSERTED.so VALUES (?, ?, ?, ?, ?, ?, N'Shipper đang lấy hàng', ?, ?, ?, ?)""",
                        nguoi_nhan, ma_drone, diem_gui, diem_nhan, so_o, kg, bay_gio(), ma_don_ben_ho, *cua_hang).fetchone()[0]
        ten = {d["ma"]: d["ten"] for d in DIEM}
        ghi_nhat_ky(kn, so, f"Nhận đơn, shipper lấy hàng đưa tới {ten[diem_gui]}, {ma_drone} sẽ chở, giữ ô {so_o} ở {ten[diem_nhan]}")
    return so


def hang_toi_trung_tam(so, ten_trung_tam):
    with mo_csdl() as kn:
        kn.execute("UPDATE don_hang SET trang_thai = N'Đang đi giao', trung_tam_luc = ? WHERE so = ?", bay_gio(), so)
        ghi_nhat_ky(kn, so, f"Shipper đã đưa hàng tới {ten_trung_tam}, drone nhận hàng")


def ket_thuc_do(kn, so, trang_thai, ly_do):
    """Đơn không giao tới tay khách theo cách cũ được nữa. Ô tủ tự trống lại vì đơn không còn giữ ô."""
    kn.execute("UPDATE don_hang SET trang_thai = ?, ly_do = ? WHERE so = ?", trang_thai, ly_do, so)
    kn.execute("UPDATE giao_tan_nha SET trang_thai = N'Đã huỷ' WHERE so_don = ? AND trang_thai <> N'Đã giao'", so)
    ghi_nhat_ky(kn, so, f"{trang_thai} vì {ly_do}")


def chuyen_shipper(so, ly_do):
    """Drone không giao được."""
    with mo_csdl() as kn:
        ket_thuc_do(kn, so, "Chuyển cho shipper", ly_do)


def huy_mot_don(so, ly_do):
    """Huỷ một đơn mà hàng chưa rời chỗ gửi."""
    with mo_csdl() as kn:
        ket_thuc_do(kn, so, "Đã huỷ", ly_do)


def huy_don(cac_trang_thai, ly_do):
    """Huỷ mọi đơn đang ở các trạng thái này. Lịch sử vẫn giữ."""
    with mo_csdl() as kn:
        for d in kn.execute(f"SELECT so FROM don_hang WHERE trang_thai IN {cac_trang_thai}").fetchall():
            ket_thuc_do(kn, d.so, "Đã huỷ", ly_do)


# ---- Để hiện lên trang ----
def cac_o():
    """Mọi ô tủ, kèm đơn đang giữ ô đó (nếu có)."""
    return hoi(f"""SELECT o.ma_diem, o.so_o, o.hong, d.so AS so_don, d.trang_thai
                   FROM o_tu o JOIN diem t ON t.ma = o.ma_diem AND t.loai = 'tu'
                   LEFT JOIN don_hang d
                     ON d.diem_nhan = o.ma_diem AND d.so_o = o.so_o AND d.trang_thai IN {DANG_GIU_O}
                   ORDER BY o.ma_diem, o.so_o""")


def don_gan_day(n):
    """n đơn mới nhất."""
    return doc_don("ORDER BY d.so DESC", top=n)


def don_de_xem(n):
    """n đơn cho trang điều phối: đơn còn dở lên trước, rồi tới đơn mới."""
    return doc_don("""ORDER BY IIF(d.trang_thai IN (N'Shipper đang lấy hàng', N'Đang đi giao', N'Chờ lấy', N'Chờ thu hồi', N'Shipper đang giao'), 0, 1), d.so DESC""", top=n)


def mot_don(so):
    return doc_don("WHERE d.so = ?", so)[0]


def doc_don(duoi, *gia_tri, top=1):
    """Đơn kèm người nhận, drone, hai đầu, dịch vụ giao tận nhà và QR của từng người."""
    don = hoi(f"""SELECT TOP ({top}) d.*, k.ho_ten AS khach, k.ma_doi_tac, m.ten AS drone, g.ten AS tu, n.ten AS den,
                         t.trang_thai AS tan_nha, t.dia_chi, CONVERT(CHAR(5), d.han_lay, 108) AS han_gio
                  FROM don_hang d
                  JOIN nguoi_dung k ON k.id = d.nguoi_nhan
                  JOIN drone m      ON m.ma = d.ma_drone
                  JOIN diem g       ON g.ma = d.diem_gui
                  JOIN diem n       ON n.ma = d.diem_nhan
                  LEFT JOIN giao_tan_nha t ON t.so_don = d.so
                  {duoi}""", *gia_tri)
    if don:
        cac_so = [d["so"] for d in don]
        quyen = hoi(f"""SELECT q.so_don, q.id, q.ma_qr, n.ho_ten, n.vai_tro
                        FROM quyen_mo_tu q JOIN nguoi_dung n ON n.id = q.nguoi
                        WHERE q.so_don IN ({', '.join('?' * len(cac_so))}) ORDER BY q.id""", *cac_so)
        for d in don:
            d["quyen"] = [q for q in quyen if q["so_don"] == d["so"]]
    return don
