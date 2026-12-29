<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="hinh/logo_toi.svg">
    <img src="hinh/logo.svg" alt="GrabAir" width="420">
  </picture>
</p>

<p align="center">
  Hệ thống giao hàng nhanh bằng drone cho hàng nhỏ, tối đa 2,5 kg.<br>
  Đội AViS SkyLink, Học viện Công nghệ Bưu chính Viễn thông, P-Innovation 2027.
</p>

<p align="center">
  <a href="https://grabair.avisskylink.com">Website</a> ·
  <a href="https://grabair.avisskylink.com/video/">Video bay thử</a> ·
  <a href="phan_mem/">Phần mềm</a> ·
  <a href="parcel-locker/">Tủ giao nhận</a>
</p>

![Mô hình khu phố: drone đỗ trên nóc trung tâm, vùng cấm bay ở giữa, tủ nhận hàng bên phải](hinh/toan_canh.jpg)

## GrabAir làm gì

Giờ cao điểm, đơn hàng nhỏ hay bị trễ vì thiếu shipper và tắc đường. GrabAir dùng drone bay thay đoạn đường dài nhất, còn shipper vẫn lấy hàng ở cửa hàng.

Đội làm một dịch vụ để gắn thêm vào các ứng dụng giao hàng đang có, không làm một ứng dụng cạnh tranh với họ.

## Một đơn đi thế nào

1. **Khách đặt hàng** trên ứng dụng quen dùng.
2. **Shipper lấy hàng** ở cửa hàng, đưa tới trung tâm gần đó.
3. **Trung tâm** cân và gắn hàng vào drone.
4. **Drone bay** tới tủ gần khách, tự vòng qua vùng cấm.
5. **Khách quét QR** để mở đúng ngăn, hoặc nhờ shipper mang tận nhà.

Khách ở gần cửa hàng thì xe máy thường nhanh hơn. Phần mềm so hai cách và báo khi nên để xe máy giao.

## Ba phần của hệ thống

| Phần | Làm gì | Đã có | Chưa có |
|---|---|---|---|
| **Phần mềm điều phối**<br>[`phan_mem/`](phan_mem/) | Nhận đơn, tìm đường bay, chọn drone, mở tủ bằng QR, xử lý sự cố | Chạy trọn một đơn với drone ảo | Nối với drone thật và tủ thật |
| **Tủ giao nhận**<br>[`parcel-locker/`](parcel-locker/) | Nhận hàng từ drone, cất vào ngăn, mở đúng ngăn cho khách | Bản thiết kế 3D tủ 6 ngăn, sơ đồ điện, danh sách linh kiện, mã điều khiển | Tủ thật để chạy thử |
| **Drone** | Chở hàng giữa trung tâm và tủ | Đã bay thử trong sân | Bay chở hàng trên tuyến thật |

### Phần mềm điều phối

![Màn hình điều phối: danh sách đơn, bản đồ có drone đang bay tránh vùng cấm, mức pin từng drone](hinh/phan_mem.png)

### Tủ giao nhận

![Bản thiết kế 3D tủ 6 ngăn, nhìn ngoài và nhìn bên trong](parcel-locker/docs/GA06-Preview.png)

### Drone bay thử

[![Drone của đội bay thử trong sân](hinh/bay_thu.jpg)](https://grabair.avisskylink.com/video/)

Bấm vào ảnh để xem video.

## Chạy thử phần mềm

Cần Windows, Python 3.11, SQL Server và ODBC Driver 17. Lần đầu chạy, phần mềm tự tạo CSDL. Nếu SQL Server của bạn không tên là `localhost\MSSQLSERVER02` thì đặt tên máy chủ vào biến môi trường `GRABAIR_SQL`.

```
cd phan_mem
pip install -r requirements.txt
python may_chu.py
```

Mở http://localhost:5000, chọn một tình huống có sẵn rồi bấm **Giao đơn này**. Cách cài đặt và cách nối ứng dụng khác nằm trong [phan_mem/README.md](phan_mem/README.md) và [phan_mem/KET_NOI.md](phan_mem/KET_NOI.md).

## Cần biết

- Vị trí trung tâm, tủ và vùng cấm trong phần mềm là ví dụ. Thời gian giao, tốc độ và mức pin là số giả định, chưa đo trên drone thật.
- Đội chưa có giấy phép bay giao hàng và chưa hợp tác với hãng nào.
- Đây là dự án sinh viên độc lập, không thuộc hãng gọi xe hay sàn mua sắm nào.
- Dữ liệu đường và sông hồ: © OpenStreetMap contributors (ODbL).
