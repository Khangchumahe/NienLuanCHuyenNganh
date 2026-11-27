# Khả năng deploy, chi phí và vận hành

## Kết luận có điều kiện

**Có thể deploy cho demo/niên luận** trên một máy/container Linux với SQLite volume bền, một worker Gunicorn nhiều thread và HTTPS qua reverse proxy. Hiện chưa có số đo Gemini thực tế, tải đồng thời nhiều worker, hay kiểm thử trình duyệt do nhóm thực hiện; vì vậy chưa đủ bằng chứng để khẳng định production commerce ổn định. Khuyến nghị **P3 làm nền** (rules), mặc định `CHATBOT_MODE=auto`, bật P2 chỉ sau khi đội điền ngân sách/hạn mức, review golden set, chạy staging và quan sát `llm-usage`.

## Bốn phương án chatbot

| Phương án | Chi phí | Ổn định | Quyền riêng tư | Rủi ro | Vận hành |
|---|---|---|---|---|---|
| P1 Gemini miễn phí | Giá/hạn mức có thể thay đổi; quota thực tế cần tự xác nhận | Dễ bị giới hạn/thay đổi model | Trang giá hiện ghi dữ liệu free tier có thể dùng để cải tiến sản phẩm; không phù hợp dữ liệu khách production | spam/quota/model access; không có cam kết chi phí | Thấp cho demo, không nên dùng đơn thật |
| P2 Gemini trả phí + giới hạn nội bộ | Token × giá model; bảng dưới là ước tính, không gồm hạ tầng/thuế | Có thể ổn định hơn nhưng vẫn phụ thuộc nhà cung cấp | Google ghi paid-tier prompt/response không dùng để cải tiến sản phẩm; vẫn gửi nội dung ra ngoài | chi phí, outage, đổi model, key compromise | Vừa: hạn mức, cảnh báo billing, key restriction, rotation, circuit breaker |
| P3 rules/degraded | Không có chi phí LLM | Tốt nếu SQLite/app sẵn sàng; không phụ thuộc mạng LLM | Dữ liệu nằm trên máy app | câu hỏi mơ hồ/đa bước kém tự nhiên; rules không hiểu hết tiếng Việt | Thấp; cần cập nhật quy tắc và chính sách |
| P4 model mã nguồn mở tự host | Không đưa giá VPS/GPU vì chưa có báo giá thực tế; phát sinh máy, điện, lưu trữ | Phụ thuộc phần cứng và khả năng giám sát | Có thể giữ prompt trên hạ tầng của nhóm | bảo mật/patch/model license, tài nguyên GPU/VRAM, chất lượng tiếng Việt | Cao hơn; Ollama phù hợp demo máy đơn, vLLM cần GPU/serve concurrency |

P2 phù hợp hơn P1 nếu nhóm cần LLM với dữ liệu thật, nhưng vẫn cần tối thiểu hóa dữ liệu. Chỉ gửi câu hỏi đã lọc, hồ sơ thời trang tối thiểu và kết quả cửa hàng (mã đơn/trạng thái/tên sản phẩm); không gửi số điện thoại, địa chỉ, email. Thiết lập budget alerts, quota nội bộ và restrict API key trong Google Cloud, không đưa key frontend.

## Bảng chi phí Gemini

Trang giá chính thức được đọc ngày **2026-11-27**. Chọn model `gemini-3.5-flash-lite`: Standard paid tier **$0.30/1M input tokens, $2.50/1M output tokens**, free tier ghi free of charge; trang cũng phân biệt free tier “Used to improve our products: Yes” với paid tier “No”. Giá có thể đổi và cần xác minh lại trước khi nộp/chạy demo. [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing), [model list](https://ai.google.dev/gemini-api/docs/models).

Output mới nhất từ `python evaluation/cost_model.py`, ngày 2026-11-27. Token đầu vào/đầu ra ở đây là **proxy ký tự/4 từ output rules-only offline**, không phải token Gemini thực đo; vì vậy các con số chỉ minh họa công thức, không phải dự toán production:

| Lượt chat/ngày | Lượt LLM/tháng (cache=0, rules=0) | Input tokens proxy/tháng | Output tokens proxy/tháng | Gemini token cost proxy/tháng |
|---:|---:|---:|---:|---:|
| 100 | 3,000 | 203,460 | 45,810 | $0.175563 |
| 1,000 | 30,000 | 2,034,600 | 458,100 | $1.755630 |
| 10,000 | 300,000 | 20,346,000 | 4,581,000 | $17.556300 |

Chạy lại: `python evaluation/cost_model.py --cache-hit-rate 0.2 --rules-fallback-rate 0.1`. Công thức: `chats/day × 30 × (1-cache_hit_rate) × (1-rules_fallback_rate)`; cost = input tokens × input USD/1M + output tokens × output USD/1M. Thay token trung bình bằng kết quả cấu hình B đã đo: `python evaluation/cost_model.py --input-tokens <N> --output-tokens <N>`. Giá lưu trong `evaluation/pricing.yaml` cùng URL/ngày; không bao gồm phí hosting, database backup, thuế hoặc công cụ ngoài.

## Rủi ro và biện pháp

| Kịch bản | Đã có trong code | Còn thuộc vận hành/giới hạn |
|---|---|---|
| Key lộ trong Git/frontend/log | Chỉ đọc server-side env; response/log exception không đưa message SDK; log filter che URL `?key=`, Bearer, mẫu Gemini; scan chỉ in file/dòng/loại | Chạy gitleaks trên toàn lịch sử; nếu key từng commit thì revoke/rotate; restrict key theo API/IP; không lưu key trong CI artifact |
| Anonymous spam | Chat limiter theo IP hiện tại; quota LLM SQLite theo IP hash/user; cache ngắn hạn | Limiter RAM phân tán không đồng bộ; reverse proxy/rate limiting ngoài app cần cấu hình |
| Prompt injection moi dữ liệu | Tool chỉ đọc dữ liệu có kiểm soát/ownership; regex, output ngắn; không đưa contact data prompt | Regex test chặn 10/60; mock E2E chặn 60/60 trong harness giả, chưa đo Gemini thật; cần defense-in-depth, kiểm thử red-team và audit query ownership |
| Chi phí tăng đột biến | Quota system/user/anon, cache, max output, timeout, circuit breaker, fallback rules; `/api/admin/llm-usage` | Thiết lập billing alerts/budget và kiểm tra định kỳ; quota SQLite chỉ bảo vệ một DB/instance, không là hard cap provider |
| Model/quota/provider đổi | Tên model qua `GEMINI_MODEL`, auto/rules fallback, circuit breaker | Model mặc định trước đây `gemini-2.5-flash` đã deprecated; đổi về `gemini-3.5-flash-lite` ngày 2026-11-27. Nhóm xác nhận quyền truy cập/deprecation trước demo và kiểm tra model mỗi đợt deploy |
| DB mất/worker nhân đôi scheduler | SQLite volume, file backup cạnh DB, scheduler daemon một lần trong process | Bật backup ngoài máy, diễn tập restore, chỉ chạy một worker để scheduler không nhân đôi |

## Checklist deploy

- Cài `.env` từ `.env.example`; đặt `APP_ENV=production`, `FLASK_DEBUG=0`, `SECRET_KEY` mạnh bắt buộc, `FLASK_COOKIE_SECURE=1`, `ALLOW_PAYMENT_SIMULATION=0`.
- Chạy TLS qua HTTPS/reverse proxy. Chỉ đặt `TRUST_PROXY=1` khi mọi đường vào đi qua proxy tin cậy và proxy ghi đè `X-Forwarded-*`.
- SQLite đặt trên volume bền, không dùng filesystem tạm của container/PaaS; volume `/data` chứa DB và backup. Kiểm tra quyền ghi, dung lượng và lịch backup off-host.
- Dùng `docker compose up --build`; healthcheck là `/api/health`. Compose bind loopback `127.0.0.1:5000`, reverse proxy public TLS vào loopback.
- Linux/Docker: Gunicorn một worker, nhiều thread (`--workers 1 --threads 8`). Windows: `waitress-serve --listen=127.0.0.1:5000 wsgi:app`.
- SQLite ghi, rate limit RAM và expiry scheduler là theo process. Nhiều worker khiến scheduler/limiter nhân bản; nếu phải scale ngang, chuyển DB/limiter/scheduler ra dịch vụ phù hợp trước.
- Cấu hình `CHATBOT_DAILY_CALL_LIMIT`, `CHATBOT_USER_DAILY_LIMIT`, `CHATBOT_ANON_DAILY_LIMIT`, bật alerts billing, restrict key, kiểm tra `/api/admin/llm-usage`, xem log/redacted errors.
- Kiểm tra CORS origin thật, cookie SameSite, CSRF, callback production bị chặn, key scan, security headers, healthcheck.
- Nền tảng container/PaaS chỉ phù hợp khi hỗ trợ persistent volume; VPS, máy chủ nhóm hoặc PaaS có volume đều có thể chạy về mặt kỹ thuật, nhưng không đưa ra giá thuê máy khi chưa có báo giá.

## Rà soát trình duyệt nhóm phải tự chạy

1. Tạo `.env` local từ mẫu với DB tạm, `GEMINI_API_KEY` để trống, `APP_ENV=development`, scheduler tắt; bật server, mở homepage, customer và admin.
2. Thử chat câu tìm sản phẩm/chính sách và câu ngoài thời trang; xác nhận badge degraded/rules, không có spinner treo.
3. Tạo checkout demo ở development: đối chiếu amount/checksum từ response; sửa amount trong devtools phải bị từ chối; hoàn tất simulator theo flow demo.
4. Đổi `APP_ENV=production`, `ALLOW_PAYMENT_SIMULATION=0`, dùng DB tạm mới: home/health vẫn 200; callback simulator phải bị chặn; chat vẫn trả rules/degraded.
5. Từ React `http://localhost:5173`, login lấy `csrf_token`, thực hiện PATCH có `credentials: 'include'` + header; bỏ header phải 403; đổi origin sang lạ phải bị chặn bởi CORS.
6. Đăng nhập STAFF: thử đổi giá/ẩn/xóa sản phẩm (403), cập nhật tồn kho (được); ADMIN có quyền quản lý. Không test trên DB thật.
