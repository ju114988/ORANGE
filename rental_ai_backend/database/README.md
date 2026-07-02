# MySQL Database cho orange

Thư mục này chứa script tạo cơ sở dữ liệu MySQL cho phần mềm quản lý phòng trọ orange.

## File

- `schema.mysql.sql`: tạo database, bảng, khóa chính, khóa ngoại, index và constraint.
- `seed.mysql.sql`: thêm dữ liệu mẫu để demo.

## Cách chạy bằng Node script

```powershell
cd D:\rental_ai_backend
D:\js\npm.cmd run db:init
```

Sau khi chạy, database được tạo tên:

```sql
orange_rental
```

## Kiểm tra nhanh

```sql
USE orange_rental;

SELECT * FROM users;
SELECT * FROM rooms;
SELECT * FROM contracts;
SELECT * FROM invoices;
SELECT * FROM payments;
```

## Các nhóm bảng chính

- Phân quyền:
  - `roles`
  - `permissions`
  - `role_permissions`
  - `users`
  - `user_permissions`

- Quản lý phòng:
  - `rooms`
  - `amenities`
  - `room_amenities`

- Người thuê và hợp đồng:
  - `tenants`
  - `contracts`

- Hóa đơn và thanh toán:
  - `invoices`
  - `invoice_items`
  - `payments`

- AI gợi ý giá:
  - `price_suggestions`
  - `price_suggestion_factors`
  - `ai_price_training_samples`
  - `ai_price_models`

- Cấu hình:
  - `system_settings`

## Tài khoản seed mẫu

| Tên đăng nhập | Vai trò | Mật khẩu demo |
| --- | --- | --- |
| `nhanvien01` | Nhân viên hệ thống | `12345678` |
| `chutro01` | Chủ trọ | `12345678` |
| `nguoithue01` | Người thuê | `12345678` |

Trong seed, mật khẩu chỉ là giá trị demo dạng `$demo$12345678`. Khi làm thật cần hash bằng bcrypt/argon2 trong backend.
