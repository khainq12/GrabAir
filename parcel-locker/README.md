# Tủ giao nhận GrabAir

[Tủ 6 ngăn](cad/README.md) là điểm trung chuyển giữa người dùng và drone. Người gửi có thể để hàng trước khi drone đến. Người nhận lấy hàng sau khi drone rời bệ.

[Mô phỏng trọn chuyến](Giao-nhan.html) · Tải tệp HTML về máy, mở bằng trình duyệt rồi bấm **Chạy**.

## Gửi hàng

Người gửi đặt [hộp](BOX/README.md) vào ngăn được chỉ định rồi đóng cửa.

![Đặt kiện vào ngăn A3](docs/demo/01-drop-off.gif)

Thang nâng lấy khay, cân kiện và đưa lên bệ. Hai servo dưới bụng drone đưa móc vào hai khe bên hông hộp. Khay hạ xuống, drone mang kiện đến trạm giao.

![Chuyển kiện từ ngăn lên drone](docs/demo/02-locker-to-drone.gif)

## Nhận hàng

Drone chỉnh hướng trước khi chạm bệ. Sau khi [căn tâm](cad/README.md#căn-tâm), thang nâng đưa khay lên đỡ hộp. Drone nhả hai móc rồi thang đưa kiện về ngăn.

![Chuyển kiện từ drone vào ngăn](docs/demo/03-drone-to-locker.gif)

Người nhận quét mã QR. Sau khi [hệ thống xác thực](docs/README.md), tủ mở đúng ngăn để người nhận lấy hàng và đóng cửa.

![Nhận kiện ở ngăn B2](docs/demo/04-pick-up.gif)
