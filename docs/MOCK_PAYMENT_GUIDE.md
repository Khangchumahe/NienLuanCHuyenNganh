# Chạy AURA FASHION với cổng thanh toán mô phỏng độc lập

Cổng này chỉ chạy trên loopback, không gọi MoMo/ZaloPay/ngân hàng, không yêu cầu merchant Business và không thu tiền thật. Không nhập số thẻ, ví hoặc OTP thật.

## 1. Lấy nhánh

Từ thư mục Git hiện có, sau khi lưu/commit thay đổi cá nhân:

```powershell
git status
git fetch origin
git switch --track origin/chatgpt/mock-payment-gateway
git pull --ff-only
```

Nếu đã có nhánh local, dùng `git switch chatgpt/mock-payment-gateway` rồi pull. Không dùng reset --hard.

## 2. Cài đặt

Từ thư mục chứa app.py (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend-ecommerce
npm ci
cd ..
```

Nếu không có package-lock.json, dùng npm install thay npm ci.

Chỉ tạo .env khi chưa tồn tại:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
notepad .env
```

Sửa hoặc thêm các dòng sau, không tạo biến trùng. Điền chuỗi vừa sinh vào AURA_MOCK_SECRET; giữ SECRET_KEY hiện có hoặc sinh riêng một chuỗi khác.

```dotenv
APP_ENV=development
FLASK_DEBUG=0
FLASK_COOKIE_SECURE=0
PAYMENT_MODE=mock
AURA_MOCK_SECRET=
AURA_GATEWAY_ENABLED=0
CHATBOT_MODE=rules
```

Có thể giữ cấu hình Gemini đang sử dụng nếu cần RAG/AI. Không cần AURA_MOMO_* hoặc URL callback công khai. .env không được commit.

Nếu DB mới/trống, khởi tạo schema và dữ liệu:

```powershell
.\.venv\Scripts\python.exe -c "from dotenv import load_dotenv; load_dotenv(); from database.db import ensure_schema; ensure_schema()"
.\.venv\Scripts\python.exe seed_products.py --no-html
```

Lệnh seed mặc định dùng database/store.db. Nếu AURA_DB_PATH tùy chỉnh, truyền đúng đường dẫn bằng --db. Không xóa dữ liệu cũ. Có thể đăng ký tài khoản khách hàng bằng React hoặc đặt CUSTOMER_EMAIL/CUSTOMER_PASSWORD/CUSTOMER_NAME trong .env rồi chạy seed_accounts.py.

## 3. Ba terminal

Giữ cả ba tiến trình đang chạy. Hai terminal đầu ở thư mục gốc, terminal thứ ba ở frontend-ecommerce.

Terminal 1:
```powershell
.\.venv\Scripts\python.exe mock_gateway.py
```

Terminal 2:
```powershell
.\.venv\Scripts\python.exe app.py
```

Terminal 3:
```powershell
cd frontend-ecommerce
npm run dev
```

Mở http://127.0.0.1:5173. Không đổi localhost thành tên miền khác trong phiên demo. Health check: http://127.0.0.1:5001/health và http://127.0.0.1:5000/api/health.

## 4. Kịch bản thanh toán

Đăng nhập CUSTOMER, chọn sản phẩm, tạo đơn rồi tiếp tục thanh toán. Chọn ví điện tử/thẻ ATM/thẻ quốc tế. Hệ thống chuyển đến cổng AURA Payment riêng. Chọn nguồn tiền mẫu và nhập OTP 111111. Tài khoản đủ tiền ban đầu có 50.000.000 đ; tài khoản thiếu tiền có 0 đ. Số dư tồn tại qua nhiều lần chạy.

| Kịch bản | Kết quả |
|---|---|
| Ví/ATM/Visa đủ tiền | Trừ số dư một lần, PAID |
| Ví/ATM/Visa thiếu tiền | 1001, CANCELLED, hoàn kho một lần |
| Thẻ bị khóa/hết hạn | 1010/1011 (mã mock), CANCELLED |
| Sai OTP | Hiển thị lỗi, giữ giao dịch chờ |
| Hủy giao dịch | 1006 (mock), CANCELLED |
| Sau 15 phút | 1005 (mock) khi mở lại/đối soát, CANCELLED |
| Callback thất bại | Về cửa hàng, bấm Kiểm tra kết quả để đối soát |
| Gửi lại cùng giao dịch | Không trừ tiền hoặc hoàn kho hai lần |

Không xóa mock_payment.sqlite3 nếu còn giao dịch chờ; đây là DB riêng chứa số dư và giao dịch. Không chuyển mode khi có đơn đang chờ thuộc mode cũ.

## 5. Test

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q tests/test_mock_gateway.py tests/test_official_gateway.py
cd frontend-ecommerce
node --test tests/gatewayApi.test.mjs
npm run build
```

Các test mock dùng DB tạm, không gọi API nhà cung cấp. Chạy kiểm thử tại máy trước khi demo. Bản này dùng endpoint loopback cố định; Docker production và triển khai Internet không nằm trong phạm vi mock.
