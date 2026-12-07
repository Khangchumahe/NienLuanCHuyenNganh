# MoMo / ZaloPay sandbox chính thức (opt-in)

Không sử dụng production, không có tiền thật; bộ simulator cũ vẫn hoạt động.
Chỉ bật trên DB demo riêng, APP_ENV=development, FLASK_DEBUG=0.
Các API adapter dùng HTTPS host test cố định, không dùng URL do khách nhập.
Tạo giao dịch bằng số tiền SQLite, một định danh duy nhất mỗi đơn; QR render SVG cục bộ từ dữ liệu provider, không gửi qua dịch vụ QR bên thứ ba. Nếu provider không trả QR thì mở trang provider.

## Merchant và callback
Lấy thông tin merchant TEST tại https://business.momo.vn và https://sbmc.zalopay.vn/home.
Cần HTTPS origin công khai thuộc quyền quản lý của bạn, reverse proxy chỉ cho phép:
- POST /payment/gateway/callback/momo
- POST /payment/gateway/callback/zalopay
- GET /payment/gateway/return/<order_id>
Không public toàn bộ Flask dev server, không bật debugger, không mở DB/admin API ra Internet.
Provider có thể yêu cầu đăng ký callback/redirect URL. Nếu không nhận callback, nút Kiểm tra kết quả gọi query API server-to-server. Máy quét dùng test app/tài khoản sandbox; return localhost chỉ dùng được trên máy chạy React.

PowerShell tại D:\NienLuan_frontend, giữ AURA_DB_PATH demo:
```powershell
python -m pip install -r requirements.txt
$env:APP_ENV = "development"
$env:FLASK_DEBUG = "0"
$env:AURA_GATEWAY_ENABLED = "1"
$env:AURA_GATEWAY_CALLBACK_BASE = Read-Host "HTTPS origin cua callback proxy"
$env:AURA_GATEWAY_FRONTEND_URL = "http://127.0.0.1:5173"
$env:AURA_MOMO_PARTNER_CODE = Read-Host "MoMo TEST partnerCode"
$env:AURA_MOMO_ACCESS_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "MoMo TEST access key" -AsSecureString)).Password
$env:AURA_MOMO_SECRET_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "MoMo TEST secret key" -AsSecureString)).Password
$env:AURA_ZALOPAY_APP_ID = Read-Host "ZaloPay TEST app ID"
$env:AURA_ZALOPAY_KEY1 = [System.Net.NetworkCredential]::new("", (Read-Host "ZaloPay TEST key1" -AsSecureString)).Password
$env:AURA_ZALOPAY_KEY2 = [System.Net.NetworkCredential]::new("", (Read-Host "ZaloPay TEST key2" -AsSecureString)).Password
python app.py
```
Có thể cấu hình chỉ một nhà cung cấp; không nhập khóa thật hoặc commit khóa.
Các biến AURA_* tách riêng SECRET_KEY/ZALOPAY_KEY1/KEY2 của simulator.
Migration 009 thêm gateway_attempts và trigger; backup DB cũ trước migration qua ensure_schema. Không reseed.
Tạo đơn mới, mở chi tiết → Cổng thanh toán sandbox chính thức → tạo QR / thanh toán → chuyển đến provider → quay lại → kiểm tra kết quả. Chỉ PAID khi callback HMAC hoặc query server xác nhận ID/số tiền.
Mỗi đơn chỉ mở một attempt. Nếu timeout, bị từ chối, hết hạn hoặc không rõ kết quả, giữ khóa và tồn kho cho tới khi đối soát; chưa có luồng giải phóng thất bại/hủy/hoàn tiền provider. Không dùng simulator để xử lý đơn này, không xóa DB record. Admin/Staff vẫn được giao hàng cho đơn đã xác nhận, không thể hủy/hoàn tiền tự động. Không thử nhiều lần tạo đơn nếu merchant chưa sẵn sàng.
Chưa kiểm thử mạng thật; tests mock transport độc lập, không gọi nhà cung cấp. Đây là candidate cho demo sandbox, chưa production.

Tài liệu: https://developers.momo.vn/v3/docs/payment/api/wallet/onetime/ ; https://developers.momo.vn/v3/docs/payment/api/payment-api/query/ ; https://docs.zalopay.vn/docs/specs/order-create/ ; https://docs.zalopay.vn/vi/docs/specs/order-query/ ; https://docs.zalopay.vn/docs/developer-tools/knowledge-base/callback/

## Bổ sung tương thích
ZaloPay sử dụng form-encoded transport và nếu không trả qr_code, tạo QR từ chính order_url theo hướng dẫn Dynamic QR: https://docs.zalopay.vn/vi/docs/guides/payment-acceptance/qrcode/dynamic-qr/ . MoMo không tự tạo QR khi qrCodeUrl thiếu. Callback ZaloPay type=1, HMAC key2; MoMo kiểm tra IPN fields và HMAC. Runner test loại bỏ env merchant. Nếu cấu hình merchant bị tắt hoặc đổi, không hiện QR/link cũ; khôi phục merchant ban đầu để đối soát. Không giả lập QR.

## Chạy callback relay trên Windows
Trong Terminal riêng (đã cài requirements):
```powershell
cd D:\NienLuan_frontend
python scripts/run_gateway_callback_proxy.py
```
Tạo HTTPS tunnel chỉ tới port 5001, ví dụ ngrok với tài khoản của bạn:
```powershell
ngrok http 5001
```
Sao chép HTTPS origin mà ngrok cấp vào AURA_GATEWAY_CALLBACK_BASE trong Terminal Flask. Không tunnel port 5000 hoặc 5173. Relay chỉ forward hai callback POST về localhost:5000; return GET chuyển về React localhost:5173, bỏ toàn bộ query. Các API/auth/admin khác trả 404. Nếu dùng domain triển khai khác, dùng reverse proxy riêng theo mục đầu.
Playwright thêm hai scenario momo_hosted_gateway_mock và zalopay_hosted_gateway_mock, kiểm tra QR SVG, hosted href, resume, ẩn simulator và query PAID từ Flask/SQLite với transport synthetic riêng trong child process. Không click/scan QR fixture, không kết nối nhà cung cấp, không đánh đồng với live sandbox.
