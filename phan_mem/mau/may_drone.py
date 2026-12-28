"""CHƯƠNG TRÌNH TRÊN DRONE (bản mẫu): đóng vai máy tính nhỏ gắn trên drone.

Chạy: python mau/may_drone.py D1
Nó nói chuyện với máy chủ qua mạng y như drone thật. Phần "bay" là giả: có mạch bay thật thì
thay lớp MayBayGia bằng lớp đọc vị trí, pin và ra lệnh cho mạch bay, phần còn lại giữ nguyên.
"""
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).parent.parent))
import chang_bay  # noqa: E402
import duong_bay  # noqa: E402
import tham_so as ts  # noqa: E402
from nhan_don import DIEM, TRUNG_TAM, diem_gan_nhat, khoang_cach_m  # noqa: E402


class MayBayGia:
    """Thay cho mạch bay: giữ vị trí, pin, và nhích dần theo đường được giao."""

    def __init__(self, vi_tri, pin):
        self.vi_tri, self.pin, self.dang_bay, self.cat_canh = list(vi_tri), pin, False, 0

    def bay(self, duong, kg, giay):
        """Bay theo đường thêm chừng này giây. duong đổi theo: chỗ rẽ nào qua rồi thì bỏ."""
        if not self.dang_bay:
            self.cat_canh += giay
            if self.cat_canh >= ts.PHUT_LEN_XUONG * 60:
                self.dang_bay, self.cat_canh, self.pin = True, 0, self.pin - ts.PIN_LEN_XUONG
            return
        met = chang_bay.di_tiep(duong, ts.TOC_DO_M_GIAY * giay)
        self.pin = max(0, self.pin - met / 1000 * (ts.PIN_MOI_KM + kg * ts.PIN_THEM_MOI_KG))
        self.vi_tri = list(duong[0])

    def dung_yen(self, giay):
        if self.dang_bay:
            self.pin = max(0, self.pin - giay / 60 * ts.PIN_DUNG_YEN)

    def ha_canh(self):
        self.dang_bay, self.cat_canh = False, 0

    def sac(self, giay):
        self.pin = min(100, self.pin + giay / 60 * ts.PIN_SAC_MOI_PHUT)


class ChuongTrinhDrone:
    def __init__(self, may, gui):
        self.may, self.gui = may, gui           # gui: hàm gửi tin cho máy chủ, mất sóng thì báo ConnectionError
        self.chang, self.xong = None, None
        self.tram, self.vung_cam = None, []     # nhớ lại từ lần cuối nghe được máy chủ
        self.mat_song_giay, self.tu_ve = 0, False

    def nhip(self, giay):
        """Một nhịp: nhắn máy chủ, rồi bay."""
        try:
            tra_loi = self.gui({"vi_tri": self.may.vi_tri, "pin": self.may.pin, "dang_bay": self.may.dang_bay,
                                "xong_chang": self.xong, "chang": self.chang and self.chang["ma"],
                                "ban": self.chang and self.chang["ban"],
                                "con_diem": len(self.chang["duong"]) - 1 if self.chang and self.chang["duong"] else 0})
            self.nghe(tra_loi)
        except ConnectionError:
            self.mat_song(giay)
        self.bay(giay)

    def nghe(self, t):
        """Nghe được máy chủ: máy chủ bảo gì làm nấy."""
        self.mat_song_giay, self.tu_ve = 0, False
        moi = t["chang"]
        if moi is None or self.chang is None or (moi["ma"], moi["ban"]) != (self.chang["ma"], self.chang["ban"]):
            if moi is None or self.chang is None or moi["ma"] != self.chang["ma"]:
                self.xong = None
                self.may.ha_canh() if moi is None else None
            self.chang = moi
        self.tram, self.vung_cam = t["tram"], t["vung_cam"]
        if t["ha_canh_ngay"]:
            self.may.ha_canh()
            self.chang = None

    def mat_song(self, giay):
        """Không nghe được máy chủ. Luật cài sẵn trên drone: chờ 2 phút, vẫn mất thì tự về trung tâm gần nhất."""
        self.mat_song_giay += giay
        dang_di = self.chang and self.chang["viec"] in ("Tới lấy hàng", "Đang giao")
        if dang_di and self.may.dang_bay and self.mat_song_giay > ts.CHO_TOI_DA_PHUT * 60 and not self.tu_ve:
            self.tu_ve = True
            self.chang = {**self.chang, "viec": "Quay về trung tâm",
                          "duong": duong_bay.tim_duong_dang_bay(self.may.vi_tri, self.tram, self.vung_cam)}

    def bay(self, giay):
        if self.chang is None:
            if khoang_cach_m(self.may.vi_tri, diem_gan_nhat(self.may.vi_tri, TRUNG_TAM)["vi_tri"]) < ts.SAI_SO_TOI_NOI_M:
                self.may.sac(giay)              # đỗ ở trung tâm thì sạc
            return
        dang_cho = self.mat_song_giay > 0 and self.chang["viec"] in ("Tới lấy hàng", "Đang giao")
        if dang_cho or not self.chang["duong"] or self.xong or self.may.pin <= 0:
            self.may.dung_yen(giay)
            return
        self.may.bay(self.chang["duong"], self.chang["kg"], giay)
        if self.may.dang_bay and len(self.chang["duong"]) == 1:
            self.xong = self.chang["ma"]        # báo tới nơi ở nhịp sau
            self.may.ha_canh()


def main():
    ma = sys.argv[1] if len(sys.argv) > 1 else "D1"
    may_chu = sys.argv[2] if len(sys.argv) > 2 else "http://127.0.0.1:5000"
    khoa = json.loads((Path(__file__).parent / "khoa.json").read_text(encoding="utf-8"))[ma]
    phien = requests.Session()

    def gui(tin):
        try:
            r = phien.post(f"{may_chu}/api/drone/{ma}/tin", json=tin, headers={"X-Khoa-Drone": khoa}, timeout=2)
        except requests.RequestException as e:
            raise ConnectionError from e
        if r.status_code != 200:
            print(f"Máy chủ từ chối: {r.json().get('loi')}")
            raise ConnectionError
        return r.json()

    dau = next(d for d in json.loads((Path(__file__).parent.parent / "du_lieu" / "drone.json").read_text(encoding="utf-8")) if d["ma"] == ma)
    may = MayBayGia(next(d["vi_tri"] for d in DIEM if d["ma"] == dau["dang_o"]), dau["pin"])
    ct, cau_cu, truoc = ChuongTrinhDrone(may, gui), "", time.monotonic()
    print(f"Drone {ma} nối tới {may_chu}. Bấm Ctrl+C để tắt (giống như mất sóng)")
    while True:
        time.sleep(0.2)
        nay = time.monotonic()
        ct.nhip((nay - truoc) * ts.NHANH_GAP)
        truoc = nay
        cau = ("Mất sóng. " if ct.mat_song_giay else "") + (f"{ct.chang['viec']} tới {ct.chang['toi']}" if ct.chang else "Đỗ, chờ việc")
        if cau != cau_cu:
            print(f"{time.strftime('%H:%M:%S')}  {cau}  pin {may.pin:.0f}%", flush=True)
            cau_cu = cau


if __name__ == "__main__":
    main()
