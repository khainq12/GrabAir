# Nối GrabAir với bên ngoài

```mermaid
flowchart LR
  A[Ứng dụng đối tác] -- hỏi giao được không, tạo đơn --> G[Máy chủ GrabAir]
  G -- tự báo khi đơn đổi trạng thái --> A
  D[Máy tính nhỏ trên drone] -- vị trí, pin, tới nơi chưa --> G
  G -- chặng bay, vùng cấm --> D
  D -- ra lệnh --> M[Mạch bay]
  T[Máy quét ở tủ] -- mã QR --> G
  G -- mở ô số mấy --> T
```

## 1. Ứng dụng đối tác

| Họ gọi | Để làm gì |
|---|---|
| `POST /api/v1/hoi-thu` | Hỏi trước khi khách bấm đặt: giao được không, mấy phút |
| `POST /api/v1/don` | Tạo đơn. Gửi lại cùng `ma_don` thì trả về đơn cũ |
| `GET /api/v1/don/<ma_don>` | Đơn tới đâu, drone ở đâu, QR là gì |
| `POST /api/v1/don/<ma_don>/tan-nha` | Đặt thêm shipper mang từ tủ về nhà |
| `POST /api/v1/don/<ma_don>/gia-han` | Khách xin thêm giờ lấy hàng, mỗi đơn một lần |
| `POST /api/v1/don/<ma_don>/huy` | Huỷ đơn. Được khi hàng chưa rời chỗ gửi, hoặc đã nằm trong tủ |

Mỗi lần gọi kèm ba dòng đầu thư: `X-Doi-Tac` (mã đối tác), `X-Thoi-Gian` (số giây), `X-Chu-Ky`.
Chữ ký = HMAC-SHA256(khoá bí mật, `thời gian` + xuống dòng + `POST /api/v1/don` + xuống dòng + `nội dung`).

GrabAir tự báo tới `dia_chi_bao` của họ, ký cùng cách nhưng dòng giữa là `BAO`. Bên họ không nhận được thì gửi lại, tối đa 24 giờ. Một tin có thể tới hai lần, họ dựa vào `id` để bỏ tin trùng.

**Hàng không ai lấy** (số phút đổi trong `tham_so.py`):

| Lúc | GrabAir làm | Ứng dụng của họ làm |
|---|---|---|
| Hàng tới tủ | Báo tin, kèm hạn lấy `han_lay` | Nhắn khách, hiện QR |
| Còn 30 phút | Báo tin "Nhắc khách" | Nhắn khách lần nữa |
| Hết 120 phút | QR của khách hết tác dụng, cử nhân viên | Hiện nút gia hạn hoặc nhờ shipper |
| Nhân viên đã lấy | Đơn thành "Đã thu hồi", ô trống lại | Báo cửa hàng, hoàn tiền theo luật của họ |

**Việc của họ:** thêm lựa chọn "Drone GrabAir" ở bước chọn cách giao; gửi vị trí, cân nặng, mã và tên khách; mở một địa chỉ để nhận tin báo; hiện QR cho khách và shipper.

**Cần hỏi họ:** ai thu tiền của khách; hàng thu hồi về thì trả cửa hàng hay giao lại, ai trả phí; hàng hỏng thì ai chịu; shipper của họ hay của mình giao chặng cuối; họ có cho lấy số điện thoại không.

## 2. Drone

Máy tính nhỏ trên drone gửi `POST /api/drone/<mã>/tin` vài lần mỗi giây, kèm `X-Khoa-Drone`. Gửi: vị trí, pin, đang bay hay đỗ, xong chặng nào. Nhận: chặng tiếp theo, đường bay, độ cao, vùng cấm, có phải hạ cánh ngay không.

Drone tự lo khi mất sóng: chờ 2 phút rồi tự tính đường về trạm.

**Việc của bên drone:** gắn máy tính nhỏ (kiểu Raspberry Pi) nối với mạch bay, có 4G; thay lớp `MayBayGia` trong `mau/may_drone.py` bằng lệnh thật cho mạch bay; cài luật an toàn ngay trên mạch bay (pin yếu, mất sóng, hàng rào ảo).

**Cần hỏi Hải:**
1. Mạch bay loại gì, chạy phần mềm nào (PX4, ArduPilot hay loại khác)?
2. Có chỗ gắn máy tính nhỏ không, còn chở được bao nhiêu gam?
3. Nối bằng 4G hay sóng vô tuyến, xa bao nhiêu?
4. Bay 1 km tốn bao nhiêu % pin, chở thêm 1 kg tốn thêm bao nhiêu?
5. Lên, xuống và thả hàng vào tủ mất bao lâu? Sạc tại trạm hay thay pin?

## 3. Tủ

Máy quét gửi `POST /mo-tu` với `{tu, ma}`, nhận `{mo, so_o, cau}`.

**Cần hỏi bên tủ:** mỗi tủ mấy ô, ô to bao nhiêu; máy quét gửi mã đi bằng cách nào; mất mạng thì mở tủ thế nào; có cảm biến biết cửa đã đóng, đã có hàng không; drone thả hàng vào ô ra sao.

## Chưa có

- Chưa mã hoá đường truyền (https), phải có trước khi chạy ngoài mạng nội bộ. Cổng của tủ chưa có khoá riêng.
- Drone mất sóng đúng lúc vừa thả hàng quá 2 phút thì máy chủ vẫn chuyển đơn cho shipper dù hàng đã nằm trong tủ.
- Chương trình mẫu trên drone chưa tự hạ cánh khi vừa mất sóng vừa yếu pin. Drone thật để mạch bay lo việc này.
- Chưa tính tiền, kể cả phí gia hạn, phí thu hồi và phí huỷ.
- Hàng đã nằm trên drone thì chưa huỷ giữa đường được, phải chờ tới tủ.
