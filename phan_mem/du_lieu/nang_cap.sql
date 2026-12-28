-- Thêm cột cho CSDL đã tạo từ trước. Chạy lại bao nhiêu lần cũng được
IF COL_LENGTH('doi_tac', 'khoa_bi_mat') IS NULL ALTER TABLE doi_tac ADD khoa_bi_mat VARCHAR(64) NULL, dia_chi_bao VARCHAR(300) NULL;
IF COL_LENGTH('drone', 'khoa_bi_mat') IS NULL ALTER TABLE drone ADD khoa_bi_mat VARCHAR(64) NULL;
IF COL_LENGTH('don_hang', 'ma_don_ben_ho') IS NULL ALTER TABLE don_hang ADD ma_don_ben_ho VARCHAR(50) NULL;
IF COL_LENGTH('nhat_ky', 'bao_luc') IS NULL ALTER TABLE nhat_ky ADD bao_luc DATETIME2(0) NULL;
GO
-- Ứng dụng đối tác lỡ gửi một đơn hai lần thì chỉ có một đơn được tạo
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'khong_trung_don_doi_tac')
    CREATE UNIQUE INDEX khong_trung_don_doi_tac ON don_hang (nguoi_nhan, ma_don_ben_ho) WHERE ma_don_ben_ho IS NOT NULL;
GO
-- Hàng không ai lấy: hạn lấy, đã nhắc lúc nào, đã gia hạn chưa
IF COL_LENGTH('don_hang', 'han_lay') IS NULL ALTER TABLE don_hang ADD han_lay DATETIME2(0) NULL, nhac_luc DATETIME2(0) NULL,
    da_gia_han BIT NOT NULL CONSTRAINT chua_gia_han DEFAULT 0;
-- Shipper lấy hàng ở cửa hàng nào, đưa tới trung tâm (diem_gui) lúc nào
IF COL_LENGTH('don_hang', 'cua_hang_vi_do') IS NULL ALTER TABLE don_hang ADD cua_hang_vi_do FLOAT NULL, cua_hang_kinh_do FLOAT NULL,
    trung_tam_luc DATETIME2(0) NULL;
GO
UPDATE don_hang SET han_lay = DATEADD(MINUTE, 120, toi_luc) WHERE trang_thai = N'Chờ lấy' AND han_lay IS NULL;
-- Thêm trạng thái và vai trò mới: bỏ luật cũ, đặt lại luật rộng hơn. Hàng chờ thu hồi vẫn chiếm ô
IF NOT EXISTS (SELECT 1 FROM sys.check_constraints WHERE definition LIKE N'%Shipper đang lấy hàng%')
BEGIN
    DECLARE @bo NVARCHAR(MAX) = N'';
    SELECT @bo += N'ALTER TABLE ' + OBJECT_NAME(parent_object_id) + N' DROP CONSTRAINT ' + QUOTENAME(name) + N';'
    FROM sys.check_constraints
    WHERE (parent_object_id = OBJECT_ID('don_hang') AND definition LIKE '%trang_thai%')
       OR (parent_object_id = OBJECT_ID('nguoi_dung') AND definition LIKE '%vai_tro%');
    EXEC (@bo);
    ALTER TABLE don_hang ADD CONSTRAINT trang_thai_don CHECK (trang_thai IN
        (N'Shipper đang lấy hàng', N'Đang đi giao', N'Chờ lấy', N'Đã lấy', N'Shipper đang giao', N'Đã giao tận nhà',
         N'Chuyển cho shipper', N'Đã huỷ', N'Chờ thu hồi', N'Đã thu hồi'));
    ALTER TABLE nguoi_dung ADD CONSTRAINT vai_tro_nguoi_dung CHECK (vai_tro IN ('khach', 'shipper', 'nhan_vien'));
    DROP INDEX mot_o_mot_don ON don_hang;
    CREATE UNIQUE INDEX mot_o_mot_don ON don_hang (diem_nhan, so_o)
        WHERE trang_thai IN (N'Shipper đang lấy hàng', N'Đang đi giao', N'Chờ lấy', N'Chờ thu hồi');
END
