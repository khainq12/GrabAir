# Tủ 6 ngăn

[Toàn bộ tủ](GA06-Assembly.step) · [Thang nâng](GA06-Lift.step) · [Mô hình 3D](../Parcel-Locker.html) · [Bản vẽ](../docs/GA06-Drawings.pdf) · [Vật tư và ốc vít](../docs/GA06-BOM.xlsx)

![Tủ có vỏ và mặt cắt](../docs/GA06-Preview.png)

| Bộ phận | Kích thước (mm) |
| --- | --- |
| Thân tủ, rộng × sâu × cao | 1.450 × 720 × 1.450 |
| Bệ đáp | 1.450 × 1.100, cao 1.530 |
| Mặt thanh kê, từ tầng trên xuống | 1.160 / 740 / 320 |
| [Hộp](../BOX/README.md) | 300 × 250 × 200 |

![Mặt trước, nóc và mặt sau](../docs/GA06-Views.png)

## Khay và càng nâng

[Mô phỏng giao nhận](../Giao-nhan.html) dùng phương án khay để duyệt. Chọn **Mặt đặt hộp** hoặc **Mặt dưới khay** để xem hai phía. Lớp phủ 1 mm che bốn lỗ chốt từ phía trên. Gờ hai bên và phía sau cao 12 mm, hai gờ phía cửa cao 5 mm. Tấm chữ U nằm dưới thanh kê.

![Mặt đặt hộp và mặt dưới khay đề xuất](../docs/GA06-Khay.png)

Các tệp STEP, DXF và BOM bên dưới vẫn theo R0. Cần thử khối lượng bì, độ rơ, độ bền gờ và cơ cấu khóa cửa trên mẫu thật. Drone và hai cụm servo trong mô phỏng minh họa trình tự bàn giao.

![Trái là khay có đệm và tấm nối từ cửa. Phải là hai thanh kê và mặt càng khi tháo khay.](../docs/GA06-Seat.png)

- [Tấm nối L18](DXF/L18.dxf) che khoảng trống từ cửa đến [khay L17](DXF/L17.dxf). Tám đệm vát dẫn hộp vào giữa và giữ bốn cạnh.
- Hai thanh kê đỡ hai mép khay. Khoảng trống 224 mm nằm **dưới khay**. Hai chốt trên thanh trước định vị khay trong ngăn.
- [Càng X04](DXF/X04.dxf) luồn vào dưới khay. Chốt trên càng vào lỗ tròn và rãnh định vị trước khi nhấc. Càng nâng khay khỏi chốt cố định rồi mới rút ngang.

![Càng lấy và trả khay](../docs/GA06-Fork.gif)

![Khay, hình chiếu mặt càng trên đáy hộp và mặt cắt qua hai thanh kê](../docs/GA06-Tray.png)

Mặt càng 300 × 204 mm đỡ qua khay, phủ **81,6%** diện tích đáy hộp khi đặt giữa. Với độ lệch ±5 mm theo hai trục, trừ cả bốn lỗ định vị, diện tích chiếu còn ít nhất **79,99%**. Đây là phép tính hình học. Cần thử độ rơ và độ trượt khi phanh với kiện lệch tải, tối đa **2,5 kg cả hộp**.

## Căn tâm

Sau khi cánh quạt dừng, hai cặp thanh đẩy lần lượt đưa chân đáp về tâm theo trục X và Y.

![Căn tâm chân đáp trên bệ](../docs/demo/05-centering.gif)

Tải [tệp HTML](../Parcel-Locker.html) về máy, mở bằng trình duyệt có WebGL2. Chọn **Khe luồn càng** hoặc **Bệ đáp**, chọn chiều chuyển và ngăn rồi bấm **Chạy**.

Bản R0 dùng để kiểm tra bố trí. Chưa kiểm tải, độ bền, phanh, neo tủ và khóa liên động trên mẫu thật. [Cách kiểm tra mô hình](../src/README.md).
