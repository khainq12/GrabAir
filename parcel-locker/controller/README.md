# Bộ điều khiển STM32F411

[Nhận lệnh USB](main.py) → [Kiểm tra điều kiện](locker.py) → [Đọc tín hiệu](hardware.py)

| Trạng thái | Phản hồi |
| --- | --- |
| Cửa chưa đóng hoặc chưa khóa | `DOOR_UNSECURED` |
| Có hộp trong ngăn cần trống hoặc thiếu hộp cần lấy | `SLOT_MISMATCH` |
| Một trong hai tầng càng chưa về giữa | `FORK_NOT_HOME` |
| Thiếu xác nhận ở một trong hai điểm tựa khay | `TRAY_UNVERIFIED` |
| Thiếu tiếp xúc chân đáp khi chuyển kiện | `SKIDS_MISSING` |
| Tín hiệu vị trí mâu thuẫn | `CONFLICTING_INPUTS` |

Cảm biến hộp E30 không xác nhận vị trí khay. Hai điểm kiểm tra L23 mỗi ngăn chưa đấu nối. Bản R0 từ chối yêu cầu dùng ngăn khi chưa nhận đủ cả hai tín hiệu. [Bộ thử](../tests/test_bridge.py) mô phỏng riêng từng trạng thái.

[Kiến trúc điều khiển](../docs/README.md) · [Kết nối Pi 4](../edge/README.md)
