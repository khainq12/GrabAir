# Kiến trúc điều khiển tủ

**Ứng dụng ↔ FMS ↔ Raspberry Pi 4 ↔ STM32F411**

FMS trao đổi với Pi 4 qua MQTT/TLS trên mạng LAN. Pi 4 nối với F411 qua USB CDC. F411 đọc cảm biến tại tủ và trả trạng thái về Pi.

## Xử lý một lệnh

1. FMS xác thực yêu cầu từ ứng dụng, chọn trạm và ngăn. Khi nhận hàng, người dùng quét QR để yêu cầu mở đúng ngăn.
2. [Pi 4](../edge/README.md) kiểm tra mã trạm, hạn dùng và mã lệnh. Nếu lệnh đã xử lý, Pi trả kết quả đã lưu.
3. [F411](../controller/README.md) kiểm tra cửa, khóa, tình trạng có hộp, vị trí càng và khay. Khi chuyển kiện với drone, F411 kiểm tra thêm tiếp xúc của bốn chân đáp.
4. Pi trả kết quả về FMS theo mã lệnh. Nếu mất phản hồi qua USB, Pi báo chưa xác nhận để tránh lặp thao tác.

Bản thử chỉ kiểm tra điều kiện. `PREFLIGHT_ONLY` đi kèm `executed=false`. Tủ chưa tự mở cửa hay chạy động cơ theo lệnh từ FMS.

[Quy ước giao tiếp với drone và FMS](interfaces.md)
