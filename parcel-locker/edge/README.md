# Pi 4 và Black Pill F411

[Kiến trúc và xử lý lệnh](../docs/README.md) · [F411](../controller/) · [Giao tiếp với FMS](../docs/interfaces.md)

Pi 4 cắm LAN vào router E09. FMS gửi lệnh qua broker MQTT. Pi kiểm tra mã trạm, hạn dùng và ID, chuyển một dòng qua USB CDC đến F411, rồi gửi phản hồi cùng ID cho FMS. Đây là giao thức đề xuất để thử trên bàn. Các kết nối ghi HOLD chưa chốt được đầu cọc, thiết bị hoặc bảo vệ.

## Devboard

Dùng [WeAct Black Pill V2.0 F411CE](https://stm32-base.org/assets/pdf/boards/original-schematic-STM32F411CEU6_WeAct_Black_Pill_V2.0.pdf) 25 MHz, không gắn flash U3. Kiểm đúng phiên bản, sơ đồ và nhãn chân trên bo. Dùng bản [MicroPython WEACT_F411_BLACKPILL](https://micropython.org/download/WEACT_F411_BLACKPILL/) tương ứng. Sao lưu trước khi nạp.

Thử riêng tín hiệu khi đã tách nguồn động lực, phanh, driver và chốt. Giữ RUN_PERMIT thấp. Pi cấp cho J1 bằng một cáp USB-A sang USB-C có dữ liệu. Để hở cả hai chân 5 V của devboard. Không cấp 24 V vào GPIO. Xác minh dòng tổng trên đường 3,3 V trước khi nối các bo phụ.

Từ thư mục `parcel-locker`, dùng `mpremote` để chép mã lên bo đã cài MicroPython. Thay cổng theo máy. Khi cập nhật, dừng dịch vụ Pi, giữ KEY lúc reset để vào REPL, sau đó nhả KEY.

```sh
mpremote connect /dev/ttyACM0 fs cp controller/boot.py controller/config.py controller/hardware.py controller/pins.py controller/locker.py controller/main.py :
```

Reset không giữ KEY. [USB VCP](https://docs.micropython.org/en/latest/library/pyb.USB_VCP.html) dùng dòng ASCII kết thúc LF. Thử `GA1 0123456789abcdef PING -` trên một cổng duy nhất. Phản hồi dự kiến là `["0123456789abcdef","OK","PONG",{"mode":"bench","board":"F411CE"}]`. PING chỉ kiểm tra giao tiếp. STATUS cần ba MCP23017. Các bit theo thứ tự INPUTS trong [pins.py](../controller/pins.py). Bốn bit feet lần lượt là LF, LR, RF, RR.

Để cân, đặt khay L17 trống đúng vị trí trên X04. Ghi ZERO_COUNTS từ hx_raw. Tính COUNTS_PER_G bằng chênh lệch số đếm chia cho khối lượng chuẩn tính theo gam. Đặt STABILITY_G theo độ phân tán đã đo trong [config.py](../controller/config.py). Kiểm tra từng khay. Nếu bì khác nhau đáng kể, cần quản lý bì theo từng khay trước khi sử dụng. [Ngưỡng nhận kiện](../docs/interfaces.md#khối-lượng-kiện) là 2,50 kg cả hộp sau khi làm tròn đến 0,01 kg. Load cell 5 kg chịu cả khay và gá.

## Dịch vụ Pi

Trong thư mục `edge` trên Pi OS có Python 3, venv và systemd, tạo tài khoản hệ thống `grabair` nếu chưa có. Chép mẫu cấu hình lần đầu và đặt đường dẫn USB ổn định theo `ls -l /dev/serial/by-id/`. Đồng bộ giờ hệ thống. Kiểm tra IP và tuyến LAN tới broker.

```sh
id grabair >/dev/null 2>&1 || sudo useradd --system --user-group --shell /usr/sbin/nologin grabair
sudo install -d /opt/grabair
sudo install -d -m 0750 -g grabair /etc/grabair
sudo install -m 0644 bridge.py requirements.txt /opt/grabair/
sudo python3 -m venv /opt/grabair/.venv
sudo /opt/grabair/.venv/bin/pip install -r /opt/grabair/requirements.txt
sudo install -m 0644 grabair.service /etc/systemd/system/
sudo test -e /etc/grabair/locker.env || sudo install -m 0640 -g grabair locker.env.example /etc/grabair/locker.env
```

Thay MQTT_HOST, STATION_ID và USB_DEVICE trong `/etc/grabair/locker.env`. Đặt CA, chứng chỉ và khóa riêng do quản trị broker cấp tại các đường dẫn trong tệp này. Chỉ root và nhóm grabair được đọc khóa. Không đưa khóa lên Git. Dùng chứng chỉ riêng cho mỗi trạm. Với trạm GA06, cho tài khoản tủ đọc mỗi `grabair/v1/lockers/GA06/cmd`, ghi `/evt` và `/availability` cùng tiền tố. Kết nối sản phẩm thử dùng [Paho](https://eclipse.dev/paho/files/paho.mqtt.python/html/client.html), mTLS cổng 8883.

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now grabair.service
journalctl -u grabair.service -n 30
```

## Lệnh thử từ FMS

MQTT 3.1.1, QoS 1. Cấm retain trên lệnh. Mỗi ID có 16 ký tự hex thường. Thời gian Unix tính bằng giây, hiệu lực tối đa 30 giây. Tạo payload mới tại thời điểm gửi.

```python
import json, secrets, time
t = int(time.time())
job = dict(station_id="GA06", event_id=secrets.token_hex(8),
           type="slot_status", slot_id="A2", issued_at=t, expires_at=t+20)
# client là kết nối FMS đã được xác thực và đã đăng ký nhận evt.
client.publish("grabair/v1/lockers/GA06/cmd", json.dumps(job), qos=1, retain=False)
```

| type | Tham số bổ sung | Phản hồi |
| --- | --- | --- |
| ping, status, weigh | Không | PONG, STATUS, WEIGHT hoặc mã lỗi |
| slot_status | slot_id | BOX, CLOSED, LOCKED |
| stop | Không | STOPPED, khóa thử nghiệm đến khi reset |
| reserve_inbound, pickup_authorized | slot_id, order_id | Kiểm tra điều kiện ngăn |
| prepare_dispatch, prepare_receive | slot_id, order_id, transfer_id, drone_id | Kiểm tra ngăn và chân đáp |
| center, check_deck | Không | Kiểm tra tín hiệu tại bệ |

Chỉ dùng A1–A3, B1–B3. Pi lưu ID trong SQLite 7 ngày. Yêu cầu trùng còn hạn trả kết quả đã ghi. Sai trạm, sai định dạng, hết hạn hoặc ID xung đột sẽ bị loại. Khi nhận USB_UNCONFIRMED hoặc UNKNOWN_RESULT, kiểm tra tại chỗ. Trạng thái online chỉ xác nhận kết nối MQTT.

**Giới hạn thử nghiệm** — PREFLIGHT_ONLY luôn đi cùng executed=false. Firmware chưa chạy trục, cấp ngăn, nhả chốt hay xác nhận chuyển kiện qua FMS. STOP là lệnh phần mềm. Dừng khẩn, phanh, chống rơi và chống kẹt cần phần cứng độc lập. ALLOW_PIN_TEST mặc định tắt. Không cho phép điều khiển chân qua MQTT.

Nếu chưa xác nhận hai điểm tựa khay L23, F411 trả `TRAY_UNVERIFIED`. Khi một trong hai tầng càng chưa về giữa, F411 trả `FORK_NOT_HOME`. R0 chưa đấu L23 nên chỉ bộ thử mô phỏng được phép trả đủ hai tín hiệu.

## Kiểm tra trên máy phát triển

Trong `parcel-locker`, dùng một venv Python 3.11. Bài MQTT tùy chọn chỉ chạy ở địa chỉ loopback, mô phỏng USB và không thử chứng chỉ thật.

```sh
python -m pip install -r edge/requirements.txt
python -m unittest discover -s tests -v
python -m pip install amqtt==0.11.3
python tests/local_mqtt.py
```
