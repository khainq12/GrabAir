# Tủ giao nhận GrabAir

[Tủ 6 ngăn](cad/README.md) nhận kiện từ cửa hàng, chuyển lên drone và giữ hàng cho đến khi người nhận đến lấy. Mỗi kiện tối đa **2,50 kg cả hộp**.

[Tải mô phỏng tủ và ứng dụng](Tu-va-app.html?raw=1) · [Toàn tuyến giữa hai tủ](Giao-nhan.html) · [Từng góc nhìn](docs/demo/README.md)

## Gửi hàng

Người gửi đưa mã QR đến đầu đọc, đặt [hộp](BOX/README.md) vào ngăn vừa mở rồi đóng cửa. Khi kiện đạt yêu cầu, thang nâng đưa khay lên bệ. Hai móc dưới drone kẹp vào hai khe trên hộp.

![Người gửi quét mã, đặt kiện vào B2 và drone lấy hàng](docs/demo/gui.gif)

## Nhận hàng

Drone [căn tâm](cad/README.md#căn-tâm) trên bệ rồi nhả hộp xuống khay. Thang đưa kiện về ngăn. Người nhận đưa mã QR trên điện thoại đến đầu đọc để mở cửa và lấy hàng.

![Drone giao kiện, người nhận quét mã và lấy hàng từ B2](docs/demo/nhan.gif)

## Kiện quá tải

Cân trên càng nâng đo được **3,20 kg**, vượt giới hạn 0,70 kg. Tủ hạ khay, thu càng rồi mở lại ngăn B2 để người gửi lấy lại kiện. Cửa nóc vẫn đóng.

![Tủ báo quá tải và trả kiện cho người gửi](docs/demo/qua-tai.gif)

Các cảnh chạy ngoại tuyến. [Bộ điều khiển](docs/README.md) hiện mới kiểm tra điều kiện vận hành.
