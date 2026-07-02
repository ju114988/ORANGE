# orange Backend API

Backend cho phần mềm quản lý phòng trọ orange. Server dùng Node.js và lưu dữ liệu thật trong MySQL.

## Cấu hình MySQL

Tạo file `.env` từ mẫu:

```powershell
cd D:\rental_ai_backend
copy .env.example .env
```

Mở `.env` và sửa mật khẩu MySQL:

```text
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=mat_khau_mysql_cua_ban
DB_NAME=orange_rental
```

## Tạo database và dữ liệu mẫu

```powershell
cd D:\rental_ai_backend
D:\js\npm.cmd run db:init
```

## Chạy server

```powershell
cd D:\rental_ai_backend
D:\js\npm.cmd start
```

Mặc định API chạy tại:

```text
http://localhost:4000
```

## Tài khoản demo

```json
{
  "username": "chutro01",
  "password": "12345678"
}
```

## Nhóm API chính

- `POST /api/auth/login`
- `GET /api/rooms`
- `POST /api/rooms`
- `PUT /api/rooms/{code}`
- `DELETE /api/rooms/{code}`
- `GET /api/tenants`
- `POST /api/tenants`
- `GET /api/contracts`
- `GET /api/contracts/history`
- `POST /api/contracts`
- `PUT /api/contracts/{code}/renew`
- `PUT /api/contracts/{code}/terminate`
- `GET /api/invoices`
- `POST /api/invoices`
- `PUT /api/invoices/{code}/confirm-payment`
- `GET /api/accounts`
- `POST /api/accounts`
- `DELETE /api/accounts/{id}`
- `PUT /api/accounts/{id}/permissions`
- `POST /api/price-suggestions`
- `GET /api/reports/revenue`

## Ví dụ tạo hóa đơn

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:4000/api/invoices -ContentType "application/json" -Body '{"roomCode":"P101","period":"2026-06","rent":2500000,"utilities":500000}'
```

## Ghi chú

Mật khẩu demo trong seed đang dùng dạng `$demo$12345678` để phục vụ đồ án. Khi triển khai thật cần đổi sang bcrypt/argon2.
