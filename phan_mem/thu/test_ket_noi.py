"""Bài thử hai cổng: ứng dụng đối tác và drone thật."""
import json
import random
import sys
import time
from pathlib import Path

import pytest
import requests

import chon_drone
import cong_doi_tac
import cong_drone
import csdl
import drone_ao
import duong_bay
import may_chu
import tham_so as ts
from nhan_don import DIEM, TRUNG_TAM, TU, khoang_cach_m

sys.path.insert(0, str(Path(__file__).parent.parent / "mau"))
import may_drone  # noqa: E402

PTIT, BENH_VIEN = [20.9800, 105.7850], [20.9725, 105.7760]
KHACH = {"ma": "KH-T1", "ho_ten": "Khách kiểm thử", "sdt": "0000000777", "dia_chi": "Số 1 đường Thử"}


@pytest.fixture(autouse=True)
def dat_lai(monkeypatch):
    monkeypatch.setattr(duong_bay, "VUNG_CAM", [dict(v) for v in duong_bay.VUNG_CAM])
    with csdl.mo_csdl() as kn:
        for bang in ("nhat_ky", "lan_quet", "quyen_mo_tu", "giao_tan_nha", "don_hang"):
            kn.execute(f"DELETE FROM {bang}")
    drone_ao.drone_ve_cho_cu()


def khoa(bang, ma):
    return csdl.hoi(f"SELECT khoa_bi_mat FROM {bang} WHERE ma = ?", ma)[0]["khoa_bi_mat"]


def goi(viec, duong, than=None, luc=None, ma="MAU", bi_mat=None, sua=None):
    """Đóng vai ứng dụng đối tác. sua: nội dung bị kẻ xấu đổi sau khi đã ký."""
    du_lieu = json.dumps(than).encode() if than is not None else b""
    luc = str(int(time.time()) if luc is None else luc)
    ky = cong_doi_tac.chu_ky(bi_mat or khoa("doi_tac", "MAU"), luc, f"{viec} /api/v1{duong}", du_lieu)
    return may_chu.app.test_client().open("/api/v1" + duong, method=viec, data=sua or du_lieu, content_type="application/json",
                                          headers={"X-Doi-Tac": ma, "X-Thoi-Gian": luc, "X-Chu-Ky": ky})


def don_mau(ma_don="A1", **them):
    return {"ma_don": ma_don, "can_nang_kg": 0.5, "noi_gui": PTIT, "noi_nhan": BENH_VIEN, "nguoi_nhan": KHACH, **them}


# ---- Đối tác ----
def test_chu_ky_sai_thi_khong_cho_vao():
    assert goi("POST", "/hoi-thu", don_mau()).status_code == 200
    assert goi("POST", "/hoi-thu", don_mau(), bi_mat="doan-mo").status_code == 401
    assert goi("POST", "/hoi-thu", don_mau(), ma="KHONG-CO").status_code == 401
    assert goi("POST", "/hoi-thu", don_mau(), luc=int(time.time()) - 600).status_code == 401
    assert goi("POST", "/hoi-thu", don_mau(), sua=json.dumps(don_mau(can_nang_kg=1.4)).encode()).status_code == 401
    assert may_chu.app.test_client().post("/api/v1/don", json=don_mau(), headers={"X-Chu-Ky": "chữ có dấu".encode().decode("latin1")}).status_code == 401


def test_gui_lai_cung_mot_don_thi_khong_tao_them():
    a, b = goi("POST", "/don", don_mau()), goi("POST", "/don", don_mau())
    assert (a.status_code, b.status_code) == (201, 200) and a.json["so_don"] == b.json["so_don"]
    assert csdl.hoi("SELECT COUNT(*) AS n FROM don_hang")[0]["n"] == 1


def test_don_khong_giao_duoc_thi_noi_ro_ly_do():
    r = goi("POST", "/don", don_mau(can_nang_kg=3))
    assert r.status_code == 409 and r.json["ly_do"] and not csdl.don_gan_day(1)
    hoi = goi("POST", "/hoi-thu", don_mau(can_nang_kg=3)).json
    assert hoi["giao_duoc"] is False and hoi["ly_do"] == r.json["ly_do"]
    assert not csdl.don_gan_day(1)


@pytest.mark.parametrize("sua", [{"ma_don": ""}, {"ma_don": "x" * 51}, {"noi_gui": [1]}, {"noi_gui": [float("nan"), 1]}, {"can_nang_kg": "nặng"},
                                 {"nguoi_nhan": {}}, {"nguoi_nhan": {**KHACH, "sdt": "1" * 16}}])
def test_du_lieu_hong_thi_tra_400(sua):
    assert goi("POST", "/don", don_mau(**sua)).status_code == 400


def test_ma_nguoi_nhan_trung_shipper_thi_tu_choi():
    ma = csdl.hoi("SELECT ma_ben_ho FROM nguoi_dung WHERE vai_tro = 'shipper'")[0]["ma_ben_ho"]
    assert goi("POST", "/don", don_mau(nguoi_nhan={**KHACH, "ma": ma})).status_code == 400
    assert not csdl.don_gan_day(1)


def test_doi_tac_khac_khong_xem_duoc_don():
    goi("POST", "/don", don_mau())
    with csdl.mo_csdl() as kn:
        kn.execute("IF NOT EXISTS (SELECT 1 FROM doi_tac WHERE ma='KHAC') INSERT INTO doi_tac (ma, ten, khoa_bi_mat) VALUES ('KHAC', N'Khác', 'k2')")
    assert goi("GET", "/don/A1", ma="KHAC", bi_mat="k2").status_code == 404
    assert goi("GET", "/don/A1").status_code == 200


def test_don_di_het_quy_trinh_va_bao_lai_cho_doi_tac():
    goi("POST", "/don", don_mau())
    xem = goi("GET", "/don/A1").json
    assert xem["trang_thai"] == "Shipper đang lấy hàng" and xem["phut_con_lai"] > xem["phut_shipper"] > 0 and xem["vi_tri_drone"]
    assert xem["trung_tam"] == "Trung tâm PTIT"
    drone = next(m for m in chon_drone.DRONE if m["don"])
    while drone["chang"]:
        drone_ao.nhich(drone, 5)
    xem = goi("GET", "/don/A1").json
    assert xem["trang_thai"] == "Chờ lấy" and len(xem["qr"]) == 1
    assert goi("POST", "/don/A1/tan-nha", {}).json == {"ok": True}
    assert len(goi("GET", "/don/A1").json["qr"]) == 2

    nhan = []

    class TraLoi:
        def __init__(self, ma):
            self.status_code = ma

    def hong(*a, **k):
        raise requests.ConnectionError

    assert cong_doi_tac.bao_mot_luot(hong) is False                      # bên họ đang tắt: để đó
    assert cong_doi_tac.bao_mot_luot(lambda *a, **k: TraLoi(500)) is False
    assert cong_doi_tac.bao_mot_luot(lambda u, **k: nhan.append(k) or TraLoi(200)) is True
    so_dong = csdl.hoi("SELECT COUNT(*) AS n FROM nhat_ky")[0]["n"]
    ids = [json.loads(k["data"])["id"] for k in nhan]
    assert len(ids) == so_dong >= 2 and ids == sorted(ids)               # đủ, đúng thứ tự
    for k in nhan:
        h = k["headers"]
        assert h["X-Chu-Ky"] == cong_doi_tac.chu_ky(khoa("doi_tac", "MAU"), h["X-Thoi-Gian"], "BAO", k["data"])
    assert cong_doi_tac.bao_mot_luot(hong) is True                       # không báo lại lần nữa


# ---- Drone thật ----
class CapNoi:
    """Nối chương trình trên drone với máy chủ, có thể rút dây giả làm mất sóng."""

    def __init__(self, ma, vi_tri=None, pin=100):
        dau = next(m for m in chon_drone.DRONE if m["ma"] == ma)
        self.ma, self.drone, self.co_song, self.web, self.k = ma, dau, True, may_chu.app.test_client(), khoa("drone", ma)
        self.may = may_drone.MayBayGia(vi_tri or dau["vi_tri"], pin)
        self.ct = may_drone.ChuongTrinhDrone(self.may, self.gui)

    def gui(self, tin):
        if not self.co_song:
            raise ConnectionError
        r = self.web.post(f"/api/drone/{self.ma}/tin", json=tin, headers={"X-Khoa-Drone": self.k})
        assert r.status_code == 200, r.json
        return json.loads(json.dumps(r.json))

    def nhip(self, giay=2):
        self.ct.nhip(giay)
        if not self.co_song:
            self.drone["mat_song"] = self.drone["ban"] = True            # việc của nghe_ngong
        drone_ao.nhich(self.drone, giay)


def test_drone_sai_khoa_hoac_tin_hong():
    web, tin = may_chu.app.test_client(), {"vi_tri": DIEM[0]["vi_tri"], "pin": 90, "dang_bay": False}
    h = {"X-Khoa-Drone": khoa("drone", "D1")}
    assert web.post("/api/drone/D1/tin", json=tin).status_code == 401
    assert web.post("/api/drone/D2/tin", json=tin, headers=h).status_code == 401
    for sua in ({"pin": 101}, {"pin": float("nan")}, {"vi_tri": [999, 1]}, {"vi_tri": None}):
        assert web.post("/api/drone/D1/tin", json={**tin, **sua}, headers=h).status_code == 400
    assert web.post("/api/drone/D1/tin", json={**tin, "vi_tri": [20.9, 105.7]}, headers=h).status_code == 409
    assert web.post("/api/drone/D1/tin", json=tin, headers=h).json["chang"] is None


def test_drone_that_giao_mot_don_tu_dau_toi_cuoi():
    n = CapNoi("D1")
    n.nhip()
    n.drone["ban"] = False
    for m in chon_drone.DRONE:
        m["ban"] = m["ma"] != "D1"
    assert goi("POST", "/don", don_mau()).status_code == 201
    for _ in range(3000):
        n.nhip()
        if not n.drone["chang"]:
            break
    assert csdl.don_gan_day(1)[0]["trang_thai"] == "Chờ lấy"
    assert n.drone["dang_o"] in chon_drone.MA_TRUNG_TAM and not n.drone["ban"] and not n.may.dang_bay


def test_mat_song_lau_thi_drone_tu_ve_va_hang_chuyen_shipper():
    n = CapNoi("D1")
    n.nhip()
    for m in chon_drone.DRONE:
        m["ban"] = m["ma"] != "D1"
    goi("POST", "/don", don_mau())
    while not n.may.dang_bay or khoang_cach_m(n.may.vi_tri, DIEM[0]["vi_tri"]) < 300:
        n.nhip()
    n.co_song = False
    for _ in range(600):
        n.nhip()
    assert not n.may.dang_bay and min(khoang_cach_m(n.may.vi_tri, t["vi_tri"]) for t in TRUNG_TAM) < 1    # tự về, không ai bảo
    assert csdl.don_gan_day(1)[0]["trang_thai"] == "Chuyển cho shipper"
    n.co_song = True
    for _ in range(5):
        n.nhip()
    assert not n.drone["chang"] and not n.drone["ban"] and not n.drone["mat_song"]


def test_lau_khong_nhan_thi_coi_la_mat_song(monkeypatch):
    n = CapNoi("D1")
    n.nhip()
    cong_drone.nghe_ngong()
    assert not n.drone["mat_song"]
    n.drone["nghe_luc"] -= ts.MAT_LIEN_LAC_GIAY + 1
    cong_drone.nghe_ngong()
    assert n.drone["mat_song"] and n.drone["ban"]
    n.nhip()
    assert not n.drone["mat_song"] and not n.drone["ban"]


def test_may_chu_khoi_dong_lai_khi_drone_dang_bay_thi_goi_ve():
    n = CapNoi("D1", vi_tri=[20.9760, 105.7800], pin=60)
    n.may.dang_bay = True
    for _ in range(1000):
        n.nhip()
        if not n.drone["chang"]:
            break
    assert n.drone["dang_o"] in chon_drone.MA_TRUNG_TAM and not n.may.dang_bay


def test_160_chuyen_drone_that_mat_song_them_vung_cam_khong_vao_vung_cam():
    """Mất sóng, vùng cấm mới đều xảy ra ngẫu nhiên. Đang có sóng mà bay vào vùng cấm là lỗi."""
    rd, ket_cuc = random.Random(27), {}
    for luot in range(160):
        dat = [v for v in duong_bay.VUNG_CAM if not v.get("tam_thoi")]
        duong_bay.VUNG_CAM[:] = dat
        drone_ao.drone_ve_cho_cu()
        with csdl.mo_csdl() as kn:
            kn.execute("UPDATE don_hang SET trang_thai = N'Đã lấy' WHERE trang_thai = N'Chờ lấy'")
        n = CapNoi("D1", pin=rd.choice([100, 80, 45]))
        n.nhip()
        for m in chon_drone.DRONE:
            m["ban"] = m["ma"] != "D1"
        gui, nhan = rd.choice(TRUNG_TAM), rd.choice(TU)
        r = goi("POST", "/don", don_mau(f"R{luot}", noi_gui=gui["vi_tri"], noi_nhan=nhan["vi_tri"], can_nang_kg=rd.choice([.3, 2.5])))
        if r.status_code != 201:
            ly_do = "không nhận: " + r.json["ly_do"].split(":")[0]
            ket_cuc[ly_do] = ket_cuc.get(ly_do, 0) + 1
            continue
        for _ in range(6000):
            if rd.random() < (.006 if n.co_song else .05):
                n.co_song = not n.co_song
            if rd.random() < .003 and n.may.dang_bay and len(duong_bay.VUNG_CAM) < 5:
                tam = [n.may.vi_tri[0] + rd.uniform(-.01, .01), n.may.vi_tri[1] + rd.uniform(-.01, .01)]
                if khoang_cach_m(tam, n.may.vi_tri) > 400:
                    duong_bay.VUNG_CAM.append({"ten": "mới", "tam": tam, "ban_kinh_m": 250, "tam_thoi": True})
                    drone_ao.tinh_lai_duong()
            n.nhip(4)
            if n.co_song and n.may.dang_bay:
                for v in dat:
                    assert khoang_cach_m(n.may.vi_tri, v["tam"]) >= v["ban_kinh_m"] - 1, (luot, v["ten"])
            if not n.drone["chang"] and n.co_song:
                n.nhip(4)
                break
        else:
            raise AssertionError(f"chuyến {luot} bay mãi không xong: {n.drone}")
        assert not n.may.dang_bay
        tt = csdl.don_gan_day(1)[0]["trang_thai"] + (", hạ tại chỗ" if n.drone["hong"] else "")
        ket_cuc[tt] = ket_cuc.get(tt, 0) + 1
    print(ket_cuc)
    assert ket_cuc.get("Chờ lấy", 0) > 30
