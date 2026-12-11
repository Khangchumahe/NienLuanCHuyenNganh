# 🛍️ AURA FASHION - WEBSITE BÁN QUẦN ÁO TÍCH HỢP RAG AI & THANH TOÁN ẢO
> **Đề tài:** Niên luận Chuyên ngành Kỹ thuật Phần mềm  
> **Ngôn ngữ & Công nghệ:** Python (Flask), SQLite, Python transaction helpers và SQLite triggers, RAG truy xuất từ vựng có trọng số TF-IDF-style kết hợp cosine similarity, HTML5 / CSS / JavaScript.

---

## 📖 MỤC LỤC
1. [Giới Thiệu Đề Tài](#1-giới-thiệu-đề-tài)
2. [Cấu Trúc Thư Mục](#2-cấu-trúc-thư-mục)
3. [Hướng Dẫn Cài Đặt & Chạy Local](#3-hướng-dẫn-cài-đặt--chạy-local)
4. [Các Tính Năng Trọng Tâm & Cách Sử Dụng](#4-các-tính-năng-trọng-tâm--cách-sử-dụng)
5. [Quy Trình Làm Việc Nhóm Qua Git & GitHub](#5-quy-trình-làm-việc-nhóm-qua-git--github)
6. [Kịch Bản Demo Báo Cáo Cho Giảng Viên](#6-kịch-bản-demo-báo-cáo-cho-giảng-viên)

---

## 1. GIỚI THIỆU ĐỀ TÀI
Hệ thống là một nền tảng thương mại điện tử chuyên ngành thời trang với 3 trụ cột kỹ thuật:
1. **Chatbot AI sử dụng RAG (Retrieval-Augmented Generation):** Tư vấn chọn size chuẩn xác theo chiều cao, cân nặng, phong cách dựa trên dữ liệu sản phẩm thực tế trong kho (không bị ảo giác/hallucination).
2. **Cổng thanh toán mô phỏng:** Giao diện và payload theo giao thức ZaloPay Sandbox; ứng dụng không gọi API thanh toán bên ngoài. Backend kiểm tra chữ ký callback, dữ liệu thẻ/OTP mẫu, xử lý idempotent và hoàn tồn kho khi giao dịch thất bại.
3. **Cơ sở dữ liệu quan hệ:** SQLite với transaction do các hàm Python điều khiển (`BEGIN IMMEDIATE`/rollback), index và SQLite triggers. Đây không phải stored procedures của MySQL/PostgreSQL.

---

## 2. CẤU TRÚC THƯ MỤC
```text
NienLuan_origin/
├── database/
│   ├── schema.sql           # Schema SQLite, index và triggers
│   ├── db.py                # ensure_schema, seed data, CRUD và transaction helpers
│   └── migrations/           # Migration SQLite chạy theo version
│   └── store.db             # Tự tạo khi chạy, không được Git theo dõi
├── services/
│   ├── rag_engine.py        # Lexical TF-IDF-style weighting, cosine, bộ lọc và trace
│   ├── agentic_rag.py       # Gemini function calling và template fallback
│   ├── rag_rules.py         # Quy tắc query/catalog dùng chung
│   ├── payment_service.py   # Payment simulator, chữ ký và thẻ/OTP mẫu
│   └── size_chart.py        # Tư vấn size
├── admin_*.py               # Route admin dùng session/RBAC hiện có
├── customer_portal.py       # Trang và API customer
├── product_social.py        # Trang sản phẩm, API review và yêu thích
├── customer_migrate.py      # Tạo bảng liên kết đơn hàng customer
├── seed_products.py         # Nạp catalog demo 150 sản phẩm
├── seed_accounts.py         # CLI tạo tài khoản demo từ biến môi trường
├── config/store_policies.json # Cấu hình chính sách cửa hàng
├── docs/                    # Ghi chú rà soát
├── tests/                   # Pytest và frontend smoke test
├── static/
│   ├── css/                 # Giao diện
│   ├── img/                 # Ảnh placeholder
│   └── js/                  # app.js và stylist-chat.js
├── templates/               # Storefront, customer, product detail và chat
├── app.py                   # Máy chủ Flask Backend (RESTful API & Webhooks)
├── pytest.ini               # pytest chỉ thu thập tests/
├── requirements.txt         # Danh sách thư viện Python cần thiết
├── .gitignore               # Tệp loại trừ file tạm thời khi push lên Git
├── PHAN_TICH_YEU_CAU_HE_THONG.md # Tài liệu SRS phân tích yêu cầu nghiệp vụ, chức năng & phi chức năng
├── HUONG_DAN_THIET_LAP_RAG.md    # Tài liệu giải thích chi tiết cơ chế RAG 4 bước
└── README.md                # Tài liệu hướng dẫn sử dụng và cộng tác dự án
```

---

## 3. HƯỚNG DẪN CÀI ĐẶT & CHẠY LOCAL

### Yêu cầu hệ thống:
* Đã cài đặt **Python 3.10** hoặc mới hơn (khuyên dùng Python 3.11).
* Đã cài đặt **Git**.

### Các bước thực hiện:

#### Bước 1: Clone dự án về máy tính
Mở Terminal / PowerShell và gõ:
```bash
git clone <URL_REPO_GITHUB_CUA_NHOM>
cd NienLuanChuyenNganh
```

#### Bước 2: Tạo môi trường ảo (Khuyến nghị)
* **Trên Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```
* **Trên macOS / Linux:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### Bước 3: Cài đặt thư viện phụ thuộc
```bash
pip install -r requirements.txt
```

#### Bước 4: Khởi chạy máy chủ
```bash
python app.py
```

Khi chạy thành công, màn hình sẽ hiển thị:
```text
============================================================
🚀 ĐANG KHỞI CHẠY HỆ THỐNG CỬA HÀNG THỜI TRANG TÍCH HỢP RAG AI
🔗 Địa chỉ truy cập: http://127.0.0.1:5000
============================================================
```

Mở trình duyệt bất kỳ (Chrome, Edge, Firefox) và truy cập: **`http://127.0.0.1:5000`**

### Cấu hình biến môi trường

Ứng dụng và `seed_accounts.py` nạp `.env` bằng `python-dotenv`. Không commit `.env`; các giá trị dưới đây chỉ là ví dụ giả.

| Biến | Bắt buộc? | Ví dụ giả / hành vi |
|---|---|---|
| `APP_ENV` | Nên đặt rõ | `development`; chỉ giá trị này cho phép khóa tạm sinh riêng trong tiến trình. |
| `SECRET_KEY` | Có ngoài development | `REPLACE_WITH_RANDOM_SECRET`; dùng cho session và callback checksum. Nếu thiếu ngoài development, app báo lỗi; trong development sinh khóa tạm và log cảnh báo. |
| `FLASK_SECRET_KEY` | Không | `REPLACE_WITH_ANOTHER_RANDOM_SECRET`; fallback cho Flask session nếu `SECRET_KEY` chưa đặt, nhưng không thay thế khóa mà payment service yêu cầu ngoài development. |
| `ZALOPAY_KEY1`, `ZALOPAY_KEY2` | Có ngoài development | `FAKE_ZP_KEY1`, `FAKE_ZP_KEY2`; khóa tạm trong development nếu bỏ trống. |
| `ZALOPAY_APP_ID` | Không | `1234` (giả); mặc định trong code là 2553 ở development và 0 ngoài development. |
| `FLASK_DEBUG` | Không | `0`; chỉ chuỗi `1` bật debug. |
| `FLASK_COOKIE_SECURE` | Không | `0`; đặt `1` khi chạy qua HTTPS. |
| `FLASK_COOKIE_SAMESITE` | Không | `Lax`; dùng `None` cho frontend khác site (backend tự bật Secure). |
| `CORS_ORIGINS` | Không | Origin cách nhau bằng dấu phẩy; development mặc định là `http://localhost:5173,http://127.0.0.1:5173`. |
| `TRUST_PROXY` | Không | Mặc định `0`; đặt `1` chỉ sau reverse proxy tin cậy để Flask đọc IP forwarded. |
| `ALLOW_PAYMENT_SIMULATION` | Không | Mặc định `0`; development tự bật mô phỏng. Không bật trong production. |
| `MAX_PENDING_ORDERS_PER_USER` | Không | Mặc định `3` đơn đang chờ thanh toán. |
| `DISABLE_ORDER_EXPIRY_SCHEDULER` | Không | Đặt `1` để tắt scheduler (ví dụ test). |
| `AURA_DB_PATH` | Không | `C:\\tmp\\aura-demo.db`; mặc định là `database/store.db`. |
| `GEMINI_API_KEY` | Không | `FAKE_GEMINI_KEY`; thiếu key thì dùng template cục bộ. |
| `GEMINI_MODEL` | Không | `gemini-3.5-flash-lite`; nhóm xác nhận model còn được cung cấp trước demo. |
| `GEMINI_THINKING_LEVEL` | Không | Khi bỏ biến, Gemini 3 Flash dùng `low`, mức thấp ưu tiên độ trễ và token mà không giả định model hỗ trợ `minimal`. Model khác dùng mặc định API. Đặt rỗng để bỏ trường, hoặc dùng `minimal\|low\|medium\|high` sau khi xác nhận model ID và mức được hỗ trợ trên trang model của Google. |
| `GEMINI_ANALYSIS_TOOL_MODE` | Không | `any` yêu cầu mô hình gọi hàm phân tích. Có thể dùng `auto` để chẩn đoán nếu model từ chối `ANY`. Nếu không có function call, chatbot dùng câu trả lời dự phòng. |
| `AURA_LLM_DEBUG` | Không | Mặc định `0`. Bật `1` khi cần ghi thông báo lỗi Gemini 4xx đã che key và giới hạn 500 ký tự. |
| `CHATBOT_ENABLED` | Không | `1`; đặt `0` để tắt khẩn cấp chatbot. |
| `CHATBOT_MODE` | Không | `auto`; chọn `auto`, `rules` hoặc `llm`. Khi thiếu key/thư viện thì tự fallback rules. |
| `CHATBOT_DAILY_CALL_LIMIT` | Không | `1000`; giới hạn gọi LLM toàn hệ thống/ngày. |
| `CHATBOT_USER_DAILY_LIMIT` | Không | `30`; giới hạn mỗi tài khoản/ngày. |
| `CHATBOT_ANON_DAILY_LIMIT` | Không | `5`; giới hạn mỗi khách ẩn danh/ngày, định danh IP được băm. |
| `CHATBOT_TIMEOUT_MS` | Không | `8000`; timeout mỗi lượt gọi SDK. |
| `CHATBOT_RETRY_ATTEMPTS` | Không | `2` lần retry tối đa, chỉ timeout/429/5xx; khoảng chờ có backoff+jitter. |
| `CHATBOT_CIRCUIT_FAILURES`, `CHATBOT_CIRCUIT_SECONDS` | Không | `3`, `120`; số lỗi liên tiếp và thời gian mở circuit. |
| `AURA_SKIP_AUTO_BACKUP` | Không | `0`; đặt `1` để bỏ backup migration (dành cho test/DB tạm). |
| `EVAL_JUDGE` | Không | `off`; evaluator chỉ dùng khi nhóm chủ động chạy script đánh giá. |
| `EVAL_GEMINI_MODEL`, `EVAL_OLLAMA_MODEL`, `EVAL_OLLAMA_BASE_URL`, `EVAL_EMBEDDING_MODEL` | Không | Để trống để chọn khi đánh giá; Ollama URL mặc định `http://localhost:11434`. |
| `MOMO_PARTNER_CODE`, `MOMO_ACCESS_KEY`, `MOMO_SECRET_KEY` | Không / chưa dùng trong luồng đang chạy | Ví dụ giả `FAKE_MOMO_PARTNER`, `FAKE_MOMO_ACCESS`, `FAKE_MOMO_SECRET`; code chỉ khai báo cấu hình, không gọi API MoMo. |
| `AURA_SUPPORT_PHONE` | Không | `0900000000` (số minh họa). |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME`, `ADMIN_PHONE` | Không; cần email+mật khẩu nếu muốn seed ADMIN | `admin@example.test`; tự đặt mật khẩu mạnh, tối thiểu 8 ký tự. |
| `STAFF_EMAIL`, `STAFF_PASSWORD`, `STAFF_NAME`, `STAFF_PHONE` | Không; cần email+mật khẩu nếu muốn seed STAFF | `staff@example.test`; ví dụ giả. STAFF hiện không có quyền admin. |
| `CUSTOMER_EMAIL`, `CUSTOMER_PASSWORD`, `CUSTOMER_NAME`, `CUSTOMER_PHONE` | Không; cần email+mật khẩu nếu muốn seed CUSTOMER | `customer@example.test`; ví dụ giả. |

### Tạo tài khoản demo

Sao chép `.env.example` thành `.env`, điền email và mật khẩu mạnh cho nhóm cần dùng, rồi từ thư mục gốc chạy:

```bash
python seed_accounts.py
```

Script bỏ qua nhóm thiếu email hoặc mật khẩu, từ chối mật khẩu dưới 8 ký tự, và không in mật khẩu/hash. Chạy lại không đổi mật khẩu hoặc vai trò của email đã tồn tại. Đăng ký qua `POST /api/auth/register` luôn tạo `CUSTOMER`, kể cả khi gửi thêm `role`.

Tạo tài khoản ADMIN/STAFF tương tác từ terminal bằng các biến sau (đặt ở `.env` local hoặc môi trường tiến trình; không ghi mật khẩu vào Git):

- ADMIN: `ADMIN_EMAIL`, `ADMIN_PASSWORD`, tùy chọn `ADMIN_NAME`, `ADMIN_PHONE`.
- STAFF: `STAFF_EMAIL`, `STAFF_PASSWORD`, tùy chọn `STAFF_NAME`, `STAFF_PHONE`.

Sau khi đặt biến, chạy `python seed_accounts.py`. Lệnh tạo vai trò theo tên biến; endpoint đăng ký công khai chỉ tạo CUSTOMER. Ví dụ PowerShell: `$env:ADMIN_EMAIL='admin@example.test'; $env:ADMIN_PASSWORD='<mật-khẩu-mạnh>'; python seed_accounts.py`. Không dùng mật khẩu mẫu cho môi trường dùng chung.

### Kiểm thử

```bash
pip install -r requirements-dev.txt
python -m pytest -q
node tests/frontend_xss_smoke.cjs
```

`pytest.ini` giới hạn thu thập vào `tests/`. Các script thử tay ở thư mục gốc, phụ thuộc server đang chạy/cookies ngoài repo, đã được gỡ; luồng chính được kiểm tra bằng test client trong `tests/`.

### Lưu ý khi nâng cấp cơ sở dữ liệu

Khi mở database cũ, ứng dụng tự sao lưu qua SQLite backup API trước migration; giữ tối đa 5 bản. Đặt `AURA_SKIP_AUTO_BACKUP=1` để tắt. Ứng dụng áp schema và migration theo version; nếu dữ liệu cũ vi phạm ràng buộc mới, migration dừng và chỉ rõ bản ghi cần xử lý.

Giá và số tiền trong các cột SQLite cũ vẫn là `REAL` để tương thích dữ liệu; checkout chuyển giá sang số nguyên VND ở tầng ứng dụng trước khi tính tổng và ký checksum.

Bảng `users` có thể chưa có tài khoản. Dùng mục **Tạo tài khoản demo** phía trên; trong repo không có mật khẩu mặc định. Quyền admin chỉ dành cho role `ADMIN`.

### Dữ liệu mẫu

`database/store.db` không được Git theo dõi. Khi chạy app lần đầu, SQLite tự tạo file, áp dụng schema và chỉ có sản phẩm gốc. Việc này **không** tự nạp catalog demo 150 sản phẩm.

### Đánh giá RAG và triển khai

Hướng dẫn, phương pháp, kết quả hiện có và các phần chưa đo nằm trong [docs/EVALUATION.md](docs/EVALUATION.md), [docs/DEPLOYMENT_FEASIBILITY.md](docs/DEPLOYMENT_FEASIBILITY.md), [docs/VERIFICATION.md](docs/VERIFICATION.md) và [docs/API_AUTH_CSRF.md](docs/API_AUTH_CSRF.md). Gói evaluation được ghim riêng trong `evaluation/requirements-eval.txt`, không thuộc runtime. Xem mẫu lệnh offline/dry-run trong tài liệu; không chạy judge thật nếu chưa chủ động cấu hình khóa/mô hình và ngân sách.

Để chạy production Docker: cấu hình `.env` an toàn, đặt `AURA_DB_PATH=/data/store.db`, rồi dùng `docker compose up --build`. SQLite cần volume bền; production cần HTTPS sau reverse proxy đáng tin cậy, `SECRET_KEY` bắt buộc và callback thanh toán mô phỏng tắt.

Để nạp 150 sản phẩm demo (600 biến thể), hãy dừng Flask rồi chạy từ thư mục gốc:

```bash
python seed_products.py
```

Mặc định, script cập nhật bộ lọc danh mục trong `templates/index.html`. Có thể đổi DB đích, bỏ cập nhật HTML hoặc làm mới phần mô tả của các slug `aura-demo-*` đã có:

```bash
python seed_products.py --db .\data\catalog-demo.db --no-html
python seed_products.py --refresh
```

`--refresh` cập nhật chất liệu, phong cách, hướng dẫn size và mô tả; không đổi giá, tồn kho hay đơn hàng. Chạy lại seeder không tạo sản phẩm trùng.

Tạo tài khoản bằng một trong các cách sau:

```bash
python seed_accounts.py
```

`seed_accounts.py` là CLI duy nhất để tạo tài khoản demo theo role, đọc cấu hình từ `.env`.

---

## 4. CÁC TÍNH NĂNG TRỌNG TÂM & CÁCH SỬ DỤNG

### 🛒 4.1. Mua Hàng & Chọn Biến Thể Sản Phẩm
1. Duyệt danh mục: Bấm vào các thẻ tab *Áo Nam, Quần Nam, Áo Khoác, Đầm & Váy Nữ*.
2. Bấm **"Xem chi tiết"** vào sản phẩm bất kỳ để mở cửa sổ chi tiết.
3. Chọn màu sắc và kích cỡ (Size S, M, L, XL). Hệ thống sẽ hiển thị tồn kho realtime cho từng biến thể SKU.
4. Bấm **"Thêm vào giỏ hàng"**.

### 💳 4.2. Đặt hàng và thanh toán mô phỏng

Để chạy **VNPay Sandbox** từ giao diện React trong `frontend-ecommerce`, xem [cấu hình merchant, HTTPS IPN và kịch bản test](docs/OFFICIAL_PAYMENT_SANDBOX.md#vnpay-sandbox).

Checkout và thanh toán yêu cầu đăng nhập Customer. Tạo tài khoản bằng giao diện đăng ký hoặc cấu hình `CUSTOMER_*` rồi chạy `python seed_accounts.py`. Checkout tạo đơn `PENDING_PAYMENT`, trừ/giữ kho trong transaction SQLite, rồi mở giao diện mô phỏng.

Mô phỏng tạo payload/MAC theo định dạng ZaloPay, nhưng **không gọi API ZaloPay hay ngân hàng thật**. Callback mô phỏng phía client chỉ bật trong development hoặc với `ALLOW_PAYMENT_SIMULATION=1`; callback server-to-server giả lập xác thực MAC Key2. Đơn pending hết hạn sau 15 phút bằng scheduler nền mỗi 60 giây và trước checkout.

Thẻ và OTP mẫu trong `services/payment_service.py`:

| Mẫu | Số thẻ | Hạn | CVV | OTP | Kết quả |
|---|---|---|---|---|---|
| Visa | `4111 1111 1111 1111` | `12/28` | `123` | `111111` | Thành công |
| Mastercard | `5555 5555 5555 5555` | `10/27` | `456` | `111111` | Thành công |
| JCB | `3528 0000 0000 0000` | `08/29` | `789` | `111111` | Thành công |
| Visa demo bị từ chối | `4000 0000 0000 0002` | `12/28` | `123` | `111111` | Mô phỏng không đủ số dư |
| Napas NCB | `9704 1985 2619 1432 198` | `07/30` | — | `123456` | Thành công |
| Napas Vietcombank | `9704 3666 1234 5678` | `03/30` | — | `123456` | Thành công |

Ví mô phỏng: ZaloPay `0912345678` và MoMo `0909999888`, cả hai dùng OTP `111111`. Đây là dữ liệu test, không phải tài khoản thanh toán thật.

Transaction tạo đơn dùng `BEGIN IMMEDIATE`/rollback trong Python. SQLite triggers chặn tồn kho âm bằng `RAISE(ABORT)` và ghi log biến động kho/trạng thái đơn; hoàn kho do code Python xử lý khi thanh toán hủy/thất bại.

### 🤖 4.3. Chatbot Trợ Lý Thời Trang RAG
1. Bấm vào nút nổi tròn **"Tư Vấn Chọn Size (RAG AI)"** ở góc dưới bên phải màn hình.
2. Bạn có thể bấm vào các câu hỏi gợi ý nhanh hoặc tự nhập câu hỏi, ví dụ:
   * *"Tôi cao 1m70 nặng 65kg muốn tìm áo sơ mi đi làm"*
   * *"Gợi ý áo khoác chống nước đi phượt"*
   * *"Tìm đầm lụa dự tiệc cưới thanh lịch che khuyết điểm"*
3. Chatbot truy vấn SQLite và có thể trả lời bằng mẫu. Khi cấu hình Gemini ở chế độ auto, Gemini có thể chọn công cụ và sinh câu trả lời. Bộ xác minh kiểm tra nội dung dựa trên dữ liệu truy xuất và thay bằng mẫu khi cần. Bấm thẻ sản phẩm để xem chi tiết.

### 🔍 4.4. Công Cụ RAG Inspector (Minh Chứng Kỹ Thuật)
* Ở đầu cửa sổ Chatbot, bấm nút **"RAG Trace"**.
* Trace hiển thị `generation_mode`: `template` hoặc `llm_router + template_render`, cùng query tokens, tool calls, sản phẩm truy xuất và điểm cosine. Hệ thống dùng TF-IDF-style lexical weighting + cosine trên SQLite, kèm bộ lọc số đo/size, giá, màu, chất liệu, danh mục và tồn kho; không dùng embedding hay vector database.

### ⚡ 4.5. Kiểm Tra CSDL SQL & Triggers (SQL Audit)
* Trên thanh menu chính, bấm nút **"SQL & Triggers"**.
* Modal hiển thị thống kê sản phẩm/biến thể/đơn hàng và log SQLite triggers `trg_track_order_status`, `trg_log_inventory_change`; endpoint yêu cầu role `ADMIN`.

### Xác thực và phân quyền

Đăng nhập tại `POST /api/auth/login` xác minh email/mật khẩu rồi lưu session cookie và CSRF token. Mật khẩu dùng PBKDF2-HMAC-SHA256 với salt và 600.000 iterations. Role là `ADMIN`, `STAFF`, `CUSTOMER`; đăng ký chỉ tạo `CUSTOMER`. Login khóa theo cặp IP/email: 5 lần sai/5 phút; IP riêng có ngưỡng 100. Register chỉ đếm thất bại, giới hạn 20/10 phút/IP. Bộ đếm trong bộ nhớ một tiến trình. STAFF có thể xem/sửa tồn kho, xem biến thể và xử lý đơn; ADMIN được thêm/sửa giá/xóa/ẩn sản phẩm và quản lý tài khoản. Thay đổi ghi vào `admin_audit_logs`. Các API ghi cần CSRF.

Đăng ký email trùng vẫn trả lỗi cụ thể để giữ UX; điều này cho phép nhận biết email đã đăng ký và là đánh đổi có chủ ý.

API cho React được mô tả tại [`docs/openapi.yaml`](docs/openapi.yaml). JSON giữ các field cũ đồng thời cung cấp `success`, `data` hoặc `error`/`error_code`. Lấy CSRF token từ `/api/auth/login` hoặc `/api/auth/me` rồi gửi qua `X-CSRF-Token` cho request ghi.

### Giới hạn đã biết

- RAG chỉ đồng bộ nền khi tồn kho đổi; bộ đếm chat/login/register lưu theo tiến trình, nên triển khai nhiều worker cần Redis.
- Bảng `product_reviews` và `product_favorites` nằm trong `database/schema.sql`.
- HTML/CSS/JS nội tuyến của `product_social.py` chưa được tách vì route trang sản phẩm đang dùng template string lớn; thay đổi an toàn cần kiểm tra giao diện riêng.
- Gemini cần API key hợp lệ và billing/quota khả dụng; nếu thiếu key, lỗi quyền hoặc quota, chatbot dùng chế độ dự phòng template.
- `static/js/app.js` chưa được tách thành ES modules.
- Chưa kiểm tra đầy đủ mọi viewport, thao tác bàn phím và focus accessibility.
- `database/store.db` không được Git theo dõi; pytest dùng DB tạm và không cần file này.

---

## 5. QUY TRÌNH LÀM VIỆC NHÓM QUA GIT & GITHUB

Nhánh tính năng của nhóm được dùng làm nhánh nền là `feature/ai-rag-payment`; nhánh rà soát hiện tại là `fix/review-improvements`. Tạo nhánh công việc từ nhánh nền, giữ commit theo nhóm thay đổi và mở PR quay lại `feature/ai-rag-payment` sau khi review. Không mặc định kéo hoặc merge `main` trong quy trình này.

```bash
git fetch origin
git switch feature/ai-rag-payment
git pull --ff-only origin feature/ai-rag-payment
git switch -c codex/<ten-cong-viec>
# chỉnh sửa, chạy test, stage đúng file
git add <file-da-xem-xet>
git commit -m "fix(scope): mô tả thay đổi"
git push -u origin codex/<ten-cong-viec>
```

Sau đó tạo PR với base `feature/ai-rag-payment`; nhóm review và gộp theo quy ước repo.

---

## 6. KỊCH BẢN DEMO BÁO CÁO CHO GIẢNG VIÊN

Trước demo, cấu hình `.env`, chạy `python seed_accounts.py`, rồi khởi động `python app.py`. Đăng nhập bằng tài khoản Customer seeded để checkout; dùng tài khoản Admin seeded cho `/admin/dashboard` và SQL Audit.

1. **Checkout và thanh toán:** chọn sản phẩm/biến thể, tạo đơn chờ thanh toán, dùng thẻ Visa `4111 1111 1111 1111`, hạn `12/28`, CVV `123`, OTP `111111` để mô phỏng thành công. Có thể dùng Visa demo bị từ chối `4000 0000 0000 0002` với cùng hạn/CVV/OTP để trình diễn lỗi số dư. Napas NCB `9704 1985 2619 1432 198` hạn `07/30`, OTP `123456`; Napas Vietcombank `9704 3666 1234 5678`, hạn `03/30`, OTP `123456`. Ví ZaloPay `0912345678` hoặc MoMo `0909999888`, OTP `111111`.
2. **SQL Audit:** mở modal để xem số liệu và log SQLite triggers sau trạng thái đơn; transaction đặt hàng và phần hoàn kho nằm trong Python, không phải stored procedure SQL.
3. **Chat/RAG Trace:** hỏi ví dụ “Tôi cao 1m70 nặng 65kg muốn tìm áo sơ mi đi làm”, mở RAG Trace và chỉ ra `generation_mode`, tool/retrieval evidence, bộ lọc catalog và cosine score. Không mô tả kết quả là embedding/vector DB.

---
*Chúc nhóm hoàn thành xuất sắc đồ án Niên luận chuyên ngành Kỹ thuật Phần mềm!* 🎓

### Đánh giá RAG, retry và deploy

Hướng dẫn evaluator ngoại vi (cài riêng, selfcheck, offline/dry-run, resume) nằm tại [`evaluation/README.md`](evaluation/README.md). Kết quả và giới hạn hiện tại: [`docs/EVALUATION.md`](docs/EVALUATION.md), [`docs/VERIFICATION.md`](docs/VERIFICATION.md), [`docs/DEPLOYMENT_FEASIBILITY.md`](docs/DEPLOYMENT_FEASIBILITY.md).

## Quản trị và sổ địa chỉ trên React

- Admin mở **Dashboard quản trị** để chọn khoảng ngày và xem biểu đồ số lượng bán, doanh thu. Số liệu tính theo ngày tạo đơn ở múi giờ Việt Nam, gồm đơn đã thanh toán, đang giao và đã giao.
- Admin mở **Coupon** để tạo, sửa hoặc tắt mã giảm theo phần trăm hoặc số tiền cố định. Có thể đặt giá trị đơn tối thiểu và giới hạn lượt dùng. Khách nhập mã tại checkout, rồi thấy mức giảm và số phải trả trước khi mở màn thanh toán. Đơn đang chờ giữ một lượt, đơn đã hủy hoặc hoàn tiền trả lại lượt đó.
- Admin hoặc Staff mở **Phiếu nhập kho**, nhập số phiếu duy nhất cùng các SKU và số lượng. Tồn kho và lịch sử phiếu được lưu trong cùng giao dịch. Gửi lại cùng số phiếu và nội dung trả về phiếu đã lưu.
- Customer mở **Tài khoản → Sổ địa chỉ** để thêm, sửa, xóa hoặc đặt địa chỉ mặc định. Checkout điền địa chỉ mặc định và cho phép chọn địa chỉ khác hoặc nhập tay. Đơn đã tạo giữ bản sao thông tin giao hàng.

### Bật truy xuất ngữ nghĩa bằng SQLite và sqlite-vec

Khởi động Ollama, chạy `ollama pull bge-m3` và đặt các biến sau trong `.env` của Flask.

```dotenv
AURA_EMBEDDING_MODEL=bge-m3
AURA_OLLAMA_URL=http://127.0.0.1:11434
```

Nếu chạy Flask trong container, đặt `AURA_OLLAMA_URL` thành địa chỉ dịch vụ Ollama mà container truy cập được. Khởi động Flask hoặc bấm **Thống kê SQL & RAG → Đồng bộ RAG** để tạo embedding nền cho sản phẩm đang công bố. Các vector lưu trong SQLite và sqlite-vec tính độ tương đồng cosine. Stylist kết hợp điểm đó với truy vấn từ khóa, rồi kiểm tra giá, size và tồn kho từ dữ liệu hiện hành. Khi thiếu model, chưa có vector hoặc Ollama không phản hồi, hệ thống dùng xếp hạng từ khóa. Đổi model sẽ lập chỉ mục lại các sản phẩm đang công bố.

Trang **Thống kê SQL & RAG** hiển thị model và số sản phẩm đã lập chỉ mục. Có thể đối chiếu thêm bằng câu lệnh SQLite `SELECT model, COUNT(*) FROM catalog_embeddings GROUP BY model;`. Thiết lập này dùng mô hình Ollama và bộ truy xuất mới, vì vậy số liệu thực nghiệm từ các phiên bản trước cần ghi cùng phiên bản và cấu hình đã chạy.
