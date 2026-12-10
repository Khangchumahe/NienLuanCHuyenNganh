# Sandbox thanh toán chính thức

Không sử dụng production, không có tiền thật; bộ simulator cũ vẫn hoạt động.
Chỉ bật trên DB demo riêng, APP_ENV=development, FLASK_DEBUG=0.
Các API adapter dùng HTTPS host test cố định, không dùng URL do khách nhập.
Tạo giao dịch bằng số tiền SQLite, một định danh duy nhất mỗi đơn; QR render SVG cục bộ từ dữ liệu provider, không gửi qua dịch vụ QR bên thứ ba. Nếu provider không trả QR thì mở trang provider.

## VNPay Sandbox trên localhost

Trong `.env` của Flask, dùng `APP_ENV=development`, `AURA_GATEWAY_ENABLED=1`, `AURA_VNPAY_LOCAL_ONLY=1` và `AURA_GATEWAY_FRONTEND_URL=http://127.0.0.1:5173`. Điền `AURA_VNPAY_TMN_CODE` và `AURA_VNPAY_HASH_SECRET` của Sandbox. Có thể để `AURA_GATEWAY_CALLBACK_BASE` trống. Chạy `python app.py` (cổng 5000) và React (cổng 5173). Chế độ này không dùng relay hay tunnel.

Trang thanh toán mở ở tab riêng. Nếu VNPay cho phép Return URL localhost, Flask nhận phản hồi ở `http://127.0.0.1:5000/payment/gateway/return/vnpay` và đưa trình duyệt về đơn hàng. Riêng trong chế độ Sandbox localhost, khi phản hồi Return xác nhận thành công, Flask kiểm tra chữ ký, merchant, mã tham chiếu, số tiền và mã giao dịch VNPay, rồi lưu kết quả xác thực. Trang đơn gọi API đối soát có đăng nhập để dùng kết quả này và cập nhật `PAID` ngay cả khi API QueryDR lỗi. Migration 012 bổ sung nơi lưu mã giao dịch đã xác thực. Return URL tự nó không cập nhật trạng thái đơn. Chế độ dùng địa chỉ HTTPS công khai tiếp tục dùng IPN hoặc QueryDR.

Nếu VNPay không quay về localhost, hãy mở tab đơn hàng AURA. Khi tab hiển thị, React tự gọi Flask đối soát qua QueryDR, tối đa 10 lần trong mỗi đợt kiểm tra. Nút **Kiểm tra thanh toán** vẫn dùng được. Nếu cả Return và QueryDR đều không có xác nhận hợp lệ, đơn vẫn chờ. Nút **Hủy đơn** cũng kiểm tra kết quả trước khi hủy hoặc hoàn kho. Chưa xác minh khả năng VNPay chấp nhận Return URL localhost với merchant cụ thể.

### Khi đơn vẫn chờ vì lỗi chữ ký QueryDR

Trên đúng đơn, bấm **Kiểm tra thanh toán** rồi tìm dòng `VNPay QueryDR diagnostics:` ở terminal Flask. Dòng này chứa mã kết quả, kiểu các trường và kết quả so khớp. Với mã 99, có thể có thêm mô tả lỗi ngắn của VNPay nếu vượt qua bộ lọc. Dòng này không ghi khóa, chữ ký, mã giao dịch hoặc dữ liệu thẻ. Có thể chia sẻ riêng dòng này để xác định định dạng phản hồi.

## VNPay Sandbox

VNPay luôn hiển thị trên trang chi tiết đơn chờ thanh toán của React. Sau khi IPN hoặc QueryDR xác nhận giao dịch thất bại, khách có thể chọn **Thử lại VNPay** ngay trên đơn đó. Hệ thống kiểm tra tồn kho, giữ hàng và tạo mã giao dịch VNPay mới. Nếu VNPay vẫn đang xử lý hoặc truy vấn chưa có kết luận, khách dùng **Kiểm tra kết quả sandbox** để tránh thanh toán trùng. Nếu nút bị khóa, đọc thông báo ngay bên dưới, cập nhật `.env` của Flask rồi khởi động lại Flask. React chỉ cung cấp VNPay và thẻ mô phỏng cho giao dịch mới. Những đơn đã mở giao dịch MoMo hoặc ZaloPay vẫn có thể đối soát.

1. Tại thư mục gốc, cài thư viện bằng `python -m pip install -r requirements.txt`. Sao chép `.env.example` thành `.env` nếu máy chưa có file này. Điền mã website test và HashSecret mới do VNPay cấp trong hai biến `AURA_VNPAY_*` bên dưới.
2. Chạy `python scripts/run_gateway_callback_proxy.py` trong một terminal. Tạo HTTPS tunnel đến cổng relay `5001`, ví dụ `ngrok http 5001`. Điền origin HTTPS vào `.env` và đăng ký IPN `https://TEN-MIEN-TEST/payment/gateway/ipn/vnpay` với VNPay. Return URL là `https://TEN-MIEN-TEST/payment/gateway/return/vnpay`. Nếu tunnel đổi tên miền, cập nhật cấu hình và IPN, rồi khởi động lại Flask.
3. Chạy `python app.py` ở thư mục gốc. Trong terminal khác chạy `cd frontend-ecommerce`, `npm ci` và `npm run dev`. Mở React tại `http://127.0.0.1:5173`, đăng nhập Customer, tạo đơn và chọn **Thanh toán VNPay Sandbox** trong chi tiết đơn.
4. Trên trang Sandbox, chọn NCB. Thẻ test thành công là `9704198526191432198`, tên `NGUYEN VAN A`, ngày phát hành `07/15`, OTP `123456`. Khi quay lại đơn hàng, nếu trạng thái vẫn là `PENDING_PAYMENT`, chọn **Kiểm tra kết quả sandbox** để gọi QueryDR.

```dotenv
APP_ENV=development
FLASK_DEBUG=0
AURA_GATEWAY_ENABLED=1
AURA_GATEWAY_CALLBACK_BASE=https://TEN-MIEN-TEST
AURA_GATEWAY_FRONTEND_URL=http://127.0.0.1:5173
AURA_VNPAY_TMN_CODE=
AURA_VNPAY_HASH_SECRET=
# Tùy chọn. Dùng IP của máy chủ merchant cho yêu cầu QueryDR khi chạy từ máy chủ riêng.
AURA_VNPAY_QUERY_IP=127.0.0.1
```

Ứng dụng dùng URL PAY 2.1.0 công bố tại `https://sandbox.vnpayment.vn/paymentv2/vpcpay.html`. Khóa chỉ đọc ở Flask. Mỗi đơn giữ một mã tham chiếu. Migration 010 bảo toàn giao dịch MoMo/ZaloPay đã lưu. Migration 011 lưu lịch sử các lần thử VNPay thất bại. IPN đã xác thực hoặc QueryDR có thể đánh dấu đơn `PAID`, hoặc hủy đơn và hoàn kho một lần khi VNPay xác nhận thất bại. Nếu hết 15 phút hoặc nhà cung cấp trả trạng thái chưa rõ, link cũ hết hiệu lực và đơn tiếp tục giữ kho để đối soát. Cổng hiện dùng cùng giới hạn nội bộ tối đa 50 triệu VND như các sandbox khác. Chạy test với một DB demo riêng để không ảnh hưởng tồn kho dùng chung.

[Tài liệu VNPay PAY](https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html) · [Thẻ test](https://sandbox.vnpayment.vn/apis/vnpay-demo/) · [QueryDR](https://sandbox.vnpayment.vn/apis/docs/truy-van-hoan-tien/querydr%26refund.html)

## Merchant MoMo/ZaloPay và callback
Lấy thông tin merchant TEST tại https://business.momo.vn và https://sbmc.zalopay.vn/home.
Cần HTTPS origin công khai thuộc quyền quản lý của bạn, reverse proxy chỉ cho phép:
- POST /payment/gateway/callback/momo
- POST /payment/gateway/callback/zalopay
- GET /payment/gateway/return/<order_id>
- GET /payment/gateway/ipn/vnpay
- GET /payment/gateway/return/vnpay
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
Sao chép HTTPS origin mà ngrok cấp vào AURA_GATEWAY_CALLBACK_BASE trong Terminal Flask. Không tunnel port 5000 hoặc 5173. Relay chuyển callback MoMo/ZaloPay và IPN/Return VNPay về Flask trên localhost:5000. Return cũ bỏ query và chuyển về React localhost:5173. Return VNPay chỉ chuyển hướng sau khi Flask xác thực chữ ký. Các API/auth/admin khác trả 404. Nếu dùng domain triển khai khác, dùng reverse proxy riêng theo mục đầu.
Playwright kiểm tra trạng thái thiếu cấu hình và sẵn sàng của nút VNPay trong React với phản hồi thử nghiệm. Các bài test tích hợp Flask kiểm tra chữ ký và đối soát mà không kết nối nhà cung cấp.
