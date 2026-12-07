# Tích hợp frontend — chatgpt/frontend

Nhánh tách từ chatgpt/development tại 84af61e02b66fd5a9b590963cde773290a37b76a. Không merge main, không áp dụng bản vá backend trong ZIP, không đổi source signature U3.5. Frontend được nhập vào frontend-ecommerce/, backend giữ cấu trúc gốc.

## Baseline

- ZIP chính xác: AURA_UI_Catalog_API.zip, SHA-256 9bc627bd560343d7b40ae93852a3542646e48cf7df38db1bae05df24e8f3af34, 73 files gồm source, lockfile và assets. Không chứa .env, node_modules, database hoặc key theo kiểm tra đường dẫn và mẫu bí mật phổ biến.
- Trạng thái hiện tại: tạo nhánh và tài liệu; chờ import ZIP bằng script trên máy người dùng. Không coi là đã push mã nguồn UI trước khi xác minh commit import.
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
