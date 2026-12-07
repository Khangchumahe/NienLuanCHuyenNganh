# Kiểm thử tổng hợp AURA — mốc tích hợp

Từ UI.6.3, người dùng không cần chạy lại local mỗi commit. Giữ ba workflow CI hiện có chạy tự động theo phạm vi trước đây; kiểm tra kết quả của chính commit trước khi đóng giai đoạn. Mỗi chức năng mới thêm test vào bộ hiện có. Không bỏ assertions hay đánh dấu kết quả chưa chạy.

## Chạy một lệnh ở mốc lớn

Yêu cầu Python, Node, dependencies và Chromium đã cài. Lần đầu hoặc khi dependencies đổi:

```powershell
python -m pip install -r requirements-dev.txt -r requirements-e2e.txt
python -m playwright install chromium
cd frontend-ecommerce
npm ci
cd ..
```

Tại root worktree:

```powershell
python scripts/run_all_tests.py
```

Thêm `--headed` nếu muốn quan sát Chromium. Không cần chạy Flask/Vite thủ công. Sáu bước:

1. Toàn bộ pytest với fixture SQLite riêng.
2. Biên dịch toàn bộ Python source được Git theo dõi, không duyệt virtualenv.
3. Toàn bộ Node tests (tự tìm tests/*.test.mjs).
4. Offline generation smoke 10 mẫu, results riêng.
5. Dry-run generation 10 mẫu, results riêng.
6. Production Vite build + Playwright toàn bộ scenario, Flask/SQLite tạm riêng.

Mọi bước chạy và ghi log độc lập; failure không tự bỏ các bước sau. Exit 0 chỉ khi cả 6 bước PASS và không runner error. E2E kiểm tra report và commit. Báo cáo tổng hợp ở `artifacts/test-suite/<run>/report.json`, kèm log và thư mục con `browser-e2e/`, RAG smoke. Không đếm 6 bước thành 6 testcase, không suy diễn PASS toàn bộ yêu cầu nghiệp vụ. Report có commit và tracked dirty flag; không phải hash toàn bộ working tree.

Không gọi Gemini/Ollama thật, không dùng production DB, không resume U3.5. Eval smoke lưu riêng, không ghi kết quả nghiên cứu vào evaluation/results. E2E chỉ dùng Chromium rules mode và thanh toán mẫu; không thay thế nghiên cứu chất lượng LLM hoặc kiểm tra thẩm mỹ. Cổng 5500/5517 phải rảnh. Không chạy hai runner E2E song song trên cùng máy.

## CI

Workflow Full Regression Suite chạy khi script tổng hợp/workflow thay đổi và hỗ trợ workflow_dispatch khi có sẵn trên default branch. Không merge main để kích hoạt dispatch. Ba workflow hiện có vẫn là gate theo commit, tránh lặp bộ tổng hợp đầy đủ ở mọi commit. Khi cần kết quả mốc, chạy bộ tổng hợp ở local hoặc workflow được phép trên nhánh hiện tại. Không coi queued/in_progress là PASS. Không bắt buộc local ở từng bước UI.6.4/UI.7; kiểm tra local tổng hợp tại mốc tích hợp lớn trước review/merge. Việc tiếp tục từng giai đoạn vẫn cần kết quả CI, không thực thi nền trong chat.

## Baseline

UI.6.3: 11/11 E2E Windows PASS, 0 runner errors, 36.110s tổng scenario; CI backend/frontend/browser PASS tại 872ff6e. Kết quả lịch sử được giữ nguyên. Runner tổng hợp mới cần CI xác nhận.

### Fixture chữ ký webhook

Runner dùng cùng khóa mô phỏng công khai như tests/conftest.py (`pytest-zalopay-key1`, `pytest-zalopay-key2`, `pytest-momo-secret`) để test HMAC độc lập đúng contract. Lần tổng hợp đầu 5/6 do khóa test lệch; không thay đổi validation chữ ký. CI mới cần xác nhận. Không yêu cầu local lặp lại ở từng commit.

UI.8: mốc docs/INTEGRATION_READINESS.md kích hoạt Full Regression trên frontend branch; không cần merge main. Chờ CI mới, giữ báo cáo cũ.
