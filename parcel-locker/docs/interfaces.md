# Parcel Locker · Giao tiếp với drone và điều phối

Đề xuất R0 để nhóm thống nhất. Chưa có API chạy thật. Phạm vi mã nguồn của thư mục này là tủ. Drone, ứng dụng và dịch vụ điều phối thuộc hai phần việc khác.

| Phần việc | Chịu trách nhiệm | Tủ cần nhận hoặc gửi |
|---|---|---|
| Drone | Hạ cánh, xác nhận dừng cánh quạt, hai servo và hai móc giữ kiện, kiểm tải trước khi rời bệ | Xác nhận dừng, trạng thái từng móc và xác nhận mang tải. Chờ tủ báo đã thu thanh đẩy và đóng nóc. |
| App và FMS | Xác thực người dùng, tạo đơn, giữ chỗ, phân tuyến, lựa chọn drone, xác thực mã nhận hàng | Gửi ID đơn, ID trạm, chiều chuyển và quyền mở đúng ngăn. Nhận tình trạng các ngăn và lỗi. |
| Parcel Locker | Khóa, nhận biết có kiện, thang nâng, cân, căn tâm, cửa nóc, xác nhận bàn giao | Phản hồi trạng thái thật. Điều khiển chuyển động cục bộ. Từ chối yêu cầu khi liên động chưa đáp ứng. |

## Khối lượng kiện

Giới hạn thiết kế của tủ là **2,5 kg mỗi kiện**, gồm hàng, hộp và toàn bộ bao bì. Cân E33 có thang đo 5 kg tính cả khay và phần gá. Khi cân, trừ khối lượng khay và gá, giữ nguyên khối lượng bao bì.

Sau khi trừ bì, tủ giữ số đo ổn định theo gam trong `parcel_mass_g`. Để xét nhận kiện, tủ làm tròn đến 0,01 kg, từ 5 g trở lên làm tròn lên. Trường `intake_mass_g` chứa kết quả theo gam. Ví dụ, tủ nhận 2.500,5 g vì làm tròn thành 2,50 kg. Từ 2.505 g, kết quả là 2,51 kg và tủ báo `OVERWEIGHT`. Khi số cân chưa ổn định, tủ chờ kiểm tra.

FMS cần dùng `parcel_mass_g` trước khi làm tròn để kiểm tra tải thực của drone và tuyến bay. Kết quả nhận kiện của tủ chưa xác nhận đủ điều kiện bay.

## Luồng đề xuất

1. Tại trạm nhận của cửa hàng, FMS gửi `reserve_inbound`. Tủ cấp ngăn trống và trả `slot_reserved`. Tủ xác nhận khóa và có kiện rồi trả `parcel_stored`.
2. Drone đáp. Tủ đợi xác nhận cánh dừng và cảm biến tại chỗ hợp lệ mới căn tâm. Khi đủ điều kiện, tủ đưa khay lên và báo `parcel_presented`. Chỉ hạ khay sau khi xác nhận hai móc và chuyển tải. Lỗi chuyển tải phải được xử lý tại chỗ.
3. Tại trạm giao, tủ xác nhận có ngăn trống. Khay đỡ tải, tủ báo `tray_support_confirmed`. Drone nhả móc và báo trạng thái từng bên. Tủ nhận kiện và trả `parcel_stored` sau khi lưu đúng ngăn.
4. Tại cả hai trạm, tủ chỉ báo `deck_clear` khi khay đã rút, hai cánh đã đóng và bốn thanh đã thu. Drone tự kiểm điều kiện cất cánh.
5. FMS xác thực QR, gửi `pickup_authorized` cho đúng ngăn. Tủ chỉ trả `picked_up` sau khi đã xác nhận ngăn trống và cửa khóa lại. Không có sạc trên tủ.

Mỗi sự kiện cần có `event_id`, `station_id`, `order_id`, `slot_id`, `timestamp_utc`, `type`, `fault`. Bổ sung `drone_id` và `transfer_id` khi bàn giao. Xử lý trùng bằng ID, không chạy lại lệnh cũ sau mất mạng. App không điều khiển trực tiếp chân I/O. Mất tín hiệu hoặc trạng thái bất nhất phải ngừng chuyển tiếp và kiểm tra tại chỗ. Dừng khẩn và chống rơi độc lập với kết nối.

## Phải chốt với hai thành viên trước khi chạy

- Nhóm drone xác nhận tải cho phép theo tuyến, tim và tiết diện chân, vùng quét cánh, cao độ móc, góc mở, độ lệch đáp và phản lực cho phép.
- App/FMS xác nhận tên sự kiện, giao thức, xác thực, thời gian chờ, phát lại và hủy đơn. Tách thông tin khách hàng khỏi log phần cứng.
- Người làm tủ trả số đo khe hở, khối lượng, thời gian dừng, trạng thái cảm biến và kết quả thử trên đồ gá. Chưa dùng drone đang quay cánh để thử.
