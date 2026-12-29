# Mô phỏng tủ và ứng dụng

Shipper nhận hàng từ khách rồi đến tủ bằng xe máy điện. D1 đã đáp sẵn. Shipper lấy hộp rỗng bên hông tủ, đóng gói, quét mã và đặt kiện vào B2. Nếu tủ nhận hàng, shipper về tay không. Nếu quá tải, shipper lấy lại hộp và đặt lên giá sau trước khi chạy về. Cảnh nhận bắt đầu khi D2 đưa kiện tới tủ nhận.

Ngăn hộp rỗng và bàn đóng gói là phương án minh họa trong mô phỏng, chưa có trong CAD R0.

Tải [tệp HTML](../../Tu-va-app.html) rồi mở bằng trình duyệt có WebGL2. Chọn **Quá tải** → **Xem cân kiện** để đến thẳng bước cân.

| Quy trình | Toàn cảnh | Bên trong tủ | Ứng dụng |
| --- | --- | --- | --- |
| [Gửi hàng](gui.gif) | [Shipper và drone](gui-toan-canh.gif) | [Đưa kiện lên bệ](gui-trong-tu.gif) | [Mã gửi](gui-app.gif) |
| [Nhận hàng](nhan.gif) | [Người nhận và drone](nhan-toan-canh.gif) | [Đưa kiện về ngăn](nhan-trong-tu.gif) | [Mã nhận](nhan-app.gif) |
| [Quá tải](qua-tai.gif) | [Trả kiện](qua-tai-toan-canh.gif) | [Cân và thu càng](qua-tai-trong-tu.gif) | [Báo vượt tải](qua-tai-app.gif) |

Giao diện dựa trên [ứng dụng mẫu của nhóm](../../../phan_mem/mau/ung_dung_doi_tac.html). Trong bản minh họa, ô số 4 tương ứng với ngăn B2. Mã gửi trên điện thoại shipper dùng cho mô phỏng, chưa kết nối với máy chủ.

## Góc cận cảnh cơ cấu

[Đặt kiện vào ngăn](01-drop-off.gif) · [Hai móc lấy kiện](02-locker-to-drone.gif) · [Drone nhả kiện](03-drone-to-locker.gif) · [Mở ngăn nhận hàng](04-pick-up.gif) · [Căn tâm](05-centering.gif)
