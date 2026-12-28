"""Bài thử hàng không ai lấy và huỷ đơn."""
import random
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

import chon_drone as cd
import csdl
import drone_ao as da
import may_chu
import mo_tu
import qua_han
import tan_nha
import tham_so as ts
from nhan_don import DIEM
from test_ket_noi import BENH_VIEN, dat_lai, don_mau, goi  # noqa: F401


def don():
    return csdl.don_gan_day(1)[0]


def qr(vai_tro):
    return next(q["ma_qr"] for q in don()["quyen"] if q["vai_tro"] == vai_tro)


def nhat_ky():
    return [d["su_kien"] for d in csdl.hoi("SELECT su_kien FROM nhat_ky ORDER BY id")]


def hang_o_tu(ma="A1"):
    for d in cd.DRONE:
        d["pin"] = 100
    assert goi("POST", "/don", don_mau(ma)).status_code == 201
    m = next(m for m in cd.DRONE if m["don"])
    while m["chang"]:
        da.nhich(m, 5)
    return don()


def sau(phut):
    """Giả như đã qua chừng này phút từ lúc hàng tới tủ."""
    return don()["toi_luc"] + timedelta(minutes=phut)


def test_nhac_dung_mot_lan_roi_het_gio_thi_cu_nhan_vien():
    hang_o_tu()
    qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT - ts.NHAC_TRUOC_PHUT - 1))
    assert not [c for c in nhat_ky() if "Nhắc" in c]                    # chưa tới lúc nhắc
    for _ in range(3):
        qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT - 12))
    assert [c for c in nhat_ky() if "Nhắc" in c] == ["Nhắc khách: còn 12 phút để lấy hàng"]
    qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT))
    assert don()["trang_thai"] == "Chờ lấy"                             # đúng phút cuối vẫn lấy được
    for _ in range(3):
        qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT + 1))
    assert (don()["trang_thai"], don()["ly_do"]) == ("Chờ thu hồi", "quá giờ lấy")
    assert len([c for c in nhat_ky() if "thu hồi" in c]) == 1


def test_nhan_vien_lay_duoc_khach_thi_khong_va_o_trong_lai():
    d = hang_o_tu()
    qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT + 1))
    assert csdl.o_trong(d["diem_nhan"]) != d["so_o"]                    # hàng còn nằm đó thì ô chưa trống
    khach = mo_tu.mo("T1", qr("khach"), sau(ts.QR_HET_HAN_PHUT + 1))
    assert not khach["mo"] and "quá giờ" in khach["cau"]
    assert mo_tu.mo("T1", qr("nhan_vien"))["so_o"] == d["so_o"]
    assert don()["trang_thai"] == "Đã thu hồi" and csdl.o_trong(d["diem_nhan"]) == d["so_o"]
    assert not mo_tu.mo("T1", qr("nhan_vien"))["mo"] and qua_han.gia_han(d["so"]) and tan_nha.dat(d["so"])


@pytest.mark.parametrize("truoc_han", [True, False])
def test_gia_han_mot_lan(truoc_han):
    d = hang_o_tu()
    if not truoc_han:
        with csdl.mo_csdl() as kn:
            kn.execute("UPDATE don_hang SET han_lay = DATEADD(MINUTE, -5, SYSDATETIME())")
        qua_han.xem_mot_luot()
        assert don()["trang_thai"] == "Chờ thu hồi"
    cu = max(don()["han_lay"], csdl.bay_gio())
    assert goi("POST", "/don/A1/gia-han", {}).status_code == 200
    assert don()["trang_thai"] == "Chờ lấy" and timedelta(0) <= don()["han_lay"] - cu - timedelta(minutes=ts.GIA_HAN_PHUT) <= timedelta(seconds=3)
    assert goi("POST", "/don/A1/gia-han", {}).status_code == 409
    if not truoc_han:
        assert not mo_tu.mo("T1", qr("nhan_vien"))["mo"]                # gia hạn rồi thì nhân viên không lấy được
        qua_han.xem_mot_luot(don()["han_lay"] + timedelta(minutes=1))   # quá giờ lần hai, nhân viên dùng lại QR cũ
        assert mo_tu.mo("T1", qr("nhan_vien"))["mo"]
    else:
        assert mo_tu.mo("T1", qr("khach"))["mo"]


def test_qua_gio_roi_nho_shipper_van_kip():
    d = hang_o_tu()
    with csdl.mo_csdl() as kn:
        kn.execute("UPDATE don_hang SET han_lay = DATEADD(MINUTE, -5, SYSDATETIME())")
    qua_han.xem_mot_luot()
    assert goi("POST", "/don/A1/tan-nha", {}).status_code == 200
    qua_han.xem_mot_luot()
    assert don()["trang_thai"] == "Chờ lấy"
    assert mo_tu.mo("T1", qr("shipper"))["mo"] and tan_nha.xong(d["so"]) is None


def test_doi_tac_khong_thay_qr_cua_nhan_vien():
    hang_o_tu()
    qua_han.xem_mot_luot(sau(ts.QR_HET_HAN_PHUT + 1))
    k = goi("GET", "/don/A1").json
    assert k["trang_thai"] == "Chờ thu hồi" and [q["vai_tro"] for q in k["qr"]] == ["khach"] and k["han_lay"]


# ---- Huỷ đơn ----
def test_huy_luc_drone_chua_mang_hang_di():
    goi("POST", "/don", don_mau())
    m = next(m for m in cd.DRONE if m["don"])
    assert goi("POST", "/don/A1/huy", {}).status_code == 200
    assert (don()["trang_thai"], don()["ly_do"]) == ("Đã huỷ", "đối tác huỷ") and not m["chang"] and not m["ban"]
    assert goi("POST", "/don/A1/huy", {}).status_code == 409


def test_huy_luc_drone_dang_bay_toi_trung_tam_thi_quay_ve():
    for m in cd.DRONE:
        m["ban"] = m["dang_o"] != "T0"
    assert goi("POST", "/don", don_mau(noi_gui=[20.9600, 105.7640], noi_nhan=[20.9880, 105.7520])).status_code == 201
    m = next(m for m in cd.DRONE if m["don"])
    while m["chang"][0]["cho_giay"] > 0:
        da.nhich(m, 5)
    da.nhich(m, 5)
    assert m["chang"][0]["ten"] == "Tới lấy hàng" and goi("POST", "/don/A1/huy", {}).status_code == 200
    while m["chang"]:
        da.nhich(m, 5)
    assert m["dang_o"] in cd.MA_TRUNG_TAM and not m["ban"] and don()["trang_thai"] == "Đã huỷ" and not don()["quyen"]


def test_dang_cho_hang_thi_khong_huy_toi_tu_roi_huy_thi_thu_hoi():
    goi("POST", "/don", don_mau())
    m = next(m for m in cd.DRONE if m["don"])
    while m["chang"][0]["cho_giay"] > 0:
        da.nhich(m, 5)
    assert goi("POST", "/don/A1/huy", {}).status_code == 409 and don()["trang_thai"] == "Đang đi giao"
    while m["chang"]:
        da.nhich(m, 5)
    assert goi("POST", "/don/A1/huy", {}).status_code == 200
    assert not mo_tu.mo("T1", qr("khach"))["mo"]
    assert goi("POST", "/don/A1/gia-han", {}).status_code == 409 and goi("POST", "/don/A1/tan-nha", {}).status_code == 409
    assert mo_tu.mo("T1", qr("nhan_vien"))["mo"] and don()["trang_thai"] == "Đã thu hồi"


def test_nang_cap_chay_lai_nhieu_lan_khong_mat_gi():
    d = hang_o_tu()
    csdl.tao_bang(cd.DRONE)
    csdl.tao_bang(cd.DRONE)
    assert don()["so"] == d["so"] and len(csdl.hoi("SELECT 1 AS x FROM nguoi_dung WHERE vai_tro = 'nhan_vien'")) == 1


def test_ban_dieu_phoi_gia_han_duoc():
    so = hang_o_tu()["so"]
    web = may_chu.app.test_client()
    assert web.post(f"/don/{so}/gia-han").status_code == 200 and web.post(f"/don/{so}/gia-han").status_code == 400
    assert web.post(f"/don/{so}/khong-co").status_code == 404
    assert web.get("/trang-thai").json["don"][0]["han_gio"]


def test_nhieu_viec_cung_luc_khong_lam_sai_don():
    """Đúng lúc hết giờ: khách quét, nhân viên quét, gia hạn, nhờ shipper, huỷ, rà giờ cùng chạy. Hàng chỉ ra khỏi tủ nhiều nhất một lần."""
    rd = random.Random(5)
    ket = {}
    for luot in range(40):
        d = hang_o_tu(f"R{luot}")
        with csdl.mo_csdl() as kn:
            kn.execute("UPDATE don_hang SET han_lay = DATEADD(SECOND, ?, SYSDATETIME()) WHERE so = ?", rd.choice([-1, 60]), d["so"])
            qua_han.cu_nhan_vien(kn, d["so"], "Thử")
        viec = [lambda: mo_tu.mo("T1", qr("khach"))["mo"], lambda: mo_tu.mo("T1", qr("nhan_vien"))["mo"],
                lambda: qua_han.gia_han(d["so"]) and False, lambda: tan_nha.dat(d["so"]) and False,
                lambda: qua_han.huy_o_tu(d["so"]) and False, lambda: qua_han.xem_mot_luot()] * 2
        rd.shuffle(viec)
        with ThreadPoolExecutor(6) as nhom:
            mo = sum(bool(k) for k in nhom.map(lambda f: f(), viec))
        tt = don()["trang_thai"]
        dung = len([q for q in csdl.hoi("SELECT dung_luc FROM quyen_mo_tu WHERE so_don = ?", d["so"]) if q["dung_luc"]])
        assert mo == dung == (tt in ("Đã lấy", "Đã thu hồi")), (luot, tt, mo, dung)
        assert don()["da_gia_han"] in (0, 1)
        ket[tt] = ket.get(tt, 0) + 1
        csdl.huy_don(csdl.DANG_GIU_O, "dọn")
    print(ket)
