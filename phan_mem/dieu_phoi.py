"""ĐIỀU PHỐI: xét một đơn qua đủ các phần. Trang web và ứng dụng đối tác đều gọi vào đây."""
import chon_drone
import csdl
import drone_ao
import nhan_don
import qua_han
import su_co
import tham_so as ts


def xet_don(kg, nguoi_gui, nguoi_nhan):
    """Đơn này giao được không, drone nào đi? Chưa cho bay."""
    kq = nhan_don.kiem_tra_don(kg, nguoi_gui, nguoi_nhan)   # phần 1 và 2: giao được không, bay đường nào
    kq["drone"], kq["xet_drone"] = None, []
    if kq["nhan"]:                                          # tủ nhận còn chỗ không
        o = csdl.o_trong(kq["noi_nhan"]["ma"])
        kq["nhan"] = o is not None
        kq["dieu_kien"].append({"ten": "Tủ nhận còn ô trống", "dat": kq["nhan"],
                                "chi_tiet": f"giữ ô số {o}" if kq["nhan"] else f"{kq['noi_nhan']['ten']} đã đầy"})
    if kq["nhan"]:                                          # phần 3: chiếc nào đi
        kq["drone"], kq["xet_drone"] = chon_drone.chon_drone(kq["noi_gui"], kq["noi_nhan"], kg)
        kq["nhan"] = kq["drone"] is not None
        kq["dieu_kien"].append({"ten": "Có drone rảnh và đủ pin", "dat": kq["nhan"],
                                "chi_tiet": f"chọn {kq['drone']['ten']}" if kq["nhan"] else "chưa có chiếc nào đi được"})
    if kq["nhan"] and kq["drone"]["km_toi"]:                # drone ở nơi khác bay tới: tới sau shipper thì hàng phải chờ
        phut_toi = kq["drone"]["km_toi"] * 1000 / ts.TOC_DO_M_GIAY / 60 + ts.PHUT_LEN_XUONG
        kq["phut_tong"] = round(kq["phut_tong"] + max(0, phut_toi - kq["phut_shipper"]), 1)
    return kq


def giao(kg, nguoi_gui, nguoi_nhan, khach=None, ma_don_ben_ho=None):
    """Xét lại đơn, được thì cho drone bay. Người gọi phải giữ KHOA."""
    kq = xet_don(kg, nguoi_gui, nguoi_nhan)
    kq["so_don"] = drone_ao.giao(kq, kg, khach, ma_don_ben_ho) if kq["nhan"] else None
    return kq


def huy(so_don):
    """Đối tác huỷ đơn. Trả về câu lỗi, None là được. Người gọi phải giữ KHOA."""
    drone = next((d for d in chon_drone.DRONE if d["don"] and d["don"]["so"] == so_don and not d["don"]["xong"]), None)
    if drone is None:                   # không còn drone nào chở: hàng ở tủ thì thu hồi, còn lại thì muộn rồi
        return qua_han.huy_o_tu(so_don)
    chang = drone["chang"][0]
    if drone["don"]["cho_hang"] <= 0 and chang["cho_giay"] <= 0:       # hàng đã lên drone và drone đã cất cánh
        return "Drone đang chở hàng trên đường, chờ hàng tới tủ rồi mới huỷ được"
    csdl.huy_mot_don(so_don, "đối tác huỷ")
    drone["don"]["xong"] = True
    su_co.doi_ke_hoach(drone, drone["don"], "đối tác huỷ")     # còn dưới đất thì thôi, đang bay thì về trung tâm
    return None
