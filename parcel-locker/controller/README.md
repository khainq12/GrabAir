# Bộ điều khiển STM32F411

[Nhận lệnh USB](main.py) → [Kiểm tra điều kiện](locker.py) → [Chu trình](cycle.py) →  [Đọc tín hiệu](hardware.py)

| Trạng thái | Phản hồi |
| --- | --- |
| Cửa chưa đóng hoặc chưa khóa | `DOOR_UNSECURED` |
| Có hộp trong ngăn cần trống hoặc thiếu hộp cần lấy | `SLOT_MISMATCH` |
| Một trong hai tầng càng chưa về giữa | `FORK_NOT_HOME` |
| Thiếu xác nhận ở một trong hai điểm tựa khay | `TRAY_UNVERIFIED` |
| Thiếu tiếp xúc chân đáp khi chuyển kiện | `SKIDS_MISSING` |
| Tín hiệu vị trí mâu thuẫn | `CONFLICTING_INPUTS` |

## L23 và bệ đáp

Mỗi ngăn có hai tiếp điểm thường mở tại hai điểm tựa khay. Theo thứ tự A1, A2, A3, B1, B2, B3, phía trái vào GPA0–5 và phía phải vào GPB0–5 của MCP23017 thứ tư (`0x23`). E16.4 cách ly tín hiệu 24 V. E30 chỉ phát hiện hộp. Tủ cần cả hai L23 đóng khi mở ngăn và trước khi thu càng sau khi đặt khay.

[![Hai tiếp điểm L23 mỗi ngăn](../docs/wiring/06-L23.png)](../docs/GA06-Wiring.pdf)

[Chân F411](../docs/F411-Pins.csv) · [Danh sách dây](../docs/GA06-Wiring.csv) · [Pi 4 qua USB](../edge/README.md) · [Datasheet MCP23017](https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP23017-Data-Sheet-DS20001952.pdf)

## Trình tự tự động

- `AUTO_SHIP` yêu cầu D1 đã đáp, cánh dừng, cửa khóa và khay trống. CX và CY căn tâm trước `WAIT_QR`. Cửa chỉ mở sau `DROP_AUTH`. Cân lấy trung vị năm mẫu ổn định. Khi vượt tải, tủ đặt lại khay và trả kiện, giữ cửa nóc đóng.
- `AUTO_SEND` dành cho kiện đã lưu. `AUTO_RECV` dùng ở đầu nhận. Z đưa càng tới tầng, X1 và X2 đưa càng ra, Z nhấc khay. Thu X2 rồi X1, mở nóc D và đưa khay lên. Ở `HANDOFF`, tủ chờ `TRANSFER` và kiểm tra thay đổi E35. Khi nhận, tủ cân lại trước khi hạ khay về ngăn.
- `AUTO_PICK` đợi bệ trống, mở ngăn đã xác thực rồi kiểm tra hết kiện và khóa lại. `AUTO_CENTER` thử căn tâm. `AUTO_DROP` thử riêng bước gửi và cân, yêu cầu đủ chân đáp và quyền tại chỗ.

USB dùng `GA1 <id> <lệnh> <đối_số>` kết thúc LF. ID gồm 16 chữ số hex thường. Đối số là ngăn, hoặc `-` cho `AUTO_CENTER` và `STOP`. `POLL`, `DROP_AUTH` và `TRANSFER` dùng ID chu trình làm đối số, mỗi dòng có ID mới. Pi phải duy trì `POLL` trước hạn 1,5 giây. Lỗi chuyển động hoặc `STOP` khóa bộ điều khiển đến khi kiểm tra và reset tại chỗ.

## Trước khi chạy thật

`AUTO_ENABLED=False` và `PROFILE=None` trong [config.py](config.py). Số đếm trong bài thử chỉ dùng cho đồ gá giả lập. Các dòng `HOLD` cần được chốt với thiết bị thật.

| Cấu hình cần đo | Ý nghĩa |
|---|---|
| `ZERO_COUNTS`, `COUNTS_PER_G`, `STABILITY_G` | Bì khay, hệ số cân và độ phân tán cho phép |
| `dir`, `period_ms` | Mức DIR dương và khoảng cách tối thiểu giữa hai xung từng trục Z, X1, X2, D, CX, CY |
| `steps` | Hành trình X1, X2, D, CX, CY và tọa độ Z_BOTTOM_SHELF, Z_MIDDLE, Z_TOP_SHELF, Z_ROOF cùng gốc |
| `lift`, `margin` | Số bước nhấc khay và dung sai công tắc. Mốc tầng ứng với càng ở dưới khay |
| `z_enable`, `enable_ms`, `release_ms`, `pulse_ms`, `settle_ms` | Cực ENA trục Z, thời gian chờ driver, nhả phanh, xung chốt và ổn định cân |
| `commissioned` | Xác nhận tại chỗ sau khi thử độc lập. Không dùng chung với ALLOW_PIN_TEST |

Bắt đầu ở một mốc tầng đã xác định, càng ở giữa, thanh căn tâm thu và phanh giữ. Firmware không tự tìm gốc khi chưa rõ vị trí. Mỗi vòng chỉ phát tối đa một xung. Phải đo tốc độ thực và độ trễ USB/I²C trên bo.

E40 phải giám sát độc lập quyền chạy, dừng khẩn, rào, dừng cánh quạt, chống kẹt, mất nhịp và chặn nhả chốt khi đang chuyển động. E19 phải duy trì tải khi mất nguồn, kiểm tra mô-men giữ trước khi nhả và xác nhận đã giữ trước khi cắt lực. Không suy ra phanh đã nhả chỉ từ mất tín hiệu giữ. Chưa cấp động lực cho đến khi thử các liên động trên đồ gá. [Tham khảo an toàn máy](https://www.hse.gov.uk/agriculture/topics/machinery/safe-use-4.htm).
