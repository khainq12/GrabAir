# Kiến trúc điều khiển tủ

**Ứng dụng ↔ FMS ↔ Raspberry Pi 4 ↔ STM32F411**

FMS trao đổi với Pi 4 qua MQTT/TLS trên mạng LAN. Pi 4 nối với F411 qua USB CDC. F411 đọc cảm biến tại tủ và trả trạng thái về Pi.

## Xử lý đơn

1. FMS điều drone D1 đến tủ gửi khi có đơn. Khi D1 đã đáp và dừng cánh, F411 kiểm tra chân đáp, căn tâm rồi chờ mã gửi.
2. FMS xác thực QR. Pi kiểm tra đúng đơn, ngăn, drone và hạn lệnh. F411 mở ngăn, đợi cửa khóa lại, nâng khay và cân kiện.
3. Nếu vượt tải, tủ đặt lại khay, kiểm tra hai điểm tựa rồi trả kiện. Nếu đạt, tủ nâng kiện lên nóc. Sau khi bàn giao, D1 mang kiện về trạm trung tâm.
4. D2 giao cùng đơn đến tủ nhận với mã chuyến mới. Tủ nhận kiện, lưu vào ngăn và xác nhận đã khóa. Khách quét QR lấy hàng sau khi D2 rời bệ.

Các lệnh `prepare_*` chỉ kiểm tra điều kiện. Lệnh `auto_*` cần cấu hình tại tủ. Mặc định F411 khóa chuyển động.

[Giao tiếp với FMS](interfaces.md) · [Pi 4](../edge/README.md) · [F411](../controller/README.md) · [Sơ đồ](GA06-Wiring.pdf) · [BOM](GA06-BOM.xlsx)
