-- THIẾT KẾ CSDL CỦA GRABAIR (SQL Server)
-- Vị trí drone đổi liên tục nên giữ trong bộ nhớ. CSDL chỉ ghi khi có việc xảy ra: có đơn, tới tủ, quét QR...

-- ===== 1. NGƯỜI =====

-- Ứng dụng gọi vào GrabAir. Khách đăng ký ở bên họ, không đăng ký ở GrabAir
CREATE TABLE doi_tac (
    ma          VARCHAR(20)   NOT NULL PRIMARY KEY,
    ten         NVARCHAR(100) NOT NULL
);

-- Khách và shipper. Chỉ giữ những gì cần để giao hàng, không giữ mật khẩu
CREATE TABLE nguoi_dung (
    id          INT IDENTITY  NOT NULL PRIMARY KEY,
    ma_doi_tac  VARCHAR(20)   NOT NULL REFERENCES doi_tac(ma),
    ma_ben_ho   VARCHAR(50)   NOT NULL,                       -- mã tài khoản ở ứng dụng đối tác
    vai_tro     VARCHAR(10)   NOT NULL CHECK (vai_tro IN ('khach', 'shipper')),
    ho_ten      NVARCHAR(100) NOT NULL,
    sdt         VARCHAR(15)   NOT NULL,
    dia_chi     NVARCHAR(200) NULL,
    UNIQUE (ma_doi_tac, ma_ben_ho)                            -- một tài khoản chỉ có một dòng
);

-- ===== 2. THIẾT BỊ =====

-- Trung tâm (loai = tram, nơi shipper đưa hàng tới, drone đỗ và sạc) và tủ nhận hàng (loai = tu)
CREATE TABLE diem (
    ma          VARCHAR(10)   NOT NULL PRIMARY KEY,           -- T0, T1...
    loai        VARCHAR(10)   NOT NULL CHECK (loai IN ('tram', 'tu')),
    ten         NVARCHAR(100) NOT NULL,
    vi_do       FLOAT         NOT NULL,
    kinh_do     FLOAT         NOT NULL
);

-- Các ô trong mỗi tủ. Ô nào đang trống thì suy ra từ bảng don_hang, không ghi ở đây
CREATE TABLE o_tu (
    ma_diem     VARCHAR(10)   NOT NULL REFERENCES diem(ma),
    so_o        INT           NOT NULL,
    hong        BIT           NOT NULL DEFAULT 0,             -- 1 là ô hỏng, không xếp hàng vào
    PRIMARY KEY (ma_diem, so_o)
);

CREATE TABLE drone (
    ma          VARCHAR(10)   NOT NULL PRIMARY KEY,
    ten         NVARCHAR(100) NOT NULL
);

-- ===== 3. ĐƠN HÀNG =====

CREATE TABLE don_hang (
    so          INT IDENTITY  NOT NULL PRIMARY KEY,           -- tự tăng: 1, 2, 3...
    nguoi_nhan  INT           NOT NULL REFERENCES nguoi_dung(id),
    ma_drone    VARCHAR(10)   NOT NULL REFERENCES drone(ma),
    diem_gui    VARCHAR(10)   NOT NULL REFERENCES diem(ma),       -- trung tâm nhận hàng của shipper
    diem_nhan   VARCHAR(10)   NOT NULL,
    so_o        INT           NOT NULL,                       -- ô tủ giữ sẵn cho đơn này
    can_nang_kg FLOAT         NOT NULL CHECK (can_nang_kg > 0),
    trang_thai  NVARCHAR(30)  NOT NULL CHECK (trang_thai IN
                (N'Đang đi giao', N'Chờ lấy', N'Đã lấy', N'Shipper đang giao', N'Đã giao tận nhà',
                 N'Chuyển cho shipper', N'Đã huỷ')),
    ly_do       NVARCHAR(100) NULL,                           -- vì sao phải chuyển cho shipper hoặc huỷ
    phut_giao   FLOAT         NULL,
    tao_luc     DATETIME2(0)  NOT NULL,
    toi_luc     DATETIME2(0)  NULL,                           -- hàng tới tủ lúc nào
    lay_luc     DATETIME2(0)  NULL,                           -- hàng ra khỏi tủ lúc nào
    FOREIGN KEY (diem_nhan, so_o) REFERENCES o_tu(ma_diem, so_o)
);

-- Một ô chỉ giữ cho một đơn tại một thời điểm. CSDL tự chặn nếu phần mềm lỡ xếp trùng
CREATE UNIQUE INDEX mot_o_mot_don ON don_hang (diem_nhan, so_o)
    WHERE trang_thai IN (N'Đang đi giao', N'Chờ lấy');

-- Dịch vụ thêm: shipper lấy hàng ở tủ mang tới nhà. Đơn nào không đặt thì không có dòng ở đây
CREATE TABLE giao_tan_nha (
    so_don      INT           NOT NULL PRIMARY KEY REFERENCES don_hang(so),   -- mỗi đơn nhiều nhất một lần
    shipper     INT           NOT NULL REFERENCES nguoi_dung(id),
    dia_chi     NVARCHAR(200) NOT NULL,
    trang_thai  NVARCHAR(20)  NOT NULL CHECK (trang_thai IN (N'Chờ lấy ở tủ', N'Đang giao', N'Đã giao', N'Đã huỷ')),
    dat_luc     DATETIME2(0)  NOT NULL,
    xong_luc    DATETIME2(0)  NULL
);

-- ===== 4. MỞ TỦ =====

-- Ai được mở tủ lấy đơn nào. Mỗi người một QR riêng, nên biết chính xác ai đã lấy hàng
CREATE TABLE quyen_mo_tu (
    id          INT IDENTITY  NOT NULL PRIMARY KEY,
    so_don      INT           NOT NULL REFERENCES don_hang(so),
    nguoi       INT           NOT NULL REFERENCES nguoi_dung(id),
    ma_qr       VARCHAR(30)   NOT NULL UNIQUE,
    tao_luc     DATETIME2(0)  NOT NULL,
    dung_luc    DATETIME2(0)  NULL,                           -- để trống là chưa dùng
    UNIQUE (so_don, nguoi)
);

-- Mỗi lần có người đưa QR vào tủ, đúng hay sai đều ghi
CREATE TABLE lan_quet (
    id          INT IDENTITY  NOT NULL PRIMARY KEY,
    ma_diem     VARCHAR(10)   NOT NULL REFERENCES diem(ma),
    quyen       INT           NULL REFERENCES quyen_mo_tu(id),   -- để trống nếu QR lạ
    luc         DATETIME2(0)  NOT NULL,
    mo_duoc     BIT           NOT NULL,
    ket_qua     NVARCHAR(200) NOT NULL
);

-- Lịch sử của từng đơn
CREATE TABLE nhat_ky (
    id          INT IDENTITY  NOT NULL PRIMARY KEY,
    so_don      INT           NOT NULL REFERENCES don_hang(so),
    luc         DATETIME2(0)  NOT NULL,
    su_kien     NVARCHAR(200) NOT NULL
);
