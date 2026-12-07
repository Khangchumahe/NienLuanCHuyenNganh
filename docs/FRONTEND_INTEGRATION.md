# Tích hợp frontend — chatgpt/frontend

Nhánh tách từ chatgpt/development tại 84af61e02b66fd5a9b590963cde773290a37b76a. Không merge main, không áp dụng bản vá backend trong ZIP, không đổi source signature U3.5. Frontend được nhập vào frontend-ecommerce/, backend giữ cấu trúc gốc.

## Baseline

- ZIP chính xác: AURA_UI_Catalog_API.zip, SHA-256 9bc627bd560343d7b40ae93852a3542646e48cf7df38db1bae05df24e8f3af34, 73 files gồm source, lockfile và assets. Không chứa .env, node_modules, database hoặc key theo kiểm tra đường dẫn và mẫu bí mật phổ biến.
- Trạng thái cập nhật: import ZIP thành công tại bda38295220091a2c0c9e24521406d1c5903ab6b; remote xác nhận 73 file frontend. CI backend 47829575208 PASS. Không chạy lại script import trên thư mục đã có frontend.
- API localhost xác nhận 150 sản phẩm, 6 danh mục, Oxford Đen SKU S/M/L/XL 13/20/27/34. UI 5/8 PASS, 3 mục chưa xác nhận.

## Nhập bản đã kiểm thử

Tạo worktree riêng để không ảnh hưởng thư mục backend hiện tại. Trong PowerShell:

```powershell
cd D:\NienLuan_origin
git fetch origin chatgpt/frontend
git worktree add -b chatgpt/frontend D:\NienLuan_frontend origin/chatgpt/frontend
cd D:\NienLuan_frontend
.\scripts\import_frontend_catalog.ps1 -ZipPath "D:\Downloads\AURA_UI_Catalog_API.zip"
```

Script kiểm tra hash, nhánh, remote, worktree sạch và số file. Chỉ import frontend-ecommerce và cập nhật Changelog, commit/push fast-forward lên chatgpt/frontend. Không force push. Nếu lỗi, kiểm tra git status trước khi chạy lại; không xóa hay reset công việc của người dùng.

## Trình tự đầy đủ

1. UI.2: nhập baseline, npm ci, Node tests, npm build; hoàn tất lọc 6 danh mục, detail → Stylist, Stylist card → detail.
2. UI.3: auth register/login/me/logout, session cookies, CSRF; test lỗi và reload.
3. UI.4: giỏ theo variant ID, số lượng/tồn kho; test hết hàng và giá thay đổi.
4. UI.5: checkout, payment mô phỏng, ownership và idempotency; không thanh toán thật.
5. UI.6: hồ sơ, đơn hàng, yêu thích và chức năng khách hàng theo API thật; loại mock theo từng bước.
6. UI.7: review responsive/accessibility, security dependency audit, kiểm thử tích hợp và CI. Merge vào chatgpt/development chỉ sau khi xác nhận, không merge main tự động.

U3.5 được giữ nguyên và tiếp tục độc lập trên chatgpt/development. Bản vá giá vàng/thời tiết chỉ là tài liệu patch tùy chọn; không tự áp dụng trong import.

## Kiểm thử UI.2 sau import

- Frontend CI: Node 24, `npm ci`, `node --test tests/*.test.mjs`, `npm run build`. Workflow kiểm tra compile và adapter, không thay thế kiểm thử trình duyệt với Flask.
- Local: giữ Flask rules + DB demo đã seed, chạy Vite từ `D:\NienLuan_frontend\frontend-ecommerce`. Xóa từ khóa tìm kiếm trước khi lọc từng danh mục (kỳ vọng 25 sản phẩm mỗi nhóm, tổng 150). Chọn Oxford Đen size S, nhấn Hỏi Stylist, kiểm tra product_id và câu hỏi SKU được điền, gửi và đối chiếu 13 chiếc. Mở cuộc tư vấn mới, hỏi tìm áo sơ mi nam dưới 500k, mở thẻ gợi ý, đối chiếu ID và tên ở trang chi tiết. Ghi rõ PASS/FAIL/chưa xác nhận; không suy ra PASS từ mã nguồn.

UI.2: local 10/10 PASS theo xác nhận người dùng; CI frontend 47829877080, backend 47829876962 PASS. Chuyển UI.3, chưa merge.

## UI.3 — kiểm thử xác thực

- Dùng Flask rules và DB demo, không dùng database chính hoặc DB evaluation. Dùng email/mật khẩu thử nghiệm mới, không gửi mật khẩu/token trong log. React localhost 127.0.0.1:5173 qua Vite proxy.
- Đăng ký thành công, đăng ký trùng báo lỗi, đăng nhập sai bị từ chối, đăng nhập đúng hiển thị tên/email/role CUSTOMER từ /me. Reload giữ session nếu Flask secret còn nguyên; truy cập /account hoặc /profile khi chưa login chuyển /login, quay lại trang hợp lệ sau login. Logout POST kèm CSRF và /me sau logout 401; network failure không tự báo thành công. Kiểm tra localStorage không có password, token hoặc user; mock cart/order tạm khóa. Chạy node --test tests/*.test.mjs và npm run build; kiểm thử hồi quy UI.2. Không dùng tài khoản thật.

UI.3a: xem ma trận FRONTEND_BACKEND_MATRIX.md. Local log 6 tests/v2 key => cần xác minh commit và kiểm thử UI.3 lại. Không triển khai UI.4 trước khi xác nhận.

## UI.4 — Cart & Inventory

UI.3/UI.3a: 21/21 PASS tại 2e2db1d. Giỏ React chứa duy nhất product_id, variant_id, quantity, không dùng mock và không trừ tồn kho. GET /api/products/:id trước add; GET /api/products để đối chiếu giá/tồn kho trong giỏ, nút reload. Giới hạn 30 dòng/20 chiếc mỗi biến thể; lỗi mạng không báo giá xác nhận; giỏ chỉ local browser, không giữ hàng, không chia sẻ sang Flask. Checkout UI.5 chưa nối. Kiểm thử thêm S 2 chiếc (758000), thêm S 1 (1137000), M 1 (1516000); không vượt S13; XL tối đa20 dù tồn34; F5 giữ giỏ; cập nhật/xóa; lỗi backend; giá/tồn kho thay đổi chỉ thử bằng fixture hoặc DB demo riêng, không DB thực nghiệm. Kiểm thử hồi quy UI.2/3, Node 27 tests, build và CI.

## UI.5.1 — Checkout

UI.4 18/18 PASS, Node 27/27, CI PASS. Tạo đơn bằng POST /api/customer/checkout; request CUSTOMER + CSRF + variant_id/quantity + tên/phone/address, VIRTUAL_SANDBOX. Preflight catalog, xác nhận, receipt PENDING_PAYMENT, đọc lại GET /api/customer/orders/:id; không thanh toán. Không retry POST tự động; marker pending không chứa PII. Nếu không chắc kết quả, xem /customer, đối chiếu rồi mở khóa; không coi marker là server idempotency. Test trên DB demo riêng đã seed, dùng 1 chiếc S và thông tin thử nghiệm, kiểm tra tồn giảm 13→12 nếu ban đầu 13, tổng 379000, đọc lại đơn owner, đăng xuất/khác tài khoản bị từ chối; hủy đơn pending qua Flask để hoàn kho, tránh tạo nhiều đơn pending (backend mặc định tối đa 3). Không dùng DB eval hoặc production; không gửi token/mật khẩu. UI.5.2 sẽ triển khai payment simulator, status/cancel; cần xem xét recovery transaction code (không có ở owner detail). Node dự kiến 38 tests, build/CI và browser trước bước tiếp theo.

## UI.5.2 — Payment simulator

UI.5.1 20/20 PASS. Backend contract mới trên frontend branch: owner GET /api/customer/orders/:id trả payment pending reference tối thiểu, không trả khóa/checksum; null khi không pending. Chạy Flask từ D:\\NienLuan_frontend, dùng DB demo riêng (APP_ENV=development, CHATBOT_MODE=rules, seed 150); không dùng DB evaluation. Tạo đơn, mở chi tiết, F5 vẫn có TRX. Chọn thẻ/ví mẫu backend; OTP sai và thẻ decline giữ pending/kho đã trừ, sau đó hủy hoặc thanh toán. Thanh toán thành công PAID không trừ kho thêm; hủy pending CANCELLED hoàn kho đúng một lần. Kiểm thử owner/nonowner, CSRF, mẫu credit/ATM/wallet, reload, không lưu OTP/thẻ, lỗi mạng read-back. 49 Node tests và 3 pytest mới; chờ CI/local. Không gọi ZaloPay/MoMo thật.

## Browser automation

Xem docs/BROWSER_E2E.md. Từ UI.5.2 ưu tiên E2E thật và CI; giữ các kết quả thủ công đã xác nhận trước đây. Không đánh dấu những mục không được assert.

UI.6.1: profile CUSTOMER cập nhật full_name/phone qua PATCH /api/customer/profile, đọc lại /me trước success, giữ email/ID/role chỉ đọc. 55 Node tests dự kiến, 9 E2E scenario, CI. Không yêu cầu checklist thủ công dài.

UI.6.2: React /order GET danh sách owner, link detail/payment/cancel, không lưu order vào localStorage; 61 Node tests dự kiến và 10 E2E. Chờ CI/local.

UI.6.3: yêu thích theo CUSTOMER qua GET/PUT/DELETE /api/customer/favorites, nút ở catalog/detail, danh sách /wishlist; read-back, no storage, 69 Node tests dự kiến, 11 E2E. Chờ kiểm thử.

UI.6.3 đã PASS 11/11 E2E local/CI. Quy trình mới: CI gate từng commit, local tổng hợp tại mốc tích hợp qua scripts/run_all_tests.py. Xem docs/FULL_REGRESSION.md. Không bỏ giai đoạn hay sửa kết quả cũ.

Checkout: cart hiển thị riêng đơn PENDING_PAYMENT theo owner từ API, không tự thêm hàng đã giữ kho trở lại giỏ; link resume, không redirect Flask. Chờ CI.
