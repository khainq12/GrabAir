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

## Hai chặng của một đơn

| Bước | Lệnh FMS → Pi | Phản hồi cần chờ |
|---|---|---|
| D1 đáp ở tủ gửi trước khi người gửi đến | `auto_ship` | Sau khi căn tâm, tủ báo `WAIT_QR` |
| Người gửi quét QR, FMS xác thực | `drop_confirmed` | Mở ngăn, chờ khóa, cân. Kiện quá tải trả về cùng ngăn |
| D1 kẹp kiện | `transfer_confirmed` khi tủ báo `HANDOFF` và hai móc đã giữ kiện | Tủ kiểm tra chuyển tải, thu khay, đóng nóc, trả khay rồi báo `COMPLETE`. D1 bay về trạm |
| D2 mang kiện từ trạm đến tủ nhận | `auto_receive` | Tủ đưa khay lên đỡ và báo `HANDOFF` |
| D2 đã nhả cả hai móc | `transfer_confirmed` | Kiểm tra tải và lưu kiện. Chờ `COMPLETE` trước khi cho D2 rời bệ |
| Khách quét mã sau khi D2 rời đi | `auto_pickup` | Ngăn trống và cửa khóa lại |

Hai chặng dùng cùng `order_id`, khác `drone_id`, `station_id`, `transfer_id` và `event_id`. FMS chọn ngăn ở mỗi đầu. Tủ chỉ xử lý chặng tại chỗ. Không có thao tác trung chuyển trong mô phỏng.

Pi chuyển tiếp xác nhận của FMS. F411 kiểm tra E35 và cân tại khay. Tín hiệu hai móc và quyền cất cánh thuộc phía drone và điều phối. Tủ không tự xác nhận các điều kiện đó. Nếu mất liên lạc, giữ trạng thái lỗi và kiểm tra tại chỗ.

## Phải chốt với hai thành viên trước khi chạy

- Nhóm drone xác nhận tải cho phép theo tuyến, tim và tiết diện chân, vùng quét cánh, cao độ móc, góc mở, độ lệch đáp và phản lực cho phép.
- App/FMS xác nhận tên sự kiện, giao thức, xác thực, thời gian chờ, phát lại và hủy đơn. Tách thông tin khách hàng khỏi log phần cứng.
- Người làm tủ trả số đo khe hở, khối lượng, thời gian dừng, trạng thái cảm biến và kết quả thử trên đồ gá. Chưa dùng drone đang quay cánh để thử.
