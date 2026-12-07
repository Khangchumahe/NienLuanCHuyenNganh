# AURA — Bản tích hợp catalog + Stylist (chưa merge)

Trang chủ, danh mục, tìm kiếm, chi tiết sản phẩm, biến thể và Stylist gọi API Flask thật qua proxy Vite. Không có API key ở React; không thay dữ liệu lỗi bằng mock. Catalog dùng giá ưu đãi và giá gốc từ SQLite, tồn kho của từng SKU, bảng size thật. Trang Stylist có link mở sản phẩm và chuyển ID sản phẩm từ trang chi tiết. Các trang giao dịch, login, giỏ hàng, yêu thích, hồ sơ và runway vẫn là prototype; không thể đặt hàng thật từ catalog mới. Giao diện trang chủ/catalog/detail được bố trí lại theo style AURA, các file UI cũ vẫn được giữ. Chưa merge GitHub.

## Chạy demo trên Windows

Nếu đã seed 150 sản phẩm và đang dùng DB demo trong terminal backend cũ, chạy lại `python app.py` trong terminal đó (không đổi AURA_DB_PATH). Nếu dùng terminal mới, tạo database demo riêng:

```powershell
cd D:\NienLuan_origin
$env:APP_ENV = 'development'
$env:AURA_DB_PATH = Join-Path $env:TEMP ('aura-ui-demo-' + (Get-Date -Format yyyyMMdd_HHmmss) + '.sqlite')
$env:CHATBOT_MODE = 'rules'
$env:DISABLE_ORDER_EXPIRY_SCHEDULER = '1'
python -c "from database.db import ensure_schema; ensure_schema()"
python seed_products.py --db "$env:AURA_DB_PATH" --no-html
python app.py
```

Dừng Vite cũ bằng Ctrl+C. Giải nén ZIP mới vào thư mục riêng, tìm thư mục chứa `package.json`, mở terminal thứ hai tại đó:

```powershell
npm ci
node --test tests/catalogApi.test.mjs
npm run build
npm run dev
```

Mở http://127.0.0.1:5173/ và /#/catalog. Không công khai Vite dev server; audit đã báo lỗ hổng Vite/esbuild, không tự nâng major bằng npm audit fix --force ngay trước demo. Dependency/lockfile giữ nguyên. Bản này đã qua unit test adapter (6 test) và kiểm tra cú pháp JS/JSX; chưa build hoặc kiểm tra trình duyệt kết nối Flask thực tế. Cần kiểm thử local.

## Kiểm thử demo

- GET http://127.0.0.1:5000/api/health -> success true.
- Catalog: 150 sản phẩm đã publish (nếu seed đúng), 6 danh mục; lọc Áo Nam và tìm Oxford.
- Chi tiết Áo Sơ Mi Nam Oxford Đen: 379.000đ; size S / SKU DEMO-AO-NAM-01-S / 13 chiếc; chọn S rồi Hỏi Stylist.
- Stylist trả tồn kho từ backend, có link chi tiết với câu hỏi gợi ý sản phẩm. Chế độ rules không phải Gemini live.
- Dừng Flask và tải lại trang catalog: báo lỗi/thử lại, không hiển thị mock như thật.

## Bản vá tùy chọn lỗi câu hỏi ngoài phạm vi (chỉ trên bản demo tách biệt)

Ảnh người dùng cho thấy "Giá vàng hôm nay sao" bị phân loại như tìm quần áo. `backend_patches/demo_scope.patch` bổ sung nhận dạng hẹp câu hỏi giá vàng/thời tiết độc lập trong rules mode; chưa sửa nhánh đang thực nghiệm. Không áp dụng trên thư mục U3.5, vì thay đổi services/*.py làm đổi generation signature. Bản vá chưa qua pytest hoặc smoke test trên backend thật. Dùng worktree riêng ở commit 88aac184343f2d365327f9f9e4c6400a36df7edf nếu muốn thử trước demo. Dừng Flask cũ, chạy từ terminal backend (vẫn dùng Python đã cài dependency):

```powershell
cd D:\NienLuan_origin
git fetch origin chatgpt/development
git worktree add --detach D:\NienLuan_demo_scope 88aac184343f2d365327f9f9e4c6400a36df7edf
cd D:\NienLuan_demo_scope
# Thay đường dẫn patch bằng đường dẫn thực trong ZIP vừa giải nén
$patch = 'D:\Downloads\AURA_UI_Catalog_API\frontend-ecommerce\backend_patches\demo_scope.patch'
git apply --check "$patch"
# Chỉ chạy tiếp nếu check thành công
git apply "$patch"
$env:APP_ENV = 'development'
$env:AURA_DB_PATH = Join-Path $env:TEMP ('aura-scope-demo-' + (Get-Date -Format yyyyMMdd_HHmmss) + '.sqlite')
$env:CHATBOT_MODE = 'rules'
$env:DISABLE_ORDER_EXPIRY_SCHEDULER = '1'
python -c "from database.db import ensure_schema; ensure_schema()"
python seed_products.py --db "$env:AURA_DB_PATH" --no-html
python app.py
```

Kiểm tra lại câu giá vàng; kiểm tra câu tìm áo màu vàng hoặc tư vấn mặc gì theo thời tiết không bị chặn nhầm. Bản vá không phải bộ phân loại ngoài phạm vi đầy đủ, không thay đổi luồng Gemini. Không commit/apply vào checkout gốc trong khi còn resume U3.5. Giữ toàn bộ checkpoint/cache/JSON và source cũ; hoàn thiện guardrails tại vòng V sau khi kết thúc cohort hoặc pin worktree thực nghiệm.
