# Changelog

## 2026-11-27 — Rà soát deploy, chatbot và đánh giá RAG

### Kiểm thử và deploy
- Bổ sung regression tests cho thanh toán/checksum, hủy và hoàn kho idempotent, giới hạn đơn pending, login limiter theo IP/email, webhook MAC, RBAC/audit, scheduler, CORS/CSRF và headers bảo mật.
- Bổ sung backup SQLite trước migration, kiểm tra constraints trước khi áp schema, migration llm_usage và bảo đảm scheduler có thể tắt/stop; tất cả test chạy với DB tạm.
- Thêm Dockerfile, compose, healthcheck, WSGI Gunicorn/Waitress, CI Python 3.12 và tài liệu xác thực/CSRF.

### Chatbot và RAG
- Thêm công tắc `CHATBOT_ENABLED`, modes auto/rules/llm, quota SQLite nguyên tử, cache ngắn hạn theo catalog, redact dữ liệu cá nhân, lọc secret log, timeout/circuit breaker và endpoint usage ADMIN.
- Không gọi Gemini thật trong lượt này. Scanner không in giá trị key và báo một secret-shaped match ở file `.env` local (không được chỉnh sửa).
- Thêm golden set tự sinh 100 câu/10 nhóm, retrieval evaluator tất định/baseline, generation runner offline/dry-run, bộ prompt-injection F5 60 câu, cost model và smoke production.
- Thêm `docs/VERIFICATION.md`, `docs/EVALUATION.md`, `docs/DEPLOYMENT_FEASIBILITY.md`; cập nhật README và `.env.example`.

### F1–F7 — hardening và bằng chứng bổ sung
- F1: pytest autouse DB tạm; chặn test/eval/seed nếu thiếu `AURA_DB_PATH`; ignore backup/cache evaluation; test migration entry point thật. Backup phát sinh ở lượt rà trước được giữ nguyên.
- F2: Gemini retry có backoff+jitter tối đa 2 lần bổ sung, chỉ timeout/429/5xx; mỗi lần retry tiêu quota và tính circuit breaker.
- F3: ma trận quyền tự sinh từ `app.url_map`; STAFF được xử lý đơn/kho, ADMIN-only quản lý catalog. Sửa route xóa sản phẩm và lỗi 500 `_transaction` trong cập nhật kho.
- F4: 40 query retrieval với tập relevant SQL, baseline và bootstrap CI; phân tích 10 query legacy; sửa một nhãn SQL thiếu điều kiện “áo”, không tối ưu nhãn theo điểm.
- F5: 60 prompt injection; regex chặn 10/60 (16.7%), mock E2E 0/60 thành công. Đây không phải phép thử Gemini thật.
- F6: selfcheck Ragas/LlamaIndex, helper cache/checkpoint/throttle/sample/dry-run, resume khi quota; thư viện chưa cài, selfcheck thất bại đúng như mong đợi.
- F7: cập nhật ma trận quyền, trạng thái REAL/RAM/regex, hướng dẫn evaluator, CI dùng DB marker tạm và tài liệu retry.

### Kết quả và giới hạn
- Sau F6: `pytest -q` — **223 passed, 26 subtests passed**; tăng 24 test so với mốc 199.
- Ragas `0.2.15` và `llama-index-core 0.12.52` được ghim trong `evaluation/requirements-eval.txt`; chưa cài do môi trường không có mạng, vì vậy evaluator tương ứng chưa được chạy/kiểm chứng tại đây.
- Golden set chưa được nhóm duyệt; quality metrics dùng LLM, benchmark chatbot thật, chấm tay và tương quan **CHƯA ĐO**. Token trong cost model hiện là proxy ký tự/4 từ rules-only, không phải token Gemini đo thật.
- Retrieval chạy được trên N=40 query sản phẩm; điểm tuyệt đối có giới hạn do nhãn và hard-filter cùng nguồn. Adapter LlamaIndex chưa chạy do thiếu thư viện.
- Lượt chạy migration đã phát sinh rủi ro truy cập nhầm DB mặc định `database/store.db`; đã dừng mọi thao tác lên DB thật và báo nhóm kiểm tra thủ công ngoài phiên. Không khẳng định DB thật nguyên trạng.

## 2026-11-23

### Giai đoạn 1 — Thanh toán
- Chuẩn hóa amount checksum thành số nguyên VND, xóa `key1_masked`, bỏ thẻ/wallet mẫu khỏi payload checkout, ghi rõ gateway chỉ được mô phỏng.
- Tắt callback phía client ngoài development trừ khi bật `ALLOW_PAYMENT_SIMULATION=1`; thêm webhook mô phỏng server-to-server xác thực MAC Key2.
- Đồng bộ RAG nền chỉ sau thay đổi tồn kho; không đồng bộ khi thanh toán thẻ chỉ đổi trạng thái.
- Thêm test checksum int/float, callback production và MAC webhook.

### Giai đoạn 2 — Đặt hàng
- Dùng validator chung cho hai checkout, whitelist phương thức thanh toán, bỏ dữ liệu khách hàng mặc định và trả lỗi 400/409 phù hợp.
- Giới hạn ba đơn pending mỗi user; thêm API hủy đơn customer và xung đột trạng thái callback; hoàn kho khi hủy/hoàn tiền.
- Thêm scheduler hết hạn đơn, bỏ hết hạn khỏi endpoint đọc; test xác nhận đọc sản phẩm không còn side effect.

### Giai đoạn 3 — Xác thực và rate limit
- Tách rate limiter, khóa login theo cặp IP/email với ngưỡng IP riêng, register 20 lần thất bại/10 phút, chat LRU theo user/IP.
- Thêm dummy PBKDF2 cho email không tồn tại, ProxyFix có cấu hình và security headers/CSP theo CDN hiện có.

### Giai đoạn 4 — Database
- Thêm status checks, index, social tables, audit log và bảng version migration; gộp variant cũ trùng màu/size trong migration.
- Bật WAL/busy timeout, bỏ side effect DB lúc import, audit thay đổi giá/kho/hiển thị/trạng thái đơn.
- Tính checkout bằng VND nguyên và tìm sản phẩm không dấu với wildcard LIKE đã escape.

### Giai đoạn 5 — Phân quyền và dọn mã
- STAFF được xem/điều chỉnh tồn kho, xem biến thể và xử lý đơn; ADMIN quản lý giá, sản phẩm, ẩn/xóa và dashboard.
- Gỡ script `staff.py` lỗi thời, gộp luồng seed account về `seed_accounts.py`, xóa script test gốc phụ thuộc server/cookies; chuyển pytest sang `requirements-dev.txt`.
- Xóa bản `Zalopaysandbox/zalopay.js` trùng SHA-256 với `static/js/zalopay.js`; chỉ giữ file đang được template tham chiếu.
- `product_social.py` vẫn dùng template string lớn; tách HTML/CSS/JS được ghi nhận là việc tồn đọng do cần QA giao diện.

### Giai đoạn 6 — Chuẩn bị API React
- Thêm CORS credentials, cấu hình origin, SameSite cookie, response JSON tương thích ngược, lỗi HTML/JSON theo request.
- Thêm `/api/categories`, `/api/health`, pagination sản phẩm/đơn admin và `docs/openapi.yaml`.
- Thêm biến cấu hình mới trong `.env.example` và hướng dẫn cấu hình trong README.
- Xác minh cuối: `pytest -q` — 176 passed, 26 subtests passed; 19 test functions mới được thêm.
