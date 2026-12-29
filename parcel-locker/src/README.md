# Dựng và kiểm tra mô hình

Dùng Python 3.11 trong môi trường ảo. Chạy tại thư mục `src`. `cad.py` xuất STEP và STL 1:1 theo mm cho tủ, thang nâng và hộp. `dxf.py` xuất bản vẽ phẳng.

```sh
python -m pip install -r requirements.txt
python cad.py
python dxf.py
python test.py
python check_lift.py
python check_slots.py
python coverage_check.py
```

Trong `src/preview`, dùng Node.js 22 trở lên để đóng gói [mô hình 3D](../Parcel-Locker.html) và kiểm tra chuyển động.

```sh
npm ci
node make.cjs
node delivery.cjs
node locker-app.cjs
node test-motion.mjs
node sweep.mjs
node test-fold.mjs
```

`make.cjs` dựng tủ R0. `delivery.cjs` dựng [chuyến giao nhận giữa hai tủ](../Giao-nhan.html) từ cùng dữ liệu hình học, có thêm khay phủ kín, tấm chữ U và drone minh họa.

- `test.py` kiểm tra các tư thế rời rạc. `check_lift.py` kiểm tra đầu vít, đệm, hành trình con trượt và đầu trục lắp puly. `check_slots.py` đo hai khe trên STEP. `coverage_check.py` kiểm tra phần đáy sau khi gấp.
- `sweep.mjs` kiểm tra khoảng chuyển động tương đối của các khối bao ở sáu ngăn, cả hai chiều. Chốt và lỗ định vị, vít me và đai ốc, thanh răng và bánh răng là các cặp lắp ghép.
- `test-fold.mjs` kiểm tra thứ tự gập, chuyển động của lưỡi gài và giao nhau giữa các tấm ở 60 tư thế mỗi giây. Bỏ qua các cặp chung nếp gấp và mối dán. Mô hình giả định nếp gấp lý tưởng, chưa tính biến dạng bìa, độ võng và sai số lắp.

Lệnh node locker-app.cjs dựng [tủ và ứng dụng](../Tu-va-app.html). Ba cảnh dùng chung hình học với chuyến giao nhận. Hai mã QR là dữ liệu mẫu. Đầu đọc ảo giải mã ảnh điện thoại của người gửi bằng jsQR. Ứng dụng, cân và máy chủ được mô phỏng cục bộ.

Các tệp HTML chứa giấy phép của Three.js và, khi dùng, jsQR.

Để xuất lại [GIF gấp hộp](../BOX/IMG/Fold.gif) từ cùng mô hình với trình xem 3D, chạy trong thư mục `src/preview` sau khi có `model.json`.

```sh
npm install --no-save --package-lock=false @napi-rs/canvas@0.1.100 sharp@0.35.5
node render-fold.cjs
```
