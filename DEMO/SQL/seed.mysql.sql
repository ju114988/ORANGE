USE orange_rental;

INSERT INTO roles (code, name, description) VALUES
  ('system_staff', 'Nhân viên hệ thống', 'Cập nhật dữ liệu vận hành hằng ngày'),
  ('owner', 'Chủ trọ', 'Xem toàn bộ dữ liệu, báo cáo và duyệt giá thuê'),
  ('tenant', 'Người thuê', 'Xem hợp đồng, hóa đơn và lịch sử thanh toán của bản thân');

INSERT INTO permissions (code, name, module_name) VALUES
  ('rooms:read', 'Xem danh sách phòng', 'rooms'),
  ('rooms:write', 'Tạo và chỉnh sửa phòng', 'rooms'),
  ('rooms:delete', 'Xóa phòng', 'rooms'),
  ('tenants:write', 'Quản lý người thuê', 'tenants'),
  ('contracts:write', 'Tạo, gia hạn và kết thúc hợp đồng', 'contracts'),
  ('invoices:write', 'Lập hóa đơn', 'invoices'),
  ('payments:confirm', 'Xác nhận thanh toán', 'payments'),
  ('reports:read', 'Xem báo cáo doanh thu', 'reports'),
  ('pricing:approve', 'Duyệt giá thuê AI', 'ai'),
  ('system:manage', 'Cài đặt hệ thống và phân chức năng', 'system'),
  ('self:contracts', 'Xem hợp đồng của bản thân', 'self'),
  ('self:invoices', 'Xem hóa đơn của bản thân', 'self'),
  ('self:payment-history', 'Xem lịch sử thanh toán của bản thân', 'self');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p
WHERE r.code = 'owner';

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.code IN (
  'rooms:read',
  'rooms:write',
  'tenants:write',
  'contracts:write',
  'invoices:write',
  'payments:confirm',
  'reports:read',
  'pricing:approve'
)
WHERE r.code = 'system_staff';

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id
FROM roles r
JOIN permissions p ON p.code IN ('self:contracts', 'self:invoices', 'self:payment-history')
WHERE r.code = 'tenant';

INSERT INTO users (user_code, full_name, citizen_id, phone, username, password_hash, role_id) VALUES
  ('U001', 'Trần Minh Anh', '001203004567', '0988123456', 'nhanvien01', '$demo$12345678', (SELECT id FROM roles WHERE code = 'system_staff')),
  ('U002', 'Nguyễn Hoàng Nam', '001199003333', '0912345678', 'chutro01', '$demo$12345678', (SELECT id FROM roles WHERE code = 'owner')),
  ('U003', 'Nguyễn Văn An', '001205001111', '0987000111', 'nguoithue01', '$demo$12345678', (SELECT id FROM roles WHERE code = 'tenant'));

INSERT INTO rooms (
  room_code,
  area_m2,
  rent_price,
  electric_price,
  water_price,
  contract_term_months,
  owner_user_id,
  manager_user_id,
  tenant_name,
  status
) VALUES
  ('P101', 18, 2500000, 3800, 18000, 12, (SELECT id FROM users WHERE user_code = 'U002'), (SELECT id FROM users WHERE user_code = 'U001'), 'Nguyễn Văn An', 'occupied'),
  ('P102', 22, 3100000, 3800, 18000, 6, (SELECT id FROM users WHERE user_code = 'U002'), (SELECT id FROM users WHERE user_code = 'U001'), NULL, 'empty'),
  ('P201', 16, 2000000, 3800, 18000, 12, (SELECT id FROM users WHERE user_code = 'U002'), (SELECT id FROM users WHERE user_code = 'U001'), 'Lê Minh Huy', 'occupied'),
  ('P202', 25, 3600000, 3800, 18000, 9, (SELECT id FROM users WHERE user_code = 'U002'), (SELECT id FROM users WHERE user_code = 'U001'), 'Phạm Thu Hà', 'maintenance'),
  ('P301', 20, 2800000, 3800, 18000, 3, (SELECT id FROM users WHERE user_code = 'U002'), (SELECT id FROM users WHERE user_code = 'U001'), NULL, 'empty');

INSERT INTO amenities (name, default_price) VALUES
  ('Điều hòa', 150000),
  ('Nóng lạnh', 100000),
  ('Nội thất cơ bản', 200000);

INSERT INTO room_amenities (room_id, amenity_id, price)
SELECT r.id, a.id, a.default_price
FROM rooms r
JOIN amenities a ON (
  (r.room_code = 'P101' AND a.name IN ('Nóng lạnh', 'Điều hòa', 'Nội thất cơ bản')) OR
  (r.room_code = 'P102' AND a.name IN ('Điều hòa')) OR
  (r.room_code = 'P201' AND a.name IN ('Nội thất cơ bản')) OR
  (r.room_code = 'P202' AND a.name IN ('Điều hòa', 'Nóng lạnh', 'Nội thất cơ bản'))
);

INSERT INTO tenants (tenant_code, full_name, citizen_id, phone, emergency_contact, current_room_id, user_id) VALUES
  ('T001', 'Nguyễn Văn An', '001205001111', '0987000111', 'Trần Thị Bích', (SELECT id FROM rooms WHERE room_code = 'P101'), (SELECT id FROM users WHERE user_code = 'U003')),
  ('T002', 'Lê Minh Huy', '001202002222', '0912345678', 'Lê Văn Bình', (SELECT id FROM rooms WHERE room_code = 'P201'), NULL),
  ('T003', 'Phạm Thu Hà', '001204003333', '0903888111', 'Phạm Văn Nam', (SELECT id FROM rooms WHERE room_code = 'P202'), NULL);

INSERT INTO contracts (
  contract_code,
  room_id,
  tenant_id,
  start_date,
  end_date,
  deposit_amount,
  rent_price,
  status
) VALUES
  ('CT-2601', (SELECT id FROM rooms WHERE room_code = 'P101'), (SELECT id FROM tenants WHERE tenant_code = 'T001'), '2026-01-01', '2026-12-31', 2500000, 2500000, 'active'),
  ('CT-2508', (SELECT id FROM rooms WHERE room_code = 'P201'), (SELECT id FROM tenants WHERE tenant_code = 'T002'), '2025-06-15', '2026-06-15', 2000000, 2000000, 'active'),
  ('CT-2403', (SELECT id FROM rooms WHERE room_code = 'P301'), (SELECT id FROM tenants WHERE tenant_code = 'T003'), '2024-03-01', '2025-03-01', 2800000, 2800000, 'completed');

INSERT INTO invoices (
  invoice_code,
  contract_id,
  room_id,
  tenant_id,
  billing_period,
  rent_amount,
  utility_amount,
  total_amount,
  status,
  due_date,
  payment_date
) VALUES
  ('HD-0626-01',
    (SELECT id FROM contracts WHERE contract_code = 'CT-2601'),
    (SELECT id FROM rooms WHERE room_code = 'P101'),
    (SELECT id FROM tenants WHERE tenant_code = 'T001'),
    '2026-06',
    2500000,
    360000,
    2860000,
    'pending',
    '2026-06-10',
    NULL
  ),
  ('HD-0626-02',
    (SELECT id FROM contracts WHERE contract_code = 'CT-2508'),
    (SELECT id FROM rooms WHERE room_code = 'P201'),
    (SELECT id FROM tenants WHERE tenant_code = 'T002'),
    '2026-06',
    2000000,
    250000,
    2250000,
    'overdue',
    '2026-06-10',
    NULL
  );

INSERT INTO invoice_items (invoice_id, item_name, quantity, unit_price, amount)
SELECT i.id, 'Tiền thuê', 1, i.rent_amount, i.rent_amount
FROM invoices i;

INSERT INTO invoice_items (invoice_id, item_name, quantity, unit_price, amount)
SELECT i.id, 'Điện nước và dịch vụ', 1, i.utility_amount, i.utility_amount
FROM invoices i;

INSERT INTO payments (payment_code, invoice_id, amount, payment_date, method, note) VALUES
  ('PM-0626-01', (SELECT id FROM invoices WHERE invoice_code = 'HD-0626-01'), 2860000, '2026-06-05', 'cash', 'Thanh toán đủ tiền thuê tháng 06/2026');

UPDATE invoices
SET status = 'paid', payment_date = '2026-06-05'
WHERE invoice_code = 'HD-0626-01';

INSERT INTO price_suggestions (
  suggestion_code,
  room_id,
  area_m2,
  floor_number,
  max_occupants,
  furniture_level,
  suggested_price,
  low_price,
  high_price,
  confidence_percent,
  status
) VALUES
  ('AI-0001', (SELECT id FROM rooms WHERE room_code = 'P102'), 22, 2, 2, 'full', 3250000, 3050000, 3450000, 86, 'draft');

INSERT INTO price_suggestion_factors (suggestion_id, factor_name, factor_value)
SELECT id, 'Diện tích', '+11%' FROM price_suggestions WHERE suggestion_code = 'AI-0001';

INSERT INTO price_suggestion_factors (suggestion_id, factor_name, factor_value)
SELECT id, 'Tiện nghi', '+9%' FROM price_suggestions WHERE suggestion_code = 'AI-0001';

INSERT INTO price_suggestion_factors (suggestion_id, factor_name, factor_value)
SELECT id, 'Thị trường', '+5%' FROM price_suggestions WHERE suggestion_code = 'AI-0001';

INSERT INTO ai_price_training_samples (
  sample_code,
  area_m2,
  floor_number,
  max_occupants,
  market_area,
  furniture_level,
  has_air_conditioner,
  has_balcony,
  has_water_heater,
  amenity_count,
  observed_price,
  source
) VALUES
  ('TR-0001', 14, 1, 1, 'hanoi_student', 'basic', FALSE, FALSE, FALSE, 1, 1750000, 'market_seed'),
  ('TR-0002', 15, 2, 1, 'hanoi_student', 'basic', FALSE, FALSE, TRUE, 2, 1900000, 'market_seed'),
  ('TR-0003', 16, 2, 2, 'hanoi_student', 'basic', FALSE, FALSE, TRUE, 2, 2050000, 'market_seed'),
  ('TR-0004', 16, 4, 2, 'hanoi_student', 'basic', TRUE, FALSE, TRUE, 3, 2180000, 'market_seed'),
  ('TR-0005', 17, 1, 2, 'hanoi_student', 'basic', TRUE, FALSE, TRUE, 3, 2300000, 'market_seed'),
  ('TR-0006', 18, 2, 2, 'hanoi_student', 'basic', TRUE, FALSE, TRUE, 3, 2500000, 'contract_seed'),
  ('TR-0007', 18, 3, 2, 'hanoi_student', 'full', TRUE, FALSE, TRUE, 4, 2650000, 'market_seed'),
  ('TR-0008', 19, 2, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 2850000, 'market_seed'),
  ('TR-0009', 20, 1, 2, 'hanoi_student', 'basic', TRUE, TRUE, TRUE, 4, 2800000, 'contract_seed'),
  ('TR-0010', 20, 3, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3050000, 'market_seed'),
  ('TR-0011', 21, 2, 2, 'hanoi_student', 'full', TRUE, FALSE, TRUE, 4, 3000000, 'market_seed'),
  ('TR-0012', 22, 2, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3250000, 'ai_seed'),
  ('TR-0013', 22, 4, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3150000, 'market_seed'),
  ('TR-0014', 23, 1, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3450000, 'market_seed'),
  ('TR-0015', 24, 2, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 6, 3600000, 'market_seed'),
  ('TR-0016', 25, 2, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3600000, 'contract_seed'),
  ('TR-0017', 25, 3, 3, 'hanoi_student', 'premium', TRUE, TRUE, TRUE, 6, 3950000, 'market_seed'),
  ('TR-0018', 26, 1, 3, 'hanoi_student', 'premium', TRUE, TRUE, TRUE, 6, 4200000, 'market_seed'),
  ('TR-0019', 28, 2, 4, 'hanoi_student', 'premium', TRUE, TRUE, TRUE, 7, 4550000, 'market_seed'),
  ('TR-0020', 30, 3, 4, 'hanoi_student', 'premium', TRUE, TRUE, TRUE, 7, 4850000, 'market_seed'),
  ('TR-0021', 18, 5, 2, 'hanoi_student', 'basic', TRUE, FALSE, TRUE, 3, 2220000, 'market_seed'),
  ('TR-0022', 21, 5, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 2920000, 'market_seed'),
  ('TR-0023', 24, 5, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3350000, 'market_seed'),
  ('TR-0024', 27, 4, 3, 'hanoi_student', 'premium', TRUE, TRUE, TRUE, 6, 4300000, 'market_seed'),
  ('TR-0025', 15, 1, 1, 'hanoi_student', 'basic', FALSE, FALSE, FALSE, 1, 1500000, 'web_hn_tongkhobds_2025'),
  ('TR-0026', 15, 2, 1, 'hanoi_student', 'basic', FALSE, FALSE, TRUE, 2, 1600000, 'web_hn_lozido_2025'),
  ('TR-0027', 15, 1, 2, 'hanoi_suburban', 'basic', FALSE, FALSE, FALSE, 1, 1200000, 'web_hn_hoalac_2025'),
  ('TR-0028', 16, 1, 2, 'hanoi_suburban', 'basic', FALSE, FALSE, TRUE, 2, 1400000, 'web_hn_hoalac_2025'),
  ('TR-0029', 18, 2, 3, 'hanoi_suburban', 'basic', FALSE, FALSE, TRUE, 2, 1700000, 'web_hn_hoalac_2025'),
  ('TR-0030', 15, 3, 1, 'hanoi_student', 'basic', FALSE, FALSE, FALSE, 1, 1200000, 'web_hn_studentjob_2026'),
  ('TR-0031', 25, 2, 3, 'hanoi_student', 'basic', FALSE, FALSE, TRUE, 2, 2800000, 'web_hn_studentjob_2026'),
  ('TR-0032', 35, 4, 3, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 4950000, 'web_hn_studentjob_2026'),
  ('TR-0033', 20, 3, 2, 'hanoi_student', 'basic', FALSE, FALSE, TRUE, 2, 3400000, 'web_hn_phongtro_2026'),
  ('TR-0034', 13, 1, 1, 'hanoi_student', 'basic', FALSE, FALSE, FALSE, 1, 1600000, 'web_hn_phongtro_2026'),
  ('TR-0035', 17, 2, 2, 'hanoi_student', 'basic', TRUE, FALSE, TRUE, 3, 2200000, 'web_hn_phongtro_2026'),
  ('TR-0036', 18, 2, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 4, 2900000, 'web_hn_phongtro_2026'),
  ('TR-0037', 20, 2, 2, 'hanoi_central', 'full', TRUE, FALSE, TRUE, 4, 5000000, 'web_hn_dantri_2025'),
  ('TR-0038', 25, 2, 3, 'hanoi_central', 'full', TRUE, TRUE, TRUE, 5, 5500000, 'web_hn_dantri_2025'),
  ('TR-0039', 25, 4, 3, 'hanoi_central', 'full', TRUE, TRUE, TRUE, 5, 4700000, 'web_hn_tctd_2025'),
  ('TR-0040', 20, 3, 2, 'hanoi_central', 'basic', TRUE, FALSE, TRUE, 3, 3200000, 'web_hn_meeyland_2026'),
  ('TR-0041', 20, 3, 2, 'hanoi_central', 'basic', TRUE, FALSE, TRUE, 3, 3400000, 'web_hn_baonghean_2025'),
  ('TR-0042', 25, 3, 3, 'hanoi_central', 'basic', TRUE, FALSE, TRUE, 3, 3400000, 'web_hn_baonghean_2025'),
  ('TR-0043', 25, 4, 3, 'hanoi_central', 'full', TRUE, FALSE, TRUE, 4, 5200000, 'web_hn_thuviennhadat_2025'),
  ('TR-0044', 35, 5, 4, 'hanoi_central', 'full', TRUE, TRUE, TRUE, 5, 6000000, 'web_hn_thuviennhadat_2025'),
  ('TR-0045', 33, 3, 4, 'hanoi_central', 'full', TRUE, FALSE, TRUE, 5, 6500000, 'web_hn_reddit_mogi_2021'),
  ('TR-0046', 20, 2, 2, 'hcm_central', 'basic', TRUE, FALSE, TRUE, 3, 4000000, 'web_hcm_bdsgroup_2026'),
  ('TR-0047', 20, 3, 2, 'hcm_outer', 'basic', FALSE, FALSE, TRUE, 2, 2800000, 'web_hcm_phongtro_2026'),
  ('TR-0048', 15, 2, 1, 'hcm_outer', 'basic', FALSE, FALSE, TRUE, 2, 2500000, 'web_hcm_phongtro_2026'),
  ('TR-0049', 18, 3, 2, 'hcm_central', 'basic', TRUE, FALSE, TRUE, 3, 4200000, 'web_hcm_phongtro_2026'),
  ('TR-0050', 20, 2, 2, 'hcm_central', 'basic', FALSE, TRUE, TRUE, 3, 2500000, 'web_hcm_batdongsan_2026'),
  ('TR-0051', 18, 2, 2, 'hcm_central', 'basic', FALSE, TRUE, TRUE, 3, 2500000, 'web_hcm_batdongsan_2026'),
  ('TR-0052', 20, 2, 2, 'hcm_central', 'full', TRUE, FALSE, TRUE, 4, 4200000, 'web_hcm_phongtro123_2026'),
  ('TR-0053', 12, 2, 1, 'hcm_central', 'basic', FALSE, FALSE, TRUE, 2, 2600000, 'web_hcm_phongtro123_2026'),
  ('TR-0054', 15, 2, 1, 'hcm_central', 'basic', TRUE, FALSE, TRUE, 3, 2900000, 'web_hcm_phongtro123_2026'),
  ('TR-0055', 20, 4, 2, 'hcm_central', 'basic', FALSE, FALSE, TRUE, 2, 3000000, 'web_hcm_phongtro_2026'),
  ('TR-0056', 30, 3, 3, 'hcm_central', 'full', TRUE, TRUE, TRUE, 5, 4800000, 'web_hcm_phongtro_2026'),
  ('TR-0057', 20, 2, 2, 'hcm_outer', 'basic', TRUE, FALSE, TRUE, 3, 3400000, 'web_hcm_tanphu_2026'),
  ('TR-0058', 25, 2, 3, 'hcm_outer', 'basic', FALSE, TRUE, TRUE, 3, 2700000, 'web_hcm_tanphu_2026'),
  ('TR-0059', 20, 2, 2, 'hcm_outer', 'basic', TRUE, FALSE, TRUE, 3, 3700000, 'web_hcm_nhatot_2026'),
  ('TR-0060', 13, 1, 1, 'hcm_outer', 'basic', FALSE, FALSE, FALSE, 1, 1400000, 'web_hcm_nhatot_2026'),
  ('TR-0061', 16, 2, 2, 'hcm_outer', 'full', TRUE, FALSE, TRUE, 4, 2600000, 'web_hcm_nhatot_2026'),
  ('TR-0062', 20, 2, 2, 'hcm_outer', 'full', TRUE, FALSE, TRUE, 3, 2000000, 'web_hcm_nhatot_2026'),
  ('TR-0063', 10, 2, 1, 'hcm_outer', 'basic', TRUE, FALSE, FALSE, 2, 2300000, 'web_hcm_bds123_2026'),
  ('TR-0064', 20, 2, 2, 'hcm_outer', 'basic', FALSE, FALSE, TRUE, 2, 2300000, 'web_hcm_bds123_2026'),
  ('TR-0065', 20, 2, 3, 'hcm_outer', 'basic', FALSE, FALSE, TRUE, 2, 1500000, 'web_hcm_mogi_q12_ref'),
  ('TR-0066', 20, 2, 3, 'hcm_outer', 'basic', FALSE, FALSE, TRUE, 2, 2500000, 'web_hcm_mogi_q12_ref'),
  ('TR-0067', 25, 3, 3, 'hcm_outer', 'full', TRUE, FALSE, TRUE, 4, 2600000, 'web_hcm_mogi_q12_ref'),
  ('TR-0068', 40, 3, 4, 'hcm_outer', 'full', TRUE, FALSE, TRUE, 4, 4000000, 'web_hcm_mogi_q12_ref'),
  ('TR-0069', 20, 2, 2, 'hcm_central', 'full', TRUE, FALSE, TRUE, 4, 3000000, 'web_hcm_reddit_binhthanh'),
  ('TR-0070', 20, 3, 2, 'hcm_central', 'basic', FALSE, FALSE, TRUE, 2, 3000000, 'web_hcm_reddit_q10'),
  ('TR-0071', 30, 3, 3, 'hcm_central', 'basic', FALSE, FALSE, TRUE, 2, 4000000, 'web_hcm_reddit_q10'),
  ('TR-0072', 18, 3, 2, 'hcm_central', 'full', TRUE, FALSE, TRUE, 4, 3800000, 'web_hcm_reddit_q1_ref'),
  ('TR-0073', 25, 2, 3, 'hcm_central', 'full', TRUE, TRUE, TRUE, 5, 5000000, 'web_hcm_reddit_q1_ref'),
  ('TR-0074', 15, 2, 2, 'hcm_central', 'basic', FALSE, FALSE, TRUE, 2, 1600000, 'web_hcm_reddit_q2_ref'),
  ('TR-0075', 30, 3, 3, 'hcm_central', 'full', TRUE, TRUE, TRUE, 5, 4800000, 'web_hcm_reddit_q2_ref'),
  ('TR-0076', 18, 2, 2, 'hanoi_student', 'full', TRUE, FALSE, TRUE, 4, 3600000, 'web_hn_alonhatro_2026'),
  ('TR-0077', 22, 3, 2, 'hanoi_student', 'full', TRUE, TRUE, TRUE, 5, 3900000, 'web_hn_alonhatro_2026'),
  ('TR-0078', 20, 2, 2, 'hanoi_central', 'full', TRUE, TRUE, TRUE, 5, 5100000, 'web_hn_dantri_2025'),
  ('TR-0079', 25, 3, 3, 'hanoi_central', 'full', TRUE, TRUE, TRUE, 5, 5350000, 'web_hn_dantri_2025'),
  ('TR-0080', 18, 2, 2, 'hcm_outer', 'basic', TRUE, FALSE, TRUE, 3, 3200000, 'web_hcm_phongtro123_2026');

INSERT INTO system_settings (setting_key, setting_value, description) VALUES
  ('default_electric_price', '3800', 'Đơn giá điện mặc định theo kWh'),
  ('default_water_price', '18000', 'Đơn giá nước mặc định theo m3'),
  ('default_service_fee', '150000', 'Phí dịch vụ mặc định theo phòng'),
  ('ai_confidence_threshold', '80', 'Ngưỡng tin cậy tối thiểu của AI');
