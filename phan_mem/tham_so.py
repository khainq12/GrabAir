# TẤT CẢ CON SỐ CÓ THỂ ĐỔI NẰM Ở ĐÂY.
# Đổi số, lưu file (Ctrl+S), tải lại trang web là có tác dụng.

CAN_NANG_TOI_DA_KG = 2.5     # drone chở được tối đa (đội chọn). Khảo sát: 29/31 món không quá 1,5 kg
BAN_KINH_PHUC_VU_M = 500     # khách phải ở gần tủ trong khoảng này (giả định)
QUANG_BAY_TOI_DA_KM = 5.0    # từ trung tâm tới tủ nhận (giả định)

# Shipper lấy hàng ở cửa hàng, đưa tới trung tâm
SHIPPER_CHAY_TOI_DA_KM = 3.0 # xa hơn thì không nhận đơn, để shipper giao thẳng (giả định)
TOC_DO_XE_MAY_KMH = 15       # giờ đông (giả định). Ô tô: 10 km mất 44 phút, tức khoảng 14 km/giờ
DUONG_PHO_VONG = 1.3         # đường phố dài hơn đường thẳng khoảng 1,3 lần (giả định)
PHUT_NHAN_HANG = 2           # ở trung tâm: nhận, cân, gắn hàng vào drone (giả định)
SHIPPER_AO = True            # True: hết giờ chạy xe thì coi như shipper tới. Chạy thật để False, chờ người ở trung tâm bấm nút

# Drone
TOC_DO_M_GIAY = 12           # 12 m/giây, khoảng 43 km/giờ (giả định)
PHUT_LEN_XUONG = 2           # thời gian cất cánh và hạ cánh (giả định)

# Phần 2: đường bay
CACH_VUNG_CAM_M = 50         # luôn bay cách vùng cấm ít nhất chừng này (giả định)

# Phần 3: chọn drone và pin (đều là giả định, chờ đo trên drone thật)
PIN_MOI_KM = 5               # bay không hàng 1 km hết 5% pin
PIN_THEM_MOI_KG = 2          # chở thêm 1 kg thì mỗi km tốn thêm 2% pin
PIN_LEN_XUONG = 2            # mỗi lần cất và hạ cánh hết 2% pin
PIN_DU_PHONG = 20            # về tới trung tâm phải còn ít nhất 20% pin

# Phần 4: drone ảo
NHANH_GAP = 20               # cho chạy nhanh gấp 20 lần để dễ xem. Đặt 1 là đúng tốc độ thật
PIN_SAC_MOI_PHUT = 2         # đỗ ở trung tâm thì mỗi phút sạc thêm 2% pin (giả định)

# Phần 5: mở tủ
SO_O_MOI_TU = 4              # mỗi tủ có 4 ô (giả định). Tăng thì thêm ô, giảm thì phải xoá ô trong CSDL
QR_HET_HAN_PHUT = 120        # QR dùng được trong 120 phút từ lúc hàng tới tủ
NHAC_TRUOC_PHUT = 30         # còn 30 phút mà chưa ai lấy thì nhắc khách (giả định)
GIA_HAN_PHUT = 60            # khách xin thêm giờ được một lần, thêm 60 phút (giả định)

# Phần 5: sự cố
PIN_BAO_DONG = 10            # tính ra về trung tâm còn dưới 10% thì đổi kế hoạch
PIN_DUNG_YEN = 3             # đứng yên trên không 1 phút hết 3% pin (giả định)
CHO_TOI_DA_PHUT = 2          # mất sóng hoặc bị chặn đường thì chờ tối đa 2 phút

# Kết nối với drone thật và ứng dụng đối tác
DO_CAO_BAY_M = 60            # độ cao gửi cho drone (giả định, phải theo giấy phép bay)
MAT_LIEN_LAC_GIAY = 3        # 3 giây không nghe drone nhắn thì coi là mất sóng (giây thật, không nhân nhanh)
SAI_SO_TOI_NOI_M = 30        # drone báo tới nơi thì phải ở cách điểm đó không quá 30 m
TIN_CU_GIAY = 300            # tin của đối tác cũ quá 5 phút thì không nhận
