"""MỘT CHẶNG BAY: tạo chặng, và tính drone đi tới đâu trên chặng đó. Drone ảo và drone thật dùng chung."""
import itertools

import duong_bay
import tham_so as ts
from nhan_don import khoang_cach_m

so_chang = itertools.count(1)


def chang_moi(ten, toi, kg, tu, dang_bay=False):
    """Một chặng: bay tới đâu, chở bao nhiêu, theo đường nào. dang_bay=True thì khỏi cất cánh."""
    tim = duong_bay.tim_duong_dang_bay if dang_bay else duong_bay.tim_duong
    return {"ma": next(so_chang), "ban": 1,         # ban: đường đã tính lại mấy lần
            "ten": ten, "toi": toi, "kg": kg, "duong": tim(tu, toi["vi_tri"], duong_bay.VUNG_CAM),
            "cho_giay": 0 if dang_bay else ts.PHUT_LEN_XUONG * 60}     # gộp thời gian lên và xuống vào đầu chặng


def di_tiep(duong, met):
    """Bay theo đường thêm chừng này mét. duong[0] là chỗ đang đứng, duong[1] là chỗ rẽ kế tiếp. Trả về số mét đã bay."""
    da_bay = 0
    while met > 0 and len(duong) > 1:
        con = khoang_cach_m(duong[0], duong[1])
        di = min(met, con)
        if di == con:
            duong.pop(0)                        # tới chỗ rẽ rồi
        else:
            t = di / con
            duong[0] = [duong[0][0] + t * (duong[1][0] - duong[0][0]),
                        duong[0][1] + t * (duong[1][1] - duong[0][1])]
        met -= di
        da_bay += di
    return da_bay
