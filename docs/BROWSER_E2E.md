# Kiểm thử trình duyệt tự động (E2E)

Chạy trên Windows PowerShell tại worktree `D:\NienLuan_frontend`:

```powershell
git pull --ff-only origin chatgpt/frontend
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium
cd frontend-ecommerce
npm ci
cd ..
python scripts/run_browser_e2e.py
```

Cần Python đã cài requirements.txt và Node.js. Nếu muốn thấy trình duyệt, thêm `--headed`. Chạy lại chỉ cần lệnh cuối. Không cần chạy Flask/Vite bằng tay, không cần đóng server demo 5000/5173; runner dùng cổng 5500/5517, từ chối nếu đã có process dùng cổng. Tạo DB/ảnh tạm, dọn process và DB khi xong. Chạy trực tiếp, không chạy qua pytest vì conftest cấm socket. Không dùng dữ liệu hoặc thông tin thật.

8 kịch bản nghiệp vụ độc lập về browser context; chung DB mới trong mỗi lần chạy, không chạy song song. Có đăng ký/login qua API để chuẩn bị fixture cho payment; riêng auth scenario thao tác form thật. Test kiểm tra response HTTP, DOM, SQLite stock, dùng rules không gọi Gemini. Thẻ/OTP chỉ lấy fixture test. Không đo chất lượng LLM, không tự suy diễn coverage toàn bộ bảo mật/UX/accessibility. Không có kiểm thử đa trình duyệt ở vòng này.

Báo cáo `artifacts/e2e/<run>/report.json`, log build/Flask/Vite, PNG nếu thất bại. Exit code 0 chỉ khi 8/8 pass. GitHub Actions Browser E2E chạy sau push và lưu artifact 14 ngày. Test không thay thế pytest và Node tests. Mục chưa có assertion phải ghi chưa xác nhận. Khi fail gửi report.json hoặc log; không cần nhập lại từng testcase.

**Trạng thái**: runner mới được thêm, cần kết quả CI thực tế. Không sửa hoặc bỏ assertion để hợp thức hóa PASS.

Báo cáo thêm git_commit, headed, runner_errors; lỗi setup/cleanup được tách khỏi số scenario fail nhưng vẫn trả exit code khác 0. Stylist dùng tên nhóm, kiểm tra representative ID và tên/giá cụ thể từ API detail.

UI.6.1: thêm customer_profile; tổng 9 scenario, exit 0 chỉ khi 9/9 PASS và 0 runner errors. Kiểm tra PATCH, CSRF, cập nhật SQLite, reload, identity/role không đổi, optional phone, anonymous và giả ID. Kết quả baseline UI.5.2 8/8 PASS local và CI.

UI.6.2: customer_order_history, tổng 10 scenario; kiểm tra empty list, thứ tự server, PAID/PENDING/CANCELLED, reload, resume, history, owner isolation. UI.6.1 9/9 PASS local/CI.

UI.6.3: customer_favorites, 11 scenario; xác minh thêm/bỏ, CSRF, relogin/reload, tài khoản khác, duplicate PUT và SQLite, không localStorage. UI.6.2 10/10 PASS local/CI.

Từ UI.6.3: xem docs/FULL_REGRESSION.md, chạy một lệnh tổng hợp tại mốc tích hợp. CI từng commit vẫn chạy; không yêu cầu local mỗi giai đoạn.

UI.6.4 và UI.7: reviews + dashboard/system + staff order + admin catalog/inventory, tổng 15 scenario dự kiến. Chờ CI.

UI.8 candidate: responsive_smoke viewport 390px, 16 scenario. Chờ CI và UX review.

Manual-entry payment: E2E nhập thẻ/expiry/CVV/phone/OTP qua form, kiểm tra sai CVV/hạn/OTP, card ngoài fixture bị chặn, cả hai ví, không redirect. Tổng 16 scenario, 85 Node tests dự kiến. Chờ CI.

Checkout UX: checkout_navigation_resume xác minh điều hướng catalog/cart, đơn pending vẫn có, F5, cart mới giữ nguyên sau thanh toán đơn cũ. 18 scenario dự kiến, chờ CI.
