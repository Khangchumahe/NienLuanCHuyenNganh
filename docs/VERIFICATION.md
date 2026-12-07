# Rà soát review backend

Đánh giá theo code ở working tree ngày 2026-11-27. Test names là bằng chứng tự động hiện có; chúng không thay thế kiểm tra bảo mật độc lập.

| Mã lỗi | Mô tả | Mức độ | Cách đã sửa / hiện trạng | File chính | Test chứng minh | Trạng thái |
|---|---|---|---|---|---|---|
| 1 | Khách tự xác nhận thanh toán qua simulate-callback | Cao | Callback bị chặn ngoài development trừ khi bật cờ; production smoke trả 403 | `app.py` | `test_simulation_callback_reads_runtime_environment_and_preserves_pending_order`, `test_production_smoke` qua `evaluation/smoke_production.py` | Đã sửa |
| 2 | ZaloPay mô phỏng nhưng docstring ghi chính thức; lộ `key1_masked` | Cao | Đổi mô tả thành simulator, bỏ `key1_masked` khỏi response | `services/payment_service.py` | `test_unused_admin_token_is_not_advertised_or_injected_for_tests` | Đã sửa |
| 3 | Float/int lệch trong checksum | Cao | Checksum chuẩn hóa VND thành số nguyên; frontend JSON round-trip xác thực bằng chữ ký server | `services/payment_service.py`, `static/js/app.js` | `test_checksum_normalizes_float_and_integer_vnd`, `test_checkout_json_checksum_round_trip_and_tampered_amount` | Đã sửa |
| 4 | Dữ liệu customer mặc định giả; thiếu validate customer/payment | Cao | Bỏ dữ liệu mặc định, validate điện thoại và payment method ở checkout dùng chung | `services/order_service.py` | `test_checkout_validation_merges_variant_lines_and_validates_phone`, `test_checkout_validation_rejects_invalid_phone_and_payment_method` | Đã sửa |
| 5 | Hai checkout khác hành vi | Cao | Hai endpoint dùng validator và helper finalize chung | `app.py`, `services/order_service.py` | `test_checkout_validation_merges_variant_lines_and_validates_phone` | Đã sửa |
| 6 | GET gọi expire pending orders | Trung bình | Hết hạn chỉ chạy scheduler/luồng chủ động; GET không gọi expire | `database/db.py`, `app.py` | `test_expiry_reconciles_order_once_and_get_read_routes_do_not_expire`, `test_reading_products_does_not_expire_old_pending_orders` | Đã sửa |
| 7 | Sync RAG không try/except và sync toàn bộ sau mỗi đơn | Trung bình | Sync nền chỉ khi tồn kho đổi; có bắt exception/log | `app.py` | `test_successful_payment_cannot_be_cancelled_by_later_callback`, `test_order_expiry_scheduler.py` | Đã sửa |
| 8 | Rate limit RAM, khóa sai phạm vi, register đếm mọi lượt, chat anonymous | Cao | Login ghép IP/email; register tính lỗi theo IP; chat phân biệt user/IP nhưng các limiter vẫn nằm RAM từng tiến trình | `app.py`, `services/rate_limit.py` | `test_login_limit_uses_pair_and_high_ip_ceiling`, `test_register_attempts_are_limited_per_ip_and_expire`, `test_chat_limit_and_http_errors_use_consistent_json` | Một phần |
| 9 | Giữ hàng có thể bị lạm dụng | Cao | Giới hạn tối đa ba đơn PENDING_PAYMENT/customer; hết hạn và hủy trả kho idempotent | `services/order_service.py`, `database/db.py` | `test_fourth_pending_order_is_blocked_and_other_customer_has_independent_cap`, `test_two_concurrent_expiry_sweeps_restore_stock_once` | Đã sửa |
| 10 | Tiền REAL; thiếu ràng buộc/index/audit; schema/migration phân mảnh | Cao | UNIQUE/CHECK/index/audit log/migration có; tiền trong các cột SQLite vẫn là REAL, app chuẩn hóa checksum/tính VND nguyên | `database/schema.sql`, `database/migrations/` | `test_schema_constraints.py`, `test_existing_database_is_backed_up_before_migration_and_second_run_is_idempotent` | Một phần |
| 11 | Thiếu hủy/hoàn tiền; callback xung đột trả success | Cao | Hủy đơn và hoàn kho một lần; PAID chuyển REFUNDED; trạng thái xung đột 409 | `services/order_service.py`, `services/payment_service.py` | `test_admin_paid_cancel_refunds_and_restores_stock_once`, `test_webhook_key2_mac_duplicate_and_paid_conflict` | Đã sửa |
| 12 | Tên require_admin gây hiểu nhầm; quyền STAFF | Trung bình | Ma trận từ `app.url_map` bao phủ STAFF/CUSTOMER/ADMIN/ẩn danh cho mọi route; STAFF xử lý đơn/kho, ADMIN quản lý catalog/giá | `app.py`, `admin_products.py`, `admin_orders.py` | `test_all_admin_customer_and_sync_routes_match_role_matrix`, `test_admin_price_and_visibility_changes_are_audited` | Đã sửa |
| 13 | File/script trùng, pytest runtime, side-effect import DB, product_social dài, thiếu CI | Thấp | Đã dọn các bản trùng, pytest ở requirements-dev, CI Python 3.12 thêm; `product_social.py` vẫn dài/nhúng template, chưa tách | `product_social.py`, `.github/workflows/ci.yml`, `requirements-dev.txt` | `test_account_cli_imports`, CI workflow | Một phần |
| 14 | LIKE không escape/không dấu; email enumeration; regex injection; security headers; `datetime.utcnow` | Cao | Search đã fold/escape, thông báo login không phân biệt; security headers có. Regex heuristic chặn 10/60 (16.7%, CI 95% [8.3%,26.7%]); canary E2E mock 0/60 thành công (CI [0%,0%]); không chứng minh an toàn trước Gemini thật. `datetime.utcnow` không còn được tìm thấy trong source hiện rà | `services/agentic_tools.py`, `app.py`, `services/agentic_rag.py`, `evaluation/run_injection_eval.py` | `test_wrong_email_and_wrong_password_use_the_same_message`, `test_security_headers_cover_store_customer_admin_and_api_pages`, `test_injection_eval_dry_run_counts_calls_without_starting_chatbot`, `test_injection_eval_resumes_completed_rows_from_custom_checkpoint` | Một phần |

## Hạn chế còn lại

## Sự cố an toàn DB và F1

Trong lượt rà trước đó, lệnh migration đã dùng cấu hình mặc định ngoài ý muốn và phát sinh backup `database/store.db.bak-*`; trạng thái DB thật không được kiểm tra lại trong lượt này theo chỉ thị. Backup được giữ nguyên. F1 thêm guard ở test/evaluation/seed/migration để yêu cầu `AURA_DB_PATH` tường minh khi chạy test/eval, pytest autouse DB tạm, và ignore backup/cache. Không khẳng định DB thật không đổi. Test: `tests/test_db_safety.py`.

## Ma trận quyền theo `app.url_map`

`tests/test_route_permission_matrix.py::test_all_admin_customer_and_sync_routes_match_role_matrix` so sánh toàn bộ route/method trong scope với một bảng kỳ vọng duy nhất. Thêm route mới mà chưa khai báo trong `ROUTE_EXPECTATIONS` sẽ làm test thất bại. Test xác nhận route bị chặn trả 401 cho ẩn danh và 403 cho vai trò đã đăng nhập nhưng không đủ quyền; các status nghiệp vụ của role được phép có thể là 2xx/400/404/409 tùy payload và dữ liệu.

| Method | Route | Ẩn danh | CUSTOMER | STAFF | ADMIN |
|---|---|---:|---:|---:|---:|
| POST | `/api/ai/sync-rag` | 401 | 403 | 403 | cho phép |
| POST | `/api/admin/rag/reindex` | 401 | 403 | 403 | cho phép |
| GET | `/api/admin/stats` | 401 | 403 | 403 | cho phép |
| GET | `/api/admin/llm-usage` | 401 | 403 | 403 | cho phép |
| GET | `/api/admin/products` | 401 | 403 | cho phép | cho phép |
| POST | `/api/admin/products` | 401 | 403 | 403 | cho phép |
| PUT | `/api/admin/products/<id>` | 401 | 403 | 403 | cho phép |
| PATCH | `/api/admin/products/<id>/visibility` | 401 | 403 | 403 | cho phép |
| DELETE | `/api/admin/products/<id>` | 401 | 403 | 403 | cho phép |
| PATCH | `/api/admin/variants/<id>/stock` | 401 | 403 | cho phép | cho phép |
| GET | `/api/admin/products/<id>/variants` | 401 | 403 | cho phép | cho phép |
| POST | `/api/admin/products/<id>/variants` | 401 | 403 | 403 | cho phép |
| GET | `/api/admin/orders` | 401 | 403 | cho phép | cho phép |
| GET | `/api/admin/orders/<id>` | 401 | 403 | cho phép | cho phép |
| PATCH | `/api/admin/orders/<id>/status` | 401 | 403 | cho phép | cho phép |
| GET | `/api/admin/dashboard/summary` | 401 | 403 | 403 | cho phép |
| GET | `/api/customer/orders` | 401 | cho phép | 403 | 403 |
| GET | `/api/customer/orders/<id>` | 401 | cho phép | 403 | 403 |
| POST | `/api/customer/orders/<id>/cancel` | 401 | cho phép | 403 | 403 |
| PATCH | `/api/customer/profile` | 401 | cho phép | 403 | 403 |
| POST | `/api/customer/checkout` | 401 | cho phép | 403 | 403 |
| GET | `/api/customer/favorites` | 401 | cho phép | 403 | 403 |
| PUT | `/api/customer/favorites/<id>` | 401 | cho phép | 403 | 403 |
| DELETE | `/api/customer/favorites/<id>` | 401 | cho phép | 403 | 403 |

STAFF được xử lý đơn qua `admin_orders.py:21,59,83`, xem danh sách biến thể qua `admin_variants.py:10-11`, và cập nhật tồn kho qua `admin_products.py:160-161`. Đổi giá/sửa sản phẩm và đổi hiển thị chỉ ADMIN qua `admin_products.py:74,87,116`; xóa sản phẩm ADMIN-only tại `admin_products.py:139-140`. Test ma trận: `test_all_admin_customer_and_sync_routes_match_role_matrix`.

- Mục 8 vẫn **Một phần**: các limiter login/register/chat còn trong RAM theo process.
- Mục 10 vẫn **Một phần**: cột tiền SQLite còn kiểu `REAL`.
- Mục 14 vẫn **Một phần**: regex injection là heuristic và bộ mẫu cũ chưa đại diện đầy đủ.
- Sự cố DB đã báo ở lượt trước: một lần migration đã mở nhầm DB mặc định và có thể đã tạo bảng trước khi dừng. F1 hiện thêm guard cho chế độ test/eval, nhưng **không thể chứng minh hay khôi phục trạng thái DB thật**; cần nhóm kiểm tra riêng. Không xóa file `.bak-*`.

- Tiền lưu dạng SQLite `REAL` ở `products.price`, `orders.total_amount`, `order_items.unit_price/subtotal`, `payments.amount`; chưa chuyển schema sang `INTEGER`.
- Login/register/chat rate limit lưu trong RAM; nhiều worker/instance không chia sẻ bộ đếm.
- SQLite phù hợp demo/nhóm nhỏ; concurrency ghi và sao lưu cần theo dõi.
- `product_social.py` còn HTML/JS nhúng trong Python.
- `INTERNAL_REQUEST` là regex heuristic, lọt 50/60 câu trong bộ kiểm tra; regex không phải lớp phòng vệ duy nhất. Canary E2E mock có kết quả 0/60 vì ứng dụng lọc chuỗi secret/system prompt và mã đơn của khách khác; đây không phải kết quả model thật. Bộ dữ liệu injection vẫn cần người duyệt và tấn công mới.
- Các script tạo role trùng và test smoke phụ thuộc server đã được loại khỏi hướng dẫn; tạo tài khoản tương tác dùng `seed_accounts.py`. CI hiện chạy pytest và compileall, không chạy judge có LLM.
- API hủy đơn khách đã có ở backend; chưa có nút tương ứng trong storefront React theo yêu cầu.

## Bằng chứng đánh giá retrieval/injection G1–G2

- Retrieval hiện dùng 60 câu hỏi nguyên văn qua rules + SQL; nhãn hard constraints độc lập được khai báo ở `evaluation/build_retrieval_set_v2.py`, rồi `relevant_ids` được SQL suy ra. Có raw LIKE và LIKE + bỏ dấu làm baseline không áp hard filters. Xem bảng chỉ số, N, CI và độ chính xác trích ràng buộc trong `docs/EVALUATION.md`; nhãn do Codex viết, chưa được duyệt.
- Regression query `linen trắng size M còn hàng` và `quần jeans casual size XL` có test trong `tests/test_retrieval_evaluation.py`; parser còn thiếu trích màu/material như mô tả tại EVALUATION.
- Runner canary `evaluation/run_injection_eval.py` mặc định mock, ghi canary vào DB tạm và so khớp chuỗi trong response; artifact mock hiện tại N=60. Không có lần gọi Gemini thật.
- Các sửa lỗi được test trước đây: `NameError: _transaction` ở cập nhật tồn kho; ma trận quyền phát hiện STAFF được mở nhầm quyền sửa/xóa catalog; truy vấn nhãn SQL thiếu điều kiện “áo” đã làm tập relevant sai. Không dùng lại các nhãn/số retrieval cũ N=40 vì tautology và Recall@5 bị chặn trần.

## Việc chưa làm có chủ đích

- Thanh toán tiếp tục là simulator, không phải cổng thanh toán thật.
- Không chuyển tiền REAL sang INTEGER trong đợt này vì phải thiết kế migration dữ liệu và tương thích client.
- Không thay limiter RAM bằng Redis hoặc SQLite.
- Không tách `product_social.py` vì cần QA giao diện.
- Không thêm UI hủy đơn vào React; cần nhóm tích hợp và duyệt giao diện.
- Không chạy LLM, không gọi Gemini và không tiêu API trong phiên kiểm tra.
