# GrabAir: phần mềm điều phối drone giao hàng

Đội AViS SkyLink, P-Innovation 2027. Phần của Nguyễn Quang Khải.

Phần mềm chạy với **drone ảo**. Cổng cho drone thật và cho ứng dụng đối tác đã có, mới thử với hai chương trình mẫu, chưa nối với drone hay đối tác nào.

## Chạy thử

    pip install -r requirements.txt
    python may_chu.py

Mở http://localhost:5000. Không cần mạng. Chạy bài thử: `python -m pytest`

Hai chương trình mẫu, mở thêm mỗi cái một cửa sổ:

    python mau/ung_dung_doi_tac.py     # đóng vai ứng dụng đối tác, mở http://localhost:5001
    python mau/may_drone.py D1         # đóng vai máy tính trên Drone 1, tắt đi là mất sóng

## Một đơn đi thế nào

Khách đặt ở ứng dụng quen dùng -> shipper lấy hàng ở cửa hàng -> đưa tới trung tâm -> drone bay tới tủ gần khách -> khách quét QR lấy hàng, hoặc nhờ shipper mang tận nhà. Hàng không nằm sẵn trong kho của GrabAir.

Có nhiều trung tâm. Máy chọn trung tâm đưa hàng tới tủ sớm nhất, tính cả giờ chạy xe lẫn giờ bay. Drone giao xong thì về trung tâm gần tủ nhất.

## Các phần

| Phần | Trả lời câu hỏi | File | Trạng thái |
|---|---|---|---|
| 1. Nhận đơn | Đơn này drone giao được không, qua trung tâm nào? | `nhan_don.py` | Xong |
| 2. Đường bay | Bay đường nào để tránh vùng cấm? | `duong_bay.py` | Xong |
| 3. Chọn drone | Chiếc nào đi, đủ pin không? | `chon_drone.py` | Xong |
| 4. Drone ảo và bản đồ theo dõi | Drone đang ở đâu? | `drone_ao.py` | Xong |
| 5. Mở tủ bằng QR và sự cố | Ai được mở ô nào? Mất sóng, yếu pin thì sao? | `mo_tu.py`, `su_co.py`, `tan_nha.py` | Xong |
| Hàng không ai lấy | Khách quên thì sao? | `qua_han.py` | Xong |
| CSDL | Đơn, ô tủ, lịch sử lưu ở đâu? | `du_lieu/bang.sql`, `csdl.py`, xem tại http://localhost:5000/csdl | Xong |
| Cổng đối tác | Ứng dụng khác đặt đơn thế nào? | `cong_doi_tac.py`, mẫu `mau/ung_dung_doi_tac.py` | Xong, chưa có đối tác thật |
| Cổng drone | Drone thật nói chuyện thế nào? | `cong_drone.py`, mẫu `mau/may_drone.py` | Xong, chưa có drone thật |
| Giao diện | Người điều phối nhìn thấy gì? | `trang/dieu_phoi.html`, `.css`, `.js` | Xong |
| 6. Số đo | Hệ thống đúng bao nhiêu phần trăm, sai khi nào? | | Chưa làm |

Mọi con số đổi được nằm trong `tham_so.py`. Cách nối và việc từng bên phải làm: `KET_NOI.md`.

## Dữ liệu

Vị trí trung tâm và tủ là ví dụ quanh Hà Đông, chưa xin chỗ đặt. Vùng cấm trong `du_lieu/vung_cam.json` cũng là ví dụ, không phải bản đồ cấm bay chính thức. Đường và sông hồ: © OpenStreetMap contributors (ODbL).

## Sơ đồ CSDL

SQL Server, máy chủ `localhost\MSSQLSERVER02`, CSDL `GrabAir`, đăng nhập bằng tài khoản Windows.

```mermaid
erDiagram
  doi_tac ||--o{ nguoi_dung : "có tài khoản"
  nguoi_dung ||--o{ don_hang : "nhận"
  drone ||--o{ don_hang : "chở"
  diem ||--o{ don_hang : "trung tâm"
  diem ||--|{ o_tu : "có các ô"
  o_tu ||--o{ don_hang : "giữ hàng"
  don_hang ||--o| giao_tan_nha : "đặt thêm"
  nguoi_dung ||--o{ giao_tan_nha : "shipper"
  don_hang ||--o{ quyen_mo_tu : "ai được lấy"
  nguoi_dung ||--o{ quyen_mo_tu : "có QR"
  quyen_mo_tu |o--o{ lan_quet : "được quét"
  diem ||--o{ lan_quet : "quét tại"
  don_hang ||--o{ nhat_ky : "lịch sử"
```

Chi tiết từng cột: `du_lieu/bang.sql`, các cột thêm sau: `du_lieu/nang_cap.sql`.
