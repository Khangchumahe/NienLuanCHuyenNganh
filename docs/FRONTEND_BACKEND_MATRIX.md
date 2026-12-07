# Ma trận chức năng backend → React (UI.3a)
Nguồn: app.py và các module đăng ký route ở commit e38d4b6073ae3aef39776cbd977c266519edef25. Flask là nguồn sự thật. React chỉ cung cấp chức năng có contract thật; route chưa triển khai dẫn sang trang Flask hiện có (localhost 5000), không giả lập nghiệp vụ. Link không cấp quyền; Flask kiểm tra session/role/CSRF.

| Nhóm | Contract thực tế | React hiện tại | Giai đoạn |
|---|---|---|---|
| Catalog | GET /api/products, /api/categories, /api/products/:id | Tích hợp | UI.2 |
| Stylist | POST /api/ai/chat | Tích hợp; rules/Gemini tùy backend | UI.1 |
| Auth | POST register/login/logout, GET me dưới /api/auth | Đã viết; phải kiểm thử lại đúng commit | UI.3 |
| Giỏ và checkout | POST /api/orders/checkout, /api/customer/checkout | Link cửa hàng Flask; giỏ React chưa tích hợp; không có cart API riêng | UI.4–5 |
| Thanh toán | GET /api/payment/test-cards; POST process-card, simulate-callback; webhook ZaloPay phía server | Chưa nối React; chỉ mô phỏng theo cấu hình | UI.5 |
| Hồ sơ | PATCH /api/customer/profile | Đọc auth/me; cập nhật tại Flask /customer | UI.6 |
| Đơn cá nhân | GET /api/customer/orders, /:id; POST /:id/cancel | /customer; kiểm tra ownership server | UI.6 |
| Yêu thích | GET /api/customer/favorites; PUT/DELETE /:product_id | /customer hoặc /products/:id | UI.6 |
| Đánh giá | GET /api/products/:id/reviews, GET /api/products/social-summary, PUT/DELETE /api/products/:id/review | /products/:id | UI.6 |
| Admin | GET /api/admin/dashboard/summary, stats, llm-usage; POST rag/reindex | /admin/dashboard (ADMIN) | UI.7a |
| Quản lý sản phẩm | GET/POST /api/admin/products; PUT/DELETE /:id; PATCH /:id/visibility | /staff/products; ghi theo quyền backend | UI.7a |
| Biến thể | GET/POST /api/admin/products/:id/variants; PATCH /api/admin/variants/:id/stock | /staff/products | UI.7a |
| Quản lý đơn | GET /api/admin/orders, /:id; PATCH /:id/status | /staff/orders | UI.7a |

Không có contract cho sàn diễn, loyalty/điểm thưởng, NFC, salon, OAuth, passkey, bản tin, địa chỉ/hotline giả hay điểm AI %. Bỏ các entrypoint đang chạy; source prototype giữ làm tham khảo, không dùng như chức năng thật. Chính sách nguồn config/store_policies.json: đổi trả 7 ngày còn tem mác, miễn phí vận chuyển đơn từ 500.000đ; giao diện hỏi Stylist thay vì tự đặt chính sách. Không hardcode chính sách khác. Link Flask chỉ dành local dev, cần thiết kế URL deployment riêng khi triển khai.

Thứ tự: xác minh đúng phiên bản UI.3 và kiểm thử lại; UI.4 giỏ variant, UI.5 checkout/payment, UI.6 profile/orders/favorites/reviews, UI.7a admin/staff, UI.7b hồi quy/bảo mật/CI. Không skip, không thêm nghiệp vụ không có backend nếu chưa thống nhất.

UI.4: giỏ React theo variant ID đã viết, client-only shopping list; checkout/payment vẫn chưa nối, đang chờ kiểm thử local. Không có cart API riêng nên không tự tạo API. Flask vẫn là nguồn giá/tồn kho và transaction.

UI.5.1: đã viết tạo đơn CUSTOMER và đọc lại đơn theo owner, chưa tích hợp payment/cancel React. Không có checkout idempotency server; marker chỉ chống gửi lại nhầm trên trình duyệt. Không gọi cổng thanh toán thật. Chờ kiểm thử.

UI.5.2: nối process-card/test-cards và cancel owner, bổ sung pending payment metadata trong owner detail trên frontend branch; không sử dụng simulate-callback trực tiếp, không gọi webhook từ client, không gọi gateway thật. Chờ kiểm thử. UI.6 tiếp tục danh sách đơn/hồ sơ/yêu thích/đánh giá.

UI.6.1: đã viết cập nhật hồ sơ CUSTOMER qua PATCH /api/customer/profile, chỉ tên/điện thoại, đọc lại /me. Chờ CI/E2E. Địa chỉ chỉ thuộc checkout hiện tại, không tạo address book.

UI.6.2: đã viết danh sách đơn khách hàng GET /api/customer/orders; chi tiết, thanh toán, hủy dùng API UI.5.2. Chờ kiểm thử. Không bổ sung hoàn tiền/đổi trả trực tuyến.

UI.6.3: React yêu thích đã viết bằng API có sẵn, lưu SQLite owner, chỉ product đang bán; chờ kiểm thử. Đánh giá chờ UI.6.4.

UI.6.4: đánh giá React GET/PUT/DELETE, phân trang và owner, không yêu cầu mua trước theo backend. Chờ CI.

UI.7 candidate: dashboard, products, variants, orders, SQL/LLM/reindex React đã viết theo API/role; không category CRUD/variant edit/delete. Chờ CI, chưa nghiệm thu.

Thanh toán React nhập thẻ/ví mẫu trực tiếp, OTP riêng, endpoint /api/payment/process-card, không redirect. MoMo/ZaloPay là simulator nội bộ; không có kết nối gateway sandbox chính thức. Chờ CI.
