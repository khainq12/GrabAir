# Tủ giao nhận GrabAir

[Tủ 6 ngăn](cad/README.md) đưa kiện từ người gửi lên drone và giữ kiện tại điểm nhận cho đến khi khách đến lấy. Mỗi kiện tối đa **2,50 kg cả hộp**.

[Tải mô phỏng tủ và ứng dụng](Tu-va-app.html?raw=1) · [Hai chặng giao nhận](Giao-nhan.html) · [Từng góc nhìn](docs/demo/README.md)

## Gửi hàng

Khi có đơn, trạm trung tâm điều drone D1 đến tủ gửi. D1 hạ cánh, dừng cánh quạt và được căn tâm trước khi người gửi đến.

Người gửi đưa mã QR đến đầu đọc, đặt [hộp](BOX/README.md) vào ngăn vừa mở rồi đóng cửa. Khi kiện đạt yêu cầu, thang nâng đưa khay lên bệ. Hai móc dưới drone kẹp vào hai khe trên hộp. D1 mang kiện về trạm trung tâm.

![D1 đáp trước, người gửi quét mã, đặt kiện vào B2 rồi D1 mang kiện về trạm](docs/demo/gui.gif)

## Nhận hàng

Drone D2 mang kiện từ trạm trung tâm tới tủ nhận. D2 [căn tâm](cad/README.md#căn-tâm) trên bệ rồi nhả hộp xuống khay. Thang đưa kiện về ngăn. Người nhận đưa mã QR trên điện thoại đến đầu đọc để mở cửa và lấy hàng.

![Drone giao kiện, người nhận quét mã và lấy hàng từ B2](docs/demo/nhan.gif)

## Kiện quá tải

Cân trên càng nâng đo được **3,20 kg**, vượt giới hạn 0,70 kg. Tủ hạ khay, thu càng rồi mở lại ngăn B2 để người gửi lấy lại kiện. D1 chờ trên bệ, cửa nóc vẫn đóng.

![Tủ báo quá tải và trả kiện cho người gửi](docs/demo/qua-tai.gif)

[Kiến trúc và xử lý lệnh](docs/README.md)
