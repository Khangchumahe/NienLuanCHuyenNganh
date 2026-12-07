# Rà soát sẵn sàng tích hợp AURA — 07/12/2026

## Phiên bản và phạm vi

- Backend thực nghiệm đóng băng: `84af61e02b66fd5a9b590963cde773290a37b76a` (`chatgpt/development`).
- Main giữ nguyên `4ae13be052cc8269e2aa57152dcdcab29a665906`.
- Nhánh `chatgpt/frontend`: UI.1–UI.7 đã viết, UI.8 responsive smoke và kiểm thử tổng hợp đang xác minh. Không gắn nhãn hoàn tất trước khi CI xanh. So sánh tại 4f402fc: ahead 26, behind 0; ngoài frontend, các thay đổi là tài liệu, workflow, runner/test và customer_portal.py (owner pending payment metadata); không thay source RAG, seed hay evaluator. Không merge.

## Bằng chứng

- Baseline 3769c65: CI Full Regression 47850693317 6/6, 532 pytest + 26 subtests, 69 Node, 11 E2E.
- UI.6.4/7: tại 4f402fc, backend và frontend CI PASS, 14/16 E2E; 3 kịch bản quản trị PASS. Lỗi review selector sau reload và mobile session fixture đang sửa; workflow mới phải xác nhận. Không coi 80 Node/16 E2E dự kiến là đã pass nếu không có log.
- E2E chạy Chromium, rules mode, DB tạm, thanh toán mô phỏng. Không đo chất lượng Gemini, không kiểm thử ngân hàng thật hay production.
- Mốc cuối: `python scripts/run_all_tests.py` tại worktree frontend; kiểm tra report.json, commit, 6/6, zero runner errors. Kiểm tra thẩm mỹ/UX trên thiết bị thật trước nghiệm thu.

## Rà soát backend sơ bộ (V chưa đóng)

| Hạng mục | Bằng chứng/giới hạn | Việc cần làm trước production |
|---|---|---|
| Phân quyền/session/CSRF | Backend guards; tests owner/customer/admin/staff. | Kiểm tra deployment HTTPS, cookie secure, proxy/CORS, quyền tài khoản. |
| Checkout | Transaction SQLite, check stock, HMAC, duplicate payment/cancel tests. | Server idempotency tạo đơn; đa tab/thiết bị; đối soát; scheduler expiry trong triển khai. |
| Rate limiter | services/rate_limit.py là in-process OrderedDict, RLock. | Shared limiter nếu đa worker/instance; kiểm thử tải. |
| PII/guardrails | Regex redaction, owner check, budget SQLite. | Kiểm tra bypass, thứ tự sanitizer/verifier/cache; không tuyên bố tuyệt đối. |
| RAG sync | ProductCatalogService enqueue refresh best-effort; reindex Admin. | Thử failure/retry, độ trễ consistency và kiểm tra sau restart. |
| Giá | Backend SQLite REAL và round khi checkout; API là nguồn quyết định. | Xem xét integer VND xuyên suốt khi mở rộng hệ thống. |
| Frontend | Vite 5.4.21, audit đã từng báo 2 cảnh báo; mock source cũ còn lưu nhưng không route. | Chạy audit mới, đánh giá dev-server, nâng cấp có test; review responsive/a11y, bỏ code không dùng sau review. |
| Đánh giá khoa học | Cohort 94 sau loại trùng, chưa human-reviewed/held-out độc lập; 503 lặp. | Hoàn thành U3.5 và review nhãn, không gộp mean/report tích lũy. |

## Demo ngày 08/12

Trên worktree frontend, pull ff-only. Dùng SQLite demo riêng, tạo CUSTOMER qua đăng ký và ADMIN/STAFF qua seed_accounts.py với biến môi trường test tự chọn (không dùng password thật). Chạy Flask + Vite, mở 127.0.0.1:5173; Catalog/Stylist, login, thêm SKU, checkout, OTP mô phỏng, lịch sử/yêu thích/review; Admin dashboard → sản phẩm/SKU → đơn → SQL/RAG. Staff chỉ quản lý stock/đơn. Không dùng DB đánh giá, không nhập thông tin ngân hàng thật. Cần kiểm tra UI và CI mới nhất trước demo.

## U3.5: giữ nguyên cohort

Phiên 4 tại backend frozen: 49/94 mẫu sinh trong report (15 LLM, 25 verified template, 4 clarification, 5 fallback khác); 157/160 slot eligible, 39/40 eligible đủ metric; 157/376 selected, 45 chưa xuất hiện. 4 phiên: 458 calls, Gemini 95, Ollama 363; 10.413,485 giây; 5 HTTP 503 ở phiên 4. Chưa có JSON phiên 4 để xác nhận chi tiết. Không gọi đây là kết quả cuối tập.

Tiếp tục trên `D:\NienLuan_origin` đúng nhánh backend frozen, dùng môi trường/model đã có, backup results/u3_full94 trước resume; preflight Gemini cùng model; kiểm tra SHA cohort/signatures; không chạy vô hạn khi 503:

```powershell
python evaluation/run_generation_eval.py `
 --golden-set evaluation/results/cohort_t2/golden_unique.jsonl `
 --mode auto `
 --judge ollama `
 --sample 94 `
 --judge-verified-templates `
 --stop-on-gemini-quota `
 --max-llm-calls 140 `
 --allow-partial `
 --rpm 10 `
 --results-dir evaluation/results/u3_full94 `
 --resume
```

Giữ model Gemini gemini-3.5-flash-lite, Ollama qwen2.5:7b, bge-m3, timeout 300s; không đổi key/model giữa cohort. Chỉ chạy sau kiểm tra checkpoint và provider, báo cáo trung thực coverage. Không thêm kết quả offline vào U3.5. Sau U3.5, review V, diff nhánh, xác định nếu thay source signature thì cần cohort đánh giá mới; merge chỉ sau phê duyệt người dùng.


Thanh toán: nếu API GET /api/customer/orders/:id thiếu payment, kiểm tra Flask chạy đúng worktree frontend và restart. Không dùng DB eval; không tạo mã giao dịch giả. Form React nhập mẫu trực tiếp, không chuyển Flask; MoMo/ZaloPay mô phỏng nội bộ không gọi sandbox gateway. CI mới cần xác nhận.

Demo Stylist: 10 tình huống mới, chuỗi size 150kg → nam → 190cm, reset_context, recent IDs; test rules không phải kết quả Gemini. Bật GEMINI_API_KEY và CHATBOT_MODE=auto ở PowerShell chạy Flask, kiểm tra evaluation/diagnose_gemini.py --max-calls 1 --stop-on-error. Chưa xác nhận CI mới, backend frozen không đổi.

CI 06b997b: browser/frontend PASS, backend/full FAIL một regression về đổi chủ đề. Bản sửa tiếp theo chặn quét xuyên chủ đề, giữ test cũ; chờ CI mới.

Official sandbox candidate: xem docs/OFFICIAL_PAYMENT_SANDBOX.md. Chưa xác minh live merchant; không ghi nhận là nghiệm thu.
