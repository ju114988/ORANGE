from pathlib import Path
import shutil

from docx import Document

from build_bao_cao_orange import add_body, add_bullets, add_callout, add_code_block, add_heading, add_table


SRC = Path(r"C:\Users\HUY\Downloads\CHUYENDE1.docx")
OUT = Path(r"D:\ORANGE\CHUYENDE1_BO_SUNG_ORANGE.docx")
REF_DIR = Path(r"D:\ORANGE\TAI_LIEU_THAM_KHAO")


def set_paragraph_text(paragraph, text):
    style = paragraph.style
    paragraph.clear()
    paragraph.style = style
    paragraph.add_run(text)


def update_paragraphs(doc):
    replacements_exact = {
        "3.1. ASP.NET Core Web API": "3.1. Node.js HTTP API",
        "3.2. Entity Framework Core": "3.2. mysql2 và lớp truy cập MySQL",
        "3.5. JWT và phân quyền": "3.5. Token phiên và phân quyền chức năng",
    }

    for p in doc.paragraphs:
        text = p.text.strip()
        if text in replacements_exact:
            set_paragraph_text(p, replacements_exact[text])
            continue

        if text.startswith("Giải pháp đề xuất sử dụng ASP.NET Core"):
            set_paragraph_text(
                p,
                "Phiên bản triển khai thực tế của ORANGE sử dụng Node.js cho backend API, mysql2 để kết nối MySQL, HTML/CSS/JavaScript thuần cho frontend và mô-đun AI hồi quy tuyến tính Ridge được cài đặt trực tiếp trong backend. Cơ sở dữ liệu triển khai bằng MySQL với tên orange_rental.",
            )
        elif text.startswith("ASP.NET Core là nền tảng"):
            set_paragraph_text(
                p,
                "Node.js là môi trường chạy JavaScript phía server, phù hợp để xây dựng API nhẹ, dễ triển khai và dễ chạy demo trên máy local. Trong dự án ORANGE, backend dùng HTTP server trong file server.js để cung cấp các endpoint REST cho frontend.",
            )
        elif text.startswith("Trong đề tài, ASP.NET Core phù hợp"):
            set_paragraph_text(
                p,
                "Backend ORANGE xử lý đăng nhập, phân quyền, quản lý phòng, người thuê, hợp đồng, hóa đơn, thanh toán, báo cáo và AI gợi ý giá. Các API được tổ chức theo tài nguyên như rooms, tenants, contracts, invoices, accounts và ai.",
            )
        elif text.startswith("Entity Framework Core là ORM"):
            set_paragraph_text(
                p,
                "Thay vì dùng ORM, phiên bản hiện tại sử dụng thư viện mysql2/promise để truy vấn MySQL trực tiếp. Lớp mysql-store.js đóng vai trò tầng truy cập dữ liệu và gom các nghiệp vụ chính trong một module backend.",
            )
        elif text.startswith("Đối với hệ thống quản lý phòng trọ, EF Core"):
            set_paragraph_text(
                p,
                "Cách triển khai này giúp đồ án dễ kiểm soát câu lệnh SQL, transaction và dữ liệu trả về cho frontend. Các bảng như rooms, tenants, contracts, invoices, payments và ai_price_models được ánh xạ thủ công thành object API.",
            )
        elif text.startswith("SQL Server là lựa chọn tự nhiên"):
            set_paragraph_text(
                p,
                "Trong bản ORANGE đang chạy, MySQL là hệ quản trị cơ sở dữ liệu chính. MySQL lưu toàn bộ dữ liệu vận hành, dữ liệu mẫu, dữ liệu huấn luyện AI và model AI đã train.",
            )
        elif text.startswith("JWT cho phép backend phát hành token"):
            set_paragraph_text(
                p,
                "Phiên bản demo dùng token phiên do backend sinh ra sau khi đăng nhập. Token được gửi kèm khi frontend gọi API cần xác thực. Khi nâng cấp production, cơ chế này có thể thay bằng JWT hoặc session có thời hạn và refresh token.",
            )
        elif text.startswith("Mô-đun AI có thể triển khai bằng ML.NET"):
            set_paragraph_text(
                p,
                "Mô-đun AI hiện tại được cài đặt bằng JavaScript trong backend Node.js. Thuật toán sử dụng Ridge Linear Regression, huấn luyện từ bảng ai_price_training_samples và lưu model active vào ai_price_models.",
            )
        elif text.startswith("Cài đặt môi trường .NET SDK"):
            set_paragraph_text(p, "Cài đặt MySQL, Node.js hoặc sử dụng bộ Node đi kèm trong D:\\js.")
        elif text.startswith("Cấu hình chuỗi kết nối"):
            set_paragraph_text(p, "Cấu hình thông tin MySQL trong file D:\\ORANGE\\rental_ai_backend\\.env.")
        elif text.startswith("Chạy migration"):
            set_paragraph_text(p, "Chạy D:\\js\\npm.cmd run db:init để tạo database orange_rental và nạp seed mẫu.")
        elif text.startswith("Khởi động backend ASP.NET Core"):
            set_paragraph_text(p, "Khởi động backend bằng D:\\js\\npm.cmd start trong thư mục rental_ai_backend.")
        elif text.startswith("Khởi động frontend"):
            set_paragraph_text(p, "Mở http://localhost:4000/ để dùng frontend được backend serve trực tiếp.")
        elif text.startswith("Cấu hình mô-đun AI"):
            set_paragraph_text(p, "Bấm Huấn luyện AI trong giao diện hoặc chạy DEMO\\03_HUAN_LUYEN_AI.cmd để tạo model gợi ý giá.")
        elif text == "Microsoft Learn, ASP.NET Core documentation.":
            set_paragraph_text(p, "Node.js Documentation, HTTP server and runtime APIs.")
        elif text == "Microsoft Learn, Entity Framework Core documentation.":
            set_paragraph_text(p, "mysql2 Documentation, Node.js MySQL client.")
        elif text == "Microsoft Learn, ML.NET documentation.":
            set_paragraph_text(p, "MySQL 8.0 Reference Manual.")
        elif text == "Tài liệu học phần Công nghệ .NET.":
            set_paragraph_text(p, "Tài liệu JavaScript, Node.js và cơ sở dữ liệu MySQL.")


def fill_table(table, rows):
    max_rows = len(table.rows)
    max_cols = len(table.columns)
    for r in range(max_rows):
        for c in range(max_cols):
            table.cell(r, c).text = ""
    for r, row in enumerate(rows[:max_rows]):
        for c, value in enumerate(row[:max_cols]):
            table.cell(r, c).text = str(value)


def update_tables(doc):
    # Table indexes are based on CHUYENDE1.docx structure.
    fill_table(doc.tables[11], [
        ("Lớp", "Thành phần", "Trách nhiệm"),
        ("Presentation", "HTML/CSS/JavaScript frontend", "Hiển thị giao diện, form nhập liệu, bảng dữ liệu và module theo quyền."),
        ("Backend/API", "Node.js server.js", "Nhận request, xử lý nghiệp vụ, trả JSON cho frontend."),
        ("Data Access", "mysql-store.js + mysql2", "Truy vấn MySQL, transaction, ánh xạ dữ liệu API."),
        ("Database", "MySQL orange_rental", "Lưu phòng, người thuê, hợp đồng, hóa đơn, thanh toán, phân quyền và AI."),
        ("AI", "Ridge Linear Regression", "Huấn luyện model, dự đoán giá thuê, trả yếu tố ảnh hưởng."),
        ("Demo", "CMD scripts + mẫu in HTML", "Chạy phần mềm, nạp dữ liệu, train AI, import mẫu hóa đơn/hợp đồng."),
    ])

    fill_table(doc.tables[12], [
        ("Bảng", "Ý nghĩa"),
        ("roles", "Lưu vai trò: nhân viên hệ thống, chủ trọ, người thuê."),
        ("permissions", "Lưu quyền theo module/chức năng."),
        ("role_permissions", "Liên kết quyền mặc định theo vai trò."),
        ("users", "Lưu tài khoản đăng nhập, thông tin cá nhân, vai trò và trạng thái."),
        ("user_permissions", "Lưu quyền riêng của từng tài khoản khi phân chức năng."),
        ("rooms", "Lưu phòng, diện tích, giá thuê, giá điện nước, trạng thái, người thuê."),
        ("amenities / room_amenities", "Lưu tiện nghi hợp lệ và tiện nghi gắn với từng phòng."),
        ("tenants", "Lưu người thuê và liên hệ khẩn cấp."),
        ("contracts", "Lưu hợp đồng thuê phòng, tiền cọc, giá thuê, thời hạn."),
        ("invoices / invoice_items", "Lưu hóa đơn và các khoản phải thu."),
        ("payments", "Lưu lịch sử thanh toán hóa đơn."),
        ("ai_price_training_samples / ai_price_models", "Lưu dữ liệu huấn luyện và model AI gợi ý giá."),
    ])

    fill_table(doc.tables[13], [
        ("Bảng", "Trường dữ liệu chính", "Ràng buộc"),
        ("rooms", "id, room_code, area_m2, rent_price, electric_price, water_price, tenant_name, status", "room_code unique; status enum."),
        ("tenants", "tenant_code, full_name, citizen_id, phone, emergency_contact, current_room_id", "tenant_code unique; current_room_id FK."),
        ("contracts", "contract_code, room_id, tenant_id, start_date, end_date, deposit_amount, rent_price, status", "FK room_id, tenant_id; status enum."),
        ("invoices", "invoice_code, contract_id, room_id, tenant_id, billing_period, rent_amount, utility_amount, total_amount, status", "invoice_code unique; FK contract/room/tenant."),
        ("payments", "payment_code, invoice_id, amount, payment_date, method, note", "FK invoice_id; amount >= 0."),
        ("ai_price_models", "model_code, algorithm, weights_json, feature_means_json, training_rows, mae, rmse, r2", "model_code unique; is_active index."),
    ])

    fill_table(doc.tables[14], [
        ("Method", "Endpoint", "Mục đích"),
        ("POST", "/api/auth/login", "Đăng nhập và trả token phiên."),
        ("GET", "/api/rooms", "Lấy danh sách phòng."),
        ("POST", "/api/rooms", "Tạo phòng mới."),
        ("PUT", "/api/rooms/{code}", "Cập nhật phòng, gồm trạng thái và tiện nghi."),
        ("DELETE", "/api/rooms/{code}", "Xóa phòng."),
        ("GET/POST", "/api/tenants", "Lấy danh sách hoặc tạo người thuê."),
        ("GET/POST", "/api/contracts", "Lấy danh sách hoặc tạo hợp đồng."),
        ("PUT", "/api/contracts/{code}/renew", "Gia hạn hợp đồng."),
        ("PUT", "/api/contracts/{code}/terminate", "Kết thúc hợp đồng."),
        ("GET/POST", "/api/invoices", "Lấy danh sách hoặc lập hóa đơn."),
        ("PUT", "/api/invoices/{code}/confirm-payment", "Xác nhận thanh toán."),
        ("POST", "/api/ai/price-model/train", "Huấn luyện model AI gợi ý giá."),
    ])

    fill_table(doc.tables[18], [
        ("Tiêu chí", "Lựa chọn", "Lý do"),
        ("Backend", "Node.js HTTP server", "Nhẹ, dễ demo, chạy được bằng script CMD."),
        ("Database client", "mysql2/promise", "Kết nối MySQL trực tiếp, hỗ trợ async/await."),
        ("Database", "MySQL", "Phù hợp dữ liệu quan hệ, dễ cài trên máy demo."),
        ("Frontend", "HTML/CSS/JavaScript thuần", "Dễ mở rộng nhanh, không cần build pipeline."),
        ("AI", "Ridge Linear Regression trong JavaScript", "Có train/predict thật, lưu model trong MySQL."),
        ("Triển khai", "Localhost + D:\\ORANGE", "Thuận tiện nộp đồ án, chạy demo và kiểm tra nhanh."),
    ])

    fill_table(doc.tables[19], [
        ("Mã phòng", "Diện tích", "Tiện nghi", "Trạng thái", "Giá hiện tại"),
        ("P101", "18 m2", "Điều hòa, Nóng lạnh, Nội thất cơ bản", "Đang thuê", "2.500.000đ"),
        ("P102", "22 m2", "Điều hòa", "Trống", "3.100.000đ"),
        ("P201", "16 m2", "Nội thất cơ bản", "Đang thuê", "2.000.000đ"),
        ("P202", "25 m2", "Điều hòa, Nóng lạnh, Nội thất cơ bản", "Bảo trì", "3.600.000đ"),
        ("P301", "20 m2", "Chưa gán tiện nghi", "Trống", "2.800.000đ"),
    ])

    fill_table(doc.tables[20], [
        ("Mã", "Tên kiểm thử", "Dữ liệu/Thao tác", "Kết quả mong đợi"),
        ("TC01", "Đăng nhập đúng thông tin", "chutro01 / 12345678", "Vào hệ thống, hiện module theo quyền."),
        ("TC02", "Đăng nhập sai mật khẩu", "Nhập mật khẩu sai", "Báo lỗi và không cấp token."),
        ("TC03", "Cập nhật trạng thái phòng", "Đổi P301 sang Bảo trì rồi lưu", "Trạng thái lưu xuống MySQL."),
        ("TC04", "Tạo hợp đồng", "Chọn phòng trống và người thuê", "Hợp đồng được tạo, phòng chuyển đang thuê."),
        ("TC05", "Lập hóa đơn", "Chọn hợp đồng và kỳ hóa đơn", "Hóa đơn xuất hiện trong lịch sử."),
        ("TC06", "Xác nhận thanh toán", "Bấm xác nhận thanh toán", "Có ngày thanh toán và nút in hóa đơn."),
        ("TC07", "Import mẫu in", "Chọn mau_hop_dong.html hoặc mau_hoa_don.html", "Mẫu được dùng khi in."),
        ("TC08", "Huấn luyện AI", "Bấm Huấn luyện AI", "Model active được tạo với 80 mẫu."),
        ("TC09", "Gợi ý giá thuê", "Nhập diện tích, khu vực, nội thất", "Trả giá đề xuất từ trained_model."),
        ("TC10", "Lưu phân chức năng", "Chọn tài khoản và tích quyền", "Module không có quyền bị ẩn khi đăng nhập."),
    ])


def append_actual_project_sections(doc):
    doc.add_page_break()
    add_heading(doc, "PHẦN BỔ SUNG THEO DỰ ÁN ORANGE ĐÃ TRIỂN KHAI", 1)
    add_body(doc, "Phần này bổ sung các nội dung còn thiếu so với sản phẩm ORANGE hiện đang chạy trong thư mục D:\\ORANGE. Mục tiêu là làm cho báo cáo khớp với phần mềm thực tế thay vì chỉ dừng ở thiết kế dự kiến.")

    add_heading(doc, "Bổ sung A. Cấu trúc triển khai thực tế", 2)
    add_code_block(doc, r"""D:\ORANGE
├─ rental_ai_frontend: index.html, styles.css, app.js
├─ rental_ai_backend: server.js, config.js, package.json
│  └─ database: schema.mysql.sql, seed.mysql.sql, init-database.js, mysql-store.js
├─ MAU_IN: mau_hop_dong.html, mau_hoa_don.html
└─ DEMO: script chạy phần mềm, nạp dữ liệu, huấn luyện AI, kiểm tra demo""")

    add_heading(doc, "Bổ sung B. Module đã hoàn thiện trong giao diện", 2)
    rows = [
        ("Quản lý phòng", "Thêm/sửa/xóa phòng, cập nhật trạng thái Trống/Đang thuê/Bảo trì, chỉnh giá và tiện nghi."),
        ("Quản lý người thuê", "Lưu thông tin người thuê và phòng đang thuê."),
        ("Tạo hợp đồng", "Tạo hợp đồng từ phòng và người thuê, ghi nhận ngày bắt đầu/kết thúc và tiền cọc."),
        ("Gia hạn/kết thúc hợp đồng", "Hiển thị danh sách hợp đồng, xem chi tiết bằng double click, gia hạn hoặc kết thúc."),
        ("Lập hóa đơn", "Tạo hóa đơn theo kỳ, hợp đồng, điện nước và dịch vụ."),
        ("Ghi nhận thanh toán", "Hiển thị hóa đơn và tình trạng, xác nhận thanh toán."),
        ("Báo cáo doanh thu", "Tổng hợp hóa đơn và xuất CSV."),
        ("Gợi ý giá thuê AI", "Huấn luyện model, chọn khu vực thị trường, nhận giá đề xuất."),
        ("Cài đặt hệ thống", "Tạo tài khoản, hiển thị danh sách tài khoản và phân chức năng."),
    ]
    add_table(doc, ["Module", "Nội dung đã triển khai"], rows, [4.2, 12.0])

    add_heading(doc, "Bổ sung C. Dữ liệu AI và kết quả huấn luyện", 2)
    add_body(doc, "Dữ liệu huấn luyện AI hiện có 80 mẫu trong bảng ai_price_training_samples. Mẫu dữ liệu gồm diện tích, tầng, số người tối đa, khu vực thị trường, mức nội thất, điều hòa, nóng lạnh, số tiện nghi và giá quan sát. Model active được lưu trong bảng ai_price_models.")
    add_table(doc, ["Chỉ số", "Giá trị trong demo"], [
        ("Số mẫu huấn luyện", "80"),
        ("Thuật toán", "ridge_linear_regression"),
        ("Khu vực thị trường", "hanoi_student, hanoi_central, hanoi_suburban, hcm_central, hcm_outer"),
        ("Nguồn dự đoán", "trained_model sau khi bấm Huấn luyện AI"),
        ("File nguồn dữ liệu", r"D:\ORANGE\DEMO\AI_NGUON_DU_LIEU_WEB.txt"),
    ], [5.2, 11.0])

    add_heading(doc, "Bổ sung D. Mẫu in hợp đồng và hóa đơn", 2)
    add_body(doc, "ORANGE hỗ trợ import mẫu in dạng HTML cho hợp đồng và hóa đơn. Người dùng có thể chỉnh file mẫu, import vào giao diện, sau đó in chứng từ đã được trộn dữ liệu từ hệ thống.")
    add_bullets(doc, [
        r"Mẫu hợp đồng: D:\ORANGE\MAU_IN\mau_hop_dong.html",
        r"Mẫu hóa đơn: D:\ORANGE\MAU_IN\mau_hoa_don.html",
        "Hóa đơn chỉ được in sau khi đã xác nhận thanh toán.",
        "Các biến mẫu gồm {{CONTRACT_CODE}}, {{ROOM_CODE}}, {{TENANT_NAME}}, {{INVOICE_CODE}}, {{TOTAL_AMOUNT}}.",
    ])

    add_heading(doc, "Bổ sung E. Hướng dẫn chạy demo", 2)
    add_bullets(doc, [
        r"Bấm D:\ORANGE\ORANGE_PHAN_MEM.cmd để chạy phần mềm.",
        "Mở web tại http://localhost:4000/.",
        r"Nạp dữ liệu mẫu bằng D:\ORANGE\DEMO\02_NAP_DU_LIEU_MAU.cmd.",
        r"Huấn luyện AI bằng D:\ORANGE\DEMO\03_HUAN_LUYEN_AI.cmd.",
        r"Kiểm tra nhanh backend, database, đăng nhập và AI bằng D:\ORANGE\DEMO\04_KIEM_TRA_DEMO.cmd.",
    ])

    add_callout(doc, "Lưu ý khi nộp báo cáo", "Các phần trong báo cáo cũ nhắc đến ASP.NET Core, Entity Framework Core hoặc SQL Server đã được hiệu chỉnh ở các mục chính để khớp với bản triển khai thực tế Node.js + MySQL của ORANGE.")


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    REF_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC, REF_DIR / "CHUYENDE1.docx")
    doc = Document(SRC)
    update_paragraphs(doc)
    update_tables(doc)
    append_actual_project_sections(doc)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
