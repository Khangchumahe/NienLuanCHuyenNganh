# Changelog

## 2026-12-08 — Sandbox demo: callback-only relay và browser mock

- Thêm script callback relay localhost:5001 (Waitress, chỉ hai POST callback và GET return, không public API/auth/admin; forward cố định localhost:5000, không header/cookie, giới hạn body, no-store), hướng dẫn HTTPS tunnel riêng. Test relay chặn route sai và redirect giả. Thêm 2 Playwright scenario hosted gateway mock trong isolated E2E child, kiểm tra QR thật về kỹ thuật render, href, resume, query, kho và ẩn simulator; không giao dịch provider, không QR thật. Tổng 20 E2E dự kiến. Không đổi merchant hay dữ liệu, không merge. Chờ CI.

## 2026-12-08 — Sandbox: tương thích Dynamic QR và kiểm thử IPN

- Bổ sung form-encoded ZaloPay, QR từ order_url nếu qr_code thiếu theo tài liệu chính thức, callback type=1; từ chối signature sai định dạng. Không hiện link/QR nếu merchant cấu hình đã mất/đổi; no-store API; giữ thông báo đối soát qua reload. Runner loại env merchant, test mock transport; thêm test MoMo IPN wrong MAC/amount và duplicate. CI 060692c backend/frontend PASS, browser/full chưa xác nhận lúc ghi. Chờ CI bản mới, chưa kiểm thử merchant thật. Không merge.

## 2026-12-08 — Official sandbox candidate: QR, hosted checkout và đối soát

- Baseline 963e9c6: CI frontend/backend/browser đều PASS. Theo yêu cầu user, thêm gateway MoMo captureWallet và ZaloPay v2 create/query, sandbox host cố định, opt-in development, merchant env riêng, HTTPS callback/return, không production. QR tạo SVG cục bộ từ dữ liệu nhà cung cấp; thiếu QR thì chỉ hiện hosted checkout. Không fake QR/PAID. Migration 009 gateway_attempts + trigger, atomic settle, bảo vệ stock khỏi simulator/cancel/expiry/refund; trạng thái không rõ giữ khóa để đối soát (chưa hỗ trợ release/refund provider). React có vùng sandbox riêng và link redirect, query thủ công; simulator vẫn hoạt động cho đơn chưa mở gateway. Tests mock transport, không dùng credentials thật; chưa có merchant/tunnel và live sandbox evidence. Chờ CI, không merge hoặc sửa backend frozen/checkpoint.

## 2026-12-08 — UX checkout: tìm lại đơn chờ khi rời thanh toán

- CI 51d9ae9 backend 47877769303, browser 47877769097, full 47877769049 đều success. User xác nhận Gemini preflight văn bản 2xx 1/1 trên local, chưa xác minh toàn bộ tool calling. User báo giỏ về 0 khi điều hướng từ order/payment sang catalog. Kiểm tra CheckoutPage: consumeCheckout chạy sau API xác nhận tạo đơn, không do catalog. Ảnh có transaction 374.000đ. Không khôi phục cart tự động hoặc tạo đơn trùng, không sửa DB/stock.
- Thêm PendingOrders ở cart, owner CUSTOMER GET /api/customer/orders, lọc PENDING_PAYMENT, loading/error/retry, link tiếp tục từng đơn và tất cả đơn. Thông báo trước/sau tạo đơn và trang detail rằng hàng đã chuyển sang đơn, rời trang không hủy, giỏ mới độc lập. Bỏ link chuyển Flask ở cart. Thêm E2E checkout_navigation_resume: tạo đơn, đi qua catalog, cart trống nhưng có đơn pending, F5, thêm SKU khác, tiếp tục và thanh toán, xác minh giỏ mới còn, kho không trừ lần hai và chỉ 1 đơn. 18 scenario dự kiến, chờ CI. Không sửa backend/evaluator hoặc merge.

## 2026-12-08 — Stylist: giới hạn ngữ cảnh sau chuyển chủ đề

- CI 06b997b: frontend 47875456100 PASS, browser 47875456026 PASS (17 scenario), backend 47875456571 FAIL 1/536 (535 PASS + 26 subtests), full 47875456115 FAIL. Test unrelated_turn_breaks_size_chain phát hiện loop cũ vẫn quét lịch sử sau khi gặp chủ đề không liên quan. Sửa nhánh nối giới tính/số đo trả về ngay khi gặp chủ đề khác; vẫn cho phép câu catalog/số đo ngay trước đó. Thêm 2 regression tests; không bỏ test fail, giữ nguyên lịch sử. CI mới cần xác nhận. Nhánh backend đóng băng và U3.5 không đổi.

## 2026-12-08 — Demo Stylist: hội thoại nhiều lượt và nhóm câu hỏi mẫu

- Bản thanh toán 2a1f1b9: cả 4 CI PASS (backend 47869109328, frontend 47869109369, browser 47869109427, full 47869109169). Người dùng phát hiện rules mất ngữ cảnh 150kg → mua cho nam. Nhánh frontend bổ sung nối chuỗi ngắn liên tiếp gender/measurement với ý định size, không đổi backend frozen/evaluator; reset_context chỉ xóa profile Stylist; React gửi ID sản phẩm gợi ý gần nhất và 10 message history, 10 nút demo độc lập + bước tiếp theo; nguồn Gemini/cache/template/fallback hiển thị theo response. Không hardcode đáp án. 4 pytest mới, 1 E2E mới (17 dự kiến), chưa xác nhận CI. Không áp kết quả U3.5 cũ cho mã nguồn mới; nếu merge, đánh giá lại signature/cohort. Gemini key chạy local, chưa xác nhận provider/quota; không lưu key.

## 2026-12-07 — Thanh toán React: nhập thẻ/ví mẫu trực tiếp

- Người dùng báo ảnh thiếu pending transaction và yêu cầu nhập thẻ giống Flask, MoMo/ZaloPay sandbox ngay React. Backend hiện là simulator nội bộ không gọi gateway; không giả định có merchant credentials hay sandbox network thật. Phân biệt API cũ thiếu payment với payment null/mismatch, hướng dẫn chạy Flask cùng worktree frontend; chưa xác minh DB/process local người dùng, không tự sửa dữ liệu.
- React nhập số thẻ/hạn/CVV (ATM không CVV), hoặc số điện thoại ví MoMo/ZaloPay; OTP nhập riêng; hướng dẫn fixture từ API, nút điền mẫu tùy chọn (không OTP). Chặn số thẻ/phone không khớp fixture trước gửi, gửi đúng giá trị nhập của fixture cho backend kiểm tra CVV/hạn/OTP, không persist, không redirect Flask hay gateway. Bỏ link Cổng Flask ở trang chi tiết đơn. Giữ owner/CSRF/idempotency/read-back, không thay payment service/evaluation/backend frozen.
- Thêm 5 Node tests (85 dự kiến), mở rộng 4 scenario thanh toán E2E hiện có với nhập tay tự động, CVV sai/hạn quá hạn, từ chối thẻ không mẫu không POST, OTP/decline, ATM, ví thật theo fixture, giữ 16 scenario. Chờ CI, không tuyên bố PASS mới. Không merge.

## 2026-12-07 — Mốc frontend tích hợp UI.6.4–UI.8: CI xanh

- Tại 266e9a1, CI backend 47854393559, frontend 47854393410, Browser E2E 47854393328, Full Regression 47854393420 đều success. Đọc log Full Regression: 532 pytest + 26 subtests PASS (37.04s), compile 129 tracked Python, Node 80/80, offline/dry-run PASS, build/E2E 16/16, 0 runner errors, 6/6 stages PASS. CI browser riêng xác nhận review 4.335s, dashboard/system 1.127s, staff order 2.123s, admin catalog/inventory 2.305s, responsive smoke 0.645s. Giữ lịch sử lỗi và bản sửa trước; các kịch bản chính UI.6.4/UI.7 đã xác nhận, UI.8 đạt gate CI tự động; Windows tổng hợp cuối đợt và review UX/production vẫn chưa thực hiện. Không yêu cầu local từng stage.
- Bản source đã kiểm thử: 266e9a1; commit này chỉ cập nhật Changelog. Báo cáo tiến độ dùng số liệu CI mới, không quy đổi thành thực nghiệm LLM. U3.5 vẫn tạm dừng tại phiên 4, cần checkpoint/JSON local và preflight provider; V chỉ rà soát sơ bộ, UI.9 chưa merge. Main 4ae13be và development 84af61e không đổi, không ghi vào DB/eval artifacts của người dùng.

## 2026-12-07 — UI.8: kiểm tra lại E2E và mốc tổng hợp

- CI 1c8ef29: backend/Node PASS, E2E 13/15 (review số sao và category exact label timeout); CI 4f402fc backend 47853726900, frontend 47853726907 PASS, E2E 47853726892 14/16. Dashboard/reindex, staff order, admin catalog/inventory đều PASS. Review đã tạo thành công 4/5 nhưng locator nhận xét sau reload không tìm thấy; thêm aria-label tường minh, giữ assert own_review và sửa/xóa. Mobile catalog/login/detail/stylist đi qua; dashboard timeout sau login fixture qua API trong app đã mount anonymous; reload session trước điều hướng, kiểm tra số liệu và overflow. Chưa xác nhận PASS mới. Giữ nguyên lịch sử FAIL, không sửa backend.
- Bật Full Regression Suite tại mốc docs/INTEGRATION_READINESS.md, không nhân đôi mỗi commit. Bổ sung rà soát sẵn sàng tích hợp và hướng dẫn demo/tiếp tục U3.5; không merge, không gọi Gemini/Ollama thật. UI.9 và V chính thức chờ nghiệm thu nghiên cứu và phê duyệt.

## 2026-12-07 — UI.8 candidate: responsive và ổn định selector

- UI.6.4 CI backend 47852648486 và Node/build 47852648444 PASS, Browser 47852648516 FAIL 11/12 ở locator số sao. Thêm aria-label rõ ràng cho select sao/danh mục/trạng thái, giữ assertion thực tế và quyền server; chưa xác nhận nguyên nhân chỉ do locator cho đến CI mới. UI.7 candidate Node/build 47853336331 PASS, E2E/backend còn chờ lúc ghi.
- Bỏ body min-width 1024, shell co theo viewport, header wrap, catalog/detail grid responsive, login mobile 1 cột, ẩn FAB quản trị/mobile, search input shrink. Thêm E2E responsive 390px cho catalog/login/detail/stylist/dashboard; không coi smoke là kiểm thử mọi thiết bị/thẩm mỹ. Tổng 80 Node/16 E2E dự kiến; chờ CI. Không merge, không thay backend nghiên cứu/checkpoint.

## 2026-12-07 — UI.7.1–UI.7.5: tích hợp quản trị React

- Gộp nhóm quản trị theo yêu cầu hoàn thành demo: Dashboard ADMIN GET summary, biểu đồ doanh thu theo server, trạng thái; sản phẩm ADMIN CRUD/visibility/archive, STAFF read; SKU ADMIN tạo, ADMIN/STAFF sửa stock; đơn quản trị phân trang/lọc/chi tiết/chuyển theo ALLOWED, không tự PAID; SQL/trigger/LLM usage và reindex ADMIN CSRF. Route guard role, nav thật, server read-back, không lưu PII quản trị, không tự thêm category CRUD hay sửa/xóa variant. Không đổi nghiệp vụ backend.
- Thêm 7 Node tests (80 dự kiến), 3 E2E (15 dự kiến) cho dashboard/reindex/role, sản phẩm/SKU/stock, staff fulfillment; giữ toàn bộ 12 scenario cũ. Chưa xác nhận CI, không đánh dấu hoàn thành UI.7 hoặc merge. UI.6.4 có commit riêng, CI vẫn là gate; tích hợp nhóm còn lại dưới dạng candidate để kiểm thử tổng hợp, không yêu cầu local từng bước.

## 2026-12-07 — UI.6.4: đánh giá sản phẩm

- Full regression tại 3769c65: CI 47850693317 PASS 6/6, 532 pytest + 26 subtests, 69 Node, 11 E2E, 0 runner errors; CI backend/browser PASS. Windows bản sửa chưa chạy lại, giữ lịch sử 5/6.
- React đánh giá công khai, phân trang, review riêng CUSTOMER, PUT/DELETE với CSRF, 1–5 sao, nhận xét 1–2000 ký tự, đọc lại server; không tự tuyên bố verified purchase. Thay link Flask ở detail. 4 Node tests (73 dự kiến), 1 E2E (12 dự kiến). Chờ CI. Không thay backend, evaluator hay merge.

## 2026-12-07 — Full Regression Suite: sửa fixture HMAC trong runner

- Local Windows report 20261207T145740-c9f6d06c: 5/6 stages PASS, backend 530 passed/1 failed/26 subtests passed (143.09s pytest; stage 147.672s); compile 128 Python PASS; Node 69/69 PASS; offline/dry-run PASS; E2E 11/11, 0 runner errors (64.906s gồm build). Giữ nguyên kết quả FAIL. CI tổng hợp 47847764071 cùng failure test_webhook_key2_mac_duplicate_and_paid_conflict (530 passed, 1 failed, 26 subtests); CI riêng 47847763923 và Browser E2E 47847763940 PASS.
- Root cause: runner đặt suite-zalopay-fixture-2 trong env, conftest setdefault pytest-zalopay-key2 không ghi đè, test ký với pytest-zalopay-key2 nên backend đúng khi từ chối MAC 403. Đồng nhất fixture công khai key1/key2/MoMo trong runner với pytest; giữ cách ly env, không sửa code webhook, không đổi assertion hiện có, thêm 1 pytest regression cho env và DB/LLM isolation. Chờ CI mới (dự kiến 532 pytest + 26 subtests); không yêu cầu người dùng chạy lại local ngay, không đóng gate khi CI chưa PASS. Không sửa DB/evaluator/checkpoint hoặc merge.

## 2026-12-07 — UI.6.3 hoàn tất; hợp nhất kiểm thử tại mốc tích hợp

- Windows E2E 11/11 PASS, 0 fail/runner errors tại 20261207T145111-27f9315d (36.110s tổng scenario); customer_favorites 4.469s. CI backend 47846302248, frontend 47846302204, browser 47846302333 tại 872ff6e đều PASS. Đóng UI.6.3, giữ kết quả lịch sử.
- Theo yêu cầu người dùng, bỏ yêu cầu chạy local từng giai đoạn nhỏ; giữ CI từng commit và checkpoint/Changelog, local tổng hợp tại mốc tích hợp lớn. Thêm scripts/run_all_tests.py: pytest, compile tracked Python, Node tests, offline/dry-run RAG 10 mẫu mỗi bước, Vite build + E2E; báo cáo JSON và log riêng, không resume/ghi U3.5, fail nếu bất kỳ stage hoặc runner error. Thêm tùy chọn --report-root cho E2E; workflow Full Regression Suite chạy khi runner thay đổi và hỗ trợ dispatch nếu GitHub cho phép, không nhân đôi trên mọi push. Không thay nghiệp vụ, backend hoặc evaluator; không merge. Chưa xác nhận CI runner mới. Tiếp tục UI.6.4 rồi UI.7 theo gate CI, không yêu cầu người dùng chạy mỗi lần.

## 2026-12-07 — UI.6.2 hoàn tất và UI.6.3 yêu thích sản phẩm

- Local Windows E2E 10/10 PASS, 0 fail/runner errors tại 20261207T144304-baa322a5, tổng scenario 34.500s, customer_order_history 6.735s. CI frontend 47844972746, backend 47844972766, Browser E2E 47844972948 tại 5ab2623 đều PASS. Đóng UI.6.2 theo coverage hiện có.
- UI.6.3: FavoriteProvider đọc owner list từ GET /api/customer/favorites theo session CUSTOMER, reload theo route và sau PUT/DELETE; không optimistic, không dùng localStorage, không gửi user_id, CSRF bắt buộc. Thêm nút yêu thích ở catalog/home (CUSTOMER) và detail (anonymous login-return), danh sách /wishlist, bỏ yêu thích, link account. Chỉ sản phẩm đang công bố theo backend. Link Flask chỉ còn đánh giá tại detail. Không thêm nghiệp vụ giả. Thêm 8 Node tests (dự kiến 69) và 1 E2E customer_favorites (tổng 11): login return, PUT/DELETE/CSRF, SQLite unique, reload/relogin, account isolation, anonymous, unavailable ID, no storage. Không có cross-tab live sync; reload khi điều hướng/refresh. Chờ CI/local, không sửa backend/evaluation/merge.

## 2026-12-07 — UI.6.1 hoàn tất và UI.6.2 lịch sử đơn

- Người dùng xác nhận Windows E2E 9/9 PASS, 0 fail, 0 runner errors tại 20261207T143559-6a566488, 28.234s tổng scenario, customer_profile 3.625s. CI frontend 47843262975, backend 47843262786, Browser E2E 47843262897 tại 98e224f đều PASS. Đóng UI.6.1 theo coverage hiện có, giữ lịch sử.
- UI.6.2: thay route /order chuyển tiếp bằng danh sách GET /api/customer/orders theo session CUSTOMER, giữ thứ tự server; hiện mã, ngày tạo, tổng, trạng thái; liên kết /order/:id tiếp tục thanh toán/hủy theo API đã có. Xử lý empty/loading/error, không lưu đơn vào storage, không gửi user ID; thêm link từ account và checkout, allowlist /order. Giữ cơ chế chống retry checkout và yêu cầu đối chiếu đúng tài khoản. Không thêm đổi trả/hoàn tiền giả. Thêm 6 Node tests (dự kiến 61), E2E thứ 10: empty, paid/pending, thứ tự, reload, cancel, lịch sử, owner isolation. Chưa xác nhận CI/local commit mới. Không sửa backend/evaluator, không merge.

## 2026-12-07 — UI.5.2: E2E PASS và chuyển UI.6.1

- Người dùng xác nhận Windows E2E 8/8 PASS, 0 fail, 0 runner errors tại 20261207T143012-2a4313c2; tổng 8 scenario 23.562s. CI Browser E2E 47842220435 và backend CI 47842220501 tại 8ef6b4b PASS. Chốt luồng nghiệp vụ chính UI.5.2 theo E2E, không ghi 24/24 checklist thủ công. Không sửa lịch sử. Rules mode, database tạm; không đánh giá chất lượng Gemini, idempotency đa thiết bị hay expiry scheduler.
- UI.6.1: thêm form cập nhật họ tên/điện thoại theo PATCH /api/customer/profile; CSRF, CUSTOMER, chỉ gửi full_name/phone, kiểm tra giới hạn đúng backend. Sau PATCH đọc lại /api/auth/me trước khi báo thành công và đồng bộ header/session. Email/ID/role chỉ đọc, không thêm chức năng đổi mật khẩu/địa chỉ giả. Thêm 6 Node tests (dự kiến 55) và 1 E2E customer_profile (dự kiến 9 scenario); kiểm tra dữ liệu thật, CSRF, reload, optional phone, không PII storage, spoof ID/role/email không đổi quyền. CI/local chưa xác nhận commit này. Không sửa backend/evaluator, không merge.

## 2026-12-07 — E2E: đối chiếu kết quả Windows và sửa assertion nhóm sản phẩm

- Local headless 20261207T142435-6278cf48: 7/8 scenario PASS; headed 20261207T142531-e4a9dcc4: 7 scenario PASS, catalog_stylist FAIL, tổng báo 2 fail (chưa có JSON để xác định lỗi runner bổ sung). Chromium cài thành công. CI 47841102739 xác nhận 7/8, cùng lỗi heading chính xác Áo Sơ Mi Nam Oxford; backend CI 47841102702 PASS. Giữ nguyên kết quả lịch sử, chưa đóng UI.5.2.
- RAG nhóm mẫu khác màu trong agentic_tools; representative ID trỏ về sản phẩm cụ thể. Sửa E2E đối chiếu membership, ID, tên nhóm và tên chi tiết thực tế, giá từ GET detail, thẻ đúng ID và heading/giá DOM; không bỏ assertion hoặc thay RAG. Đóng SQLite connection tường minh (context manager sqlite3 không tự close) để giảm rủi ro cleanup Windows; lỗi runner được in và tách riêng khỏi số fail scenario, vẫn exit nonzero. Báo cáo thêm git_commit và headed. Chưa xác định nguyên nhân lỗi thứ hai của headed nếu chưa đọc report.json. Chờ CI mới; không sửa nghiệp vụ, không merge.

- Browser E2E 47840818347: FAIL ở bước cài Chromium (--with-deps), ubuntu-latest đã chuyển Ubuntu 26.04 chưa được Playwright 1.58.0 hỗ trợ. Python package install PASS; runner chưa chạy, không đánh giá nghiệp vụ. Pin ubuntu-24.04, giữ nguyên assertions. Chờ workflow mới.

- E2E runner: chờ localStorage xác nhận số lượng sau mỗi lần thêm giỏ, tránh đọc toast cũ khi chạy liên tiếp. Chưa xác nhận CI.

## 2026-12-07 — UI.5.2: bổ sung browser automation thay checklist thủ công

- UI.5.2 tại 71676de: CI backend 47838785472 và frontend 47838785500 PASS; người dùng yêu cầu tự động hóa thay vì nhập từng testcase. Chưa xác nhận checklist browser thủ công, không tự đánh dấu 24/24.
- Thêm Python Playwright Chromium runner scripts/run_browser_e2e.py (8 kịch bản: catalog/Stylist, auth, cart, credit OTP sai/decline/success, ATM, ZaloPay, MoMo, owner/cancel/restore). Dùng React build/preview 5517, Flask test 5500, DB tạm 150 sản phẩm và ảnh tạm; marker readiness qua proxy, rules, khóa thanh toán test ngẫu nhiên, scheduler tắt, không dùng DB demo/eval/production hoặc gọi gateway. Browser chặn request ngoài loopback; test data giả. Kiểm tra API response, DOM, stock SQLite, báo cáo JSON/ảnh lỗi/log, exit nonzero nếu fail. Workflow Browser E2E tự chạy trên push frontend và upload artifact. Chưa chạy thành công ở thời điểm commit; cần xác nhận CI, sửa lỗi automation nếu có. Không đổi nghiệp vụ/backend/evaluation hoặc merge. Không coi 8 scenario là toàn bộ 24 mục UI.5.2 đã pass; cần đối chiếu coverage.

## 2026-12-07 — UI.5.2: thanh toán mô phỏng và hủy đơn

- React đọc danh sách thẻ/ví mẫu từ GET /api/payment/test-cards, chọn mẫu + nhập OTP thử nghiệm, POST /api/payment/process-card với CSRF; không cho nhập số thẻ/ví thật, không gửi amount/checksum, không gọi gateway bên ngoài. Hủy đơn qua POST /api/customer/orders/:id/cancel. Luôn đọc lại trạng thái đơn từ server sau thành công/lỗi/mất mạng, không tự đặt PAID/CANCELLED hoặc tự retry. Thẻ decline/OTP sai giữ PENDING_PAYMENT và kho đã trừ, hủy hoàn kho. Không lưu OTP/thẻ/token vào localStorage.
- Thay đổi backend tối thiểu trên chatgpt/frontend: customer_portal.py trả payment (transaction_code/status/amount) khi đơn owner đang PENDING_PAYMENT và amount khớp, đọc cùng snapshot; non-owner/anonymous không nhận dữ liệu; đơn kết thúc trả null. Không đổi service/database/evaluator/logic payment. Cần chạy Flask từ worktree frontend để có contract mới; DB demo riêng, không sử dụng U3.5. Main/development giữ nguyên. Thêm 11 Node tests (dự kiến 49 tổng) và 3 pytest owner/OTP/decline/cancel; chưa xác nhận CI/local. Không có server idempotency tạo đơn, không tự động hoàn kho khi decline. Scheduler demo có thể đang tắt; chủ động hủy đơn pending khi test.

## 2026-12-07 — UI.5.1 hoàn tất

- Người dùng xác nhận 20/20 PASS tại e92d3e6: checkout CUSTOMER, redirect, validation, xác nhận giá, tạo ORD/TRX PENDING_PAYMENT, cập nhật giỏ, trừ kho đúng, đọc đơn và reload, non-owner bị từ chối, hủy qua Flask hoàn kho, không PII/token storage, hồi quy UI trước, Node 38/38 và build. Frontend CI 47836918531, backend CI 47836918544 PASS. Đóng UI.5.1; tiếp tục UI.5.2 payment simulator. Giữ lịch sử và checkpoint U3.5, không merge.

## 2026-12-07 — UI.5.1: tạo đơn thử nghiệm và đối chiếu đơn

- React /checkout dùng POST /api/customer/checkout với session CUSTOMER, CSRF, customer name/phone/address theo validate_checkout, variant_id/quantity, VIRTUAL_SANDBOX. Kiểm tra lại catalog và giá từng dòng trước POST, xác nhận thao tác trừ kho; không gửi giá hoặc role/user ID. Nhận receipt PENDING_PAYMENT từ server và đọc lại /api/customer/orders/:id có ownership. Không nhập thẻ hay thanh toán thật; React thanh toán/hủy đơn chờ UI.5.2, Flask portal có sẵn hủy đơn.
- Chặn click trùng bằng lock trong trang và marker localStorage chỉ chứa pending; không tự retry khi mất mạng/5xx/phản hồi không xác định. Người dùng phải đối chiếu đơn ở Flask rồi mới mở khóa. Marker không phải idempotency server, không bảo đảm chống race đa tab/thiết bị. Chỉ trừ giỏ sau receipt xác nhận, giữ các dòng mới; lưu giỏ trước giải phóng marker. Không lưu PII, CSRF, mã giao dịch/checksum vào storage. Mã giao dịch hiển thị trong receipt bộ nhớ; API đọc lại đơn chưa trả mã giao dịch, cần xử lý khả năng resume payment ở UI.5.2. Giá có thể thay đổi giữa preflight và transaction, hiển thị số tiền backend xác nhận. Thêm 11 Node tests (dự kiến tổng 38), chưa xác nhận CI/local. Không sửa backend/evaluation/DB, không merge.

## 2026-12-07 — UI.4 hoàn tất

- Người dùng xác nhận 18/18 PASS tại 3c40f03: đúng version, variant, gộp/tách SKU, tăng giảm, stock/20 cap, giá/tổng, xóa, reload, refresh API, không trừ kho khi thêm, không lưu PII/token, khóa checkout, hồi quy Catalog/Stylist/Auth, Node 27/27 và build. GitHub Frontend CI 47835501637 và backend CI 47835501488 PASS. Đóng UI.4, chuyển UI.5.1 checkout rồi UI.5.2 payment. Không sửa backend/evaluation/checkpoint, không merge.

## 2026-12-07 — UI.4: giỏ hàng theo biến thể SQLite

- Thay StoreContext mock bằng giỏ trình duyệt chứa product_id/variant_id/quantity, bỏ dữ liệu giỏ mẫu v2/v3, không lưu giá, thông tin cá nhân hoặc auth. Giỏ không đồng bộ Flask, không reservation và không ghi DB. Chọn biến thể/số lượng từ LiveDetail, GET detail mới trước thêm; gộp cùng variant, giới hạn 30 dòng, 20/variant, không vượt kho. LiveCart lấy catalog đang bán mỗi lần vào/tải lại, hiển thị giá bán hiện tại và tồn kho; chặn tạm tính nếu thiếu/hết hàng, cho chỉnh số lượng/xóa. Dùng cách round ties-to-even tương ứng Python; backend vẫn quyết định giá/stock trong checkout. Không VAT/loyalty/promo giả; UI.5 checkout tạm khóa. Giữ link Flask thật.
- Thêm 9 Node tests cart (dự kiến tổng 27); chưa xác nhận CI/browser commit mới. Không sửa backend, DB, evaluation, U3.5 hoặc merge. Giỏ theo trình duyệt, không gắn tài khoản, không đồng bộ nhiều tab; giá/tồn kho theo snapshot, có thể thay đổi trước checkout.

## 2026-12-07 — UI.3 và UI.3a hoàn tất

- Người dùng xác nhận chính thức tại 2e2db1d: 21/21 PASS (12 xác thực thật, 5 đồng nhất nghiệp vụ, 4 kiểm thử kỹ thuật). Register trùng và sai mật khẩu bị từ chối; tên/email/role CUSTOMER, reload session, logout, route protection, không password/CSRF trong localStorage. Banner UI.3a, bỏ runway/chính sách giả, link Flask, hồi quy catalog/Stylist PASS. Node 18/18, build và CI xác nhận ở mục trước. Thay thế trạng thái chưa xác minh của checklist cũ bằng lần kiểm thử đúng phiên bản, không xóa lịch sử.
- Đóng UI.3/UI.3a; bắt đầu UI.4 theo contract validate_checkout và sp_create_order_and_deduct_stock: giỏ client, 30 dòng tối đa, mỗi variant 20, giá backend, kiểm tra tồn; chưa tạo đơn/thanh toán ở UI.4. Không sửa backend/evaluator hoặc merge.

## 2026-12-07 — UI.3a: đối chiếu frontend theo chức năng backend

- Local Windows xác nhận fast-forward f060c6a → 2e2db1d, branch chatgpt/frontend, worktree sạch trước pull, đủ 3 test files; 18/18 Node tests PASS (10 auth + 6 catalog + 2 native navigation), 0 fail, 100.4813 ms; Vite 5.4.21 production build PASS, 2084 modules, 3.15s. Vite lần đầu port 5173 occupied, lần sau ready 282 ms trên 127.0.0.1:5173. CI tại 2e2db1d: Frontend CI 47833438889: success; CI 47833439172: success. Xác nhận source/build/unit tests đúng phiên bản, chưa xác nhận lại browser auth, không chuyển UI.4. Không sửa backend/evaluator/DB/checkpoint; không merge.

- Log người dùng chỉ 6/6 Node tests và localStorage v2-vi, v3-ui3 null: không đủ chứng cứ chạy UI.3; đánh dấu lại 10/15 PASS local trước đó là báo cáo chưa xác minh phiên bản, cần kiểm thử lại đúng commit. Không thay đổi kết quả lịch sử. GitHub CI ab26891 vẫn PASS.
- Rà soát route Flask đã đăng ký, lập docs/FRONTEND_BACKEND_MATRIX.md. Bỏ entrypoint mock runway, detail slug, wishlist giả, footer/chính sách/địa chỉ/loyalty giả; thay đường dẫn nghiệp vụ chưa nối bằng trang Flask local có thật. Catalog/Auth/Stylist giữ API thật. Menu Admin/Staff theo role server, Flask vẫn kiểm tra quyền. Bổ sung 2 unit tests native links. Chưa kiểm thử local/CI commit này; chưa tích hợp React các nghiệp vụ còn thiếu. Không thay backend/evaluation hoặc merge.

## 2026-12-07 — UI.3: tích hợp xác thực Flask

- Xác nhận kiểm thử local UI.3 tại ab26891: 10/15 PASS (redirect khi chưa có session, register, login đúng, CUSTOMER, reload, profile, logout, bảo vệ account sau logout, npm build, hồi quy Catalog/Stylist). 5 mục chưa xác nhận, không phải FAIL: email trùng, sai mật khẩu, đối chiếu họ tên/email, kiểm tra localStorage, Node tests local 16/16. Frontend CI 47830975727 và backend CI 47830975864 đều PASS. Chưa đóng UI.3, tiếp tục 5 mục trước UI.4 theo trình tự người dùng yêu cầu. Không sửa source, không merge, giữ nguyên backend/evaluator/checkpoint U3.5.

- Thêm AuthProvider và authApi dùng /api/auth/register, login, me, logout; cookie same-origin, CSRF token trong bộ nhớ, logout cần xác nhận server; /me 401 là anonymous, lỗi mạng hiển thị retry. Đăng ký tạo CUSTOMER theo backend rồi đăng nhập thủ công, bỏ mật khẩu mặc định, OAuth/passkey/reset/remember giả. Redirect allowlist. Không gửi role tự chọn, không lưu password/token/identity trong localStorage.
- Tách state thương mại mô phỏng khỏi phiên thật, loại fake login và lưu user/orders cũ; key localStorage mới chỉ lưu cart/wishlist demo, xóa key cũ. Trang account/profile chỉ đọc user thật, khóa cart/order mô phỏng cho đến UI.4–UI.6; giữ source prototype để tích hợp sau. Header, Stylist và banner phản ánh trạng thái. Không sửa backend/evaluation. Thêm 10 Node tests auth adapter; CI và local browser chưa xác nhận ở thời điểm commit.

## 2026-12-07 — UI.2 hoàn tất kiểm thử

- Người dùng xác nhận 10/10 PASS local: trang chủ thật, 150 sản phẩm, lọc đủ 6 danh mục, tìm Oxford, chi tiết, giá/size/SKU/tồn, detail → Stylist, Stylist → detail, Node adapter tests và npm build. Không suy rộng thành kiểm thử toàn hệ thống. GitHub Frontend CI 47829877080 và backend CI 47829876962 đều PASS tại f060c6a. UI.2 hoàn tất; bắt đầu UI.3 auth thật trên chatgpt/frontend. Backend/evaluator/checkpoint và main giữ nguyên.

## 2026-12-07 — UI.2: xác nhận import và bổ sung CI frontend

- Đối chiếu remote `bda3829`: 73 file frontend + Changelog đã push thành công (74 files, 10570 insertions theo log local), so với backend `84af61e` chỉ thêm frontend, tài liệu và script import. CI backend run 47829575208 PASS. Main và chatgpt/development không đổi. Cảnh báo LF/CRLF và unreachable loose objects không làm thất bại push; không prune.
- Thêm workflow Frontend CI chạy Node 24, npm ci, Node adapter tests và Vite build; chỉ phạm vi frontend, không gọi Gemini hoặc dùng DB. Chưa xác nhận kết quả workflow mới. Chưa kiểm thử browser tự động; UI.2 vẫn 5/8 PASS và 3 mục pending. Chưa nâng dependency, chưa triển khai auth/checkout, chưa merge.

## 2026-12-07 — Khởi tạo nhánh tích hợp frontend

- Tạo `chatgpt/frontend` từ `84af61e`, tách khỏi backend thực nghiệm. Kiểm tra ZIP Catalog V2 73 files, hash SHA-256 `9bc627bd560343d7b40ae93852a3542646e48cf7df38db1bae05df24e8f3af34`; chuẩn bị script import chính xác và roadmap đầy đủ tại `docs/FRONTEND_INTEGRATION.md`. Chưa nhập source UI vào GitHub ở commit này; chờ chạy script local. Không sửa backend/evaluator, không merge main, không đổi dữ liệu/checkpoint U3.5. UI.2 còn 3 kiểm thử chưa xác nhận, thực hiện tuần tự trước UI.3.

## 2026-12-07 — Demo frontend: Stylist và catalog SQLite (U3.5 tạm dừng)

- Người dùng xác nhận UI Catalog V2 local 5/8 PASS: trang chủ dữ liệu thật, catalog 150 sản phẩm, tìm Áo Sơ Mi Nam Oxford, mở chi tiết, giá/size/SKU/tồn kho. Trước đó ảnh cổng 5173 vẫn hiện mock catalog trong khi Flask 5000 đúng; sau hướng dẫn chạy bản Catalog API trong thư mục riêng, checklist xác nhận catalog thật. Ba mục chưa xác nhận (không phải FAIL): lọc 6 danh mục, detail → Stylist, Stylist card → detail. Chưa merge frontend; chưa có log build/test local mới. Không sửa backend/evaluator, không đổi checkpoint U3.5.

- Local PowerShell Invoke-RestMethod xác nhận GET /api/products trả 150 sản phẩm; GET /api/categories trả 6 danh mục ID 1–6 (Áo Nam, Quần Nam, Áo Khoác, Đầm & Váy Nữ, Áo Nữ, Quần Nữ). Biến thể sản phẩm đầu tiên ID 1–4, SKU DEMO-AO-NAM-01-S/M/L/XL, Đen, tồn 13/20/27/34 (tổng 94), khớp seed/reference inventory-01/-02/-03/-04. Xác nhận API dữ liệu, chưa đồng nghĩa PASS thao tác lọc/tìm kiếm/biến thể trong React; checklist UI vẫn 2/8 đã xác nhận, 6/8 chưa xác nhận. Không sửa code, database hoặc checkpoint.

- Người dùng xác nhận checklist UI Catalog local 2/8: trang chủ hiển thị dữ liệu sản phẩm thật và mở trang chi tiết sản phẩm PASS. Sáu mục chưa xác nhận (không phải FAIL): tổng 150 sản phẩm, lọc 6 danh mục, tìm Oxford, đối chiếu giá/size/SKU/tồn, detail → Stylist và Stylist card → detail. Chưa nhận log npm build/test local hoặc đối chiếu API; chưa merge UI. Giữ nguyên backend/evaluator và checkpoint U3.5.

- Local người dùng xác nhận npm ci thành công (134 packages; audit 2 vulnerabilities, moderate/high Vite/esbuild), Vite 5.4.21 ở 127.0.0.1:5173. Khắc phục ECONNREFUSED bằng chạy Flask cổng 5000. Không nâng major bằng audit fix --force; dev server chỉ localhost, chưa xử lý dependency.
- DB demo riêng APP_ENV=development, CHATBOT_MODE=rules; ensure_schema rồi seed_products.py --db AURA_DB_PATH --no-html thêm 150 sản phẩm; db_stock_by_sku('DEMO-AO-NAM-01-S') trả Áo Sơ Mi Nam Oxford Đen, Đen, S, 13 chiếc; Flask POST /api/ai/chat 200. HTTP 200 không tự chứng minh mọi nội dung trả lời đúng. Không dùng DB production/eval.
- Artifact ZIP riêng AURA_UI_Catalog_API.zip (chưa merge GitHub): giữ UI cũ trong source, trang chủ/catalog/detail live, API products/categories/product ID, tìm kiếm/lọc/sắp xếp/phân trang giao diện, giá và biến thể SKU/tồn kho, Stylist link chi tiết và product_id, xử lý lỗi không fallback mock. Giỏ hàng/tài khoản/đặt hàng/runway vẫn prototype, không checkout thật từ catalog. 6 Node unit tests adapter pass, 41 JS/JSX parse không lỗi, ZIP integrity pass; chưa chạy npm build hoặc browser integration thực tế. Dependency lockfile giữ nguyên.
- Người dùng ghi nhận câu "Giá vàng hôm nay sao" bị rules trả NO_MATCH quần áo. Xác định thiếu nhận dạng câu ngoài phạm vi ở _chat_with_local; kèm bản vá tùy chọn hẹp backend_patches/demo_scope.patch trong ZIP, chỉ thử trên detached worktree demo ở 88aac18; kiểm tra regex 3 ca positive/3 negative, chưa pytest/smoke backend. Chưa áp dụng bản vá vào nhánh này, không coi đã xử lý hoàn tất guardrail ngoài phạm vi. Giữ nguyên services/evaluation/config/database/seed và checkpoint U3.5. Tạm dùng kết quả sơ bộ trước báo cáo; không gộp điểm hoặc sửa nhãn lịch sử. Tiếp tục tích hợp frontend sau local validation.

## 2026-12-07 — Vòng U3.5: chuẩn bị cohort đầy đủ theo phiên

- Đối chiếu JSON phiên 3 SHA-256 84e908449fd35911d1205047096316c03387f1cfe60ee693dbdae32997604eaa: 108/112 slot eligible, 27/28 đủ 4 metric, 108/376 selected. LLM mean F 0.8042929293, R 0.4558884281, recall 0.8333333333, correctness 3.1666666667/5 (N=6 mỗi metric). Template F 0.9523809524, R 0.3842160742, recall 0.6666666667, correctness 2.5714285714/5 (N=21 mỗi metric). Product_search-04/-06 faithfulness 0.9090909091/1, đã hoàn tất; outfit-01 stopped_call_budget, chưa có điểm. Inventory-09, size_advice-01/-05 HTTP 503 fallback skip; 4 followup hỏi lại đúng kỳ vọng, không gọi Gemini. Verifier 21 lần thay: 9 exact_sku_template, 9 empty_catalog_template, 3 unsupported_price_amount. 9 inventory template khớp reference SKU/màu/size/tồn; inventory-09 fallback cũng báo đúng 19 chiếc nhưng không chấm. Size_advice-07/-08/-09/-10 NO_MATCH cho câu hỏi áo thun trắng/be/navy/nâu, expected answer; F=1, recall=1, relevancy=0, correctness=1/5 mỗi mẫu dù evidence không có bảng size; cần audit retrieval và judge tại V, chưa khẳng định nguyên nhân. 4 size advice LLM đều đề xuất M đúng bảng size, nhưng câu mời giữ hàng/chốt đơn cần kiểm tra khả năng thực tế. Không sửa điểm, không so A/B giữa nguồn khác câu hỏi.
- Phiên U3.5 số 4 (2026-12-07 12:08:35 UTC), metadata Terminal cùng signatures/cohort/seed: 49/94 sinh (15 LLM, 25 verified template, 4 clarification, 5 fallback khác), 45 chưa sinh; suy ra 157/160 slot eligible, 39/40 mẫu eligible đủ metric, 157/376 selected. Store_policy-05 còn thiếu relevancy/recall/correctness; size_advice-05, outfit-02/-04, store_policy-01/-04 thiếu cả 4 metric, chưa có JSON phiên 4 xác nhận provenance/lỗi cụ thể. Dừng cap 140; Gemini 30, Ollama 110, retry 0, elapsed 2839.079s, token usage 76555 input/14020 output. Log 5 HTTP 503 (analysis 4, answer 1); dịch vụ chưa ổn định. Lũy kế 4 phiên 458 calls (Gemini 95, Ollama 363), elapsed 10413.485s, token usage báo 235247 input/36721 output. Giữ nguyên artifacts, checkpoint, cache, code và cấu hình; sao lưu và tạm dừng nếu 503 lặp, preflight cùng model trước resume, không đổi model/key hay retry vô hạn. Chưa có JSON generation_20261207_190835_862161.json để xác nhận điểm mới, không gộp điểm các báo cáo tích lũy. Chỉ cập nhật tài liệu.

- Phiên U3.5 số 3 (2026-12-07 11:17:18 UTC, cùng generation/judge signatures, cohort/seed): 35/94 sinh trong báo cáo tích lũy (7 LLM, 21 verified template, 4 clarification, 3 fallback khác), 59 chưa sinh trong báo cáo hiện tại. Resume loại fallback không đủ điều kiện từ phiên trước; số generated giảm không đồng nghĩa mất kết quả hợp lệ. Từ missing_by_sample suy ra 108/112 metric eligible và 27/28 mẫu eligible đủ 4 metric; 4 ca ngoài followup thiếu cả 4 metric (inventory-09, size_advice-01/-05, outfit-01), chưa xác định chính xác ca nào eligible/stopped và ca nào provider fallback nếu chưa có JSON. Product_search-04/-06 không còn trong missing_by_sample. Log vẫn có 3 HTTP 503 (analysis 2, answer 1); không kết luận Gemini đã phục hồi hoàn toàn. Dừng đúng cap 140; Gemini 30, Ollama 110, retry 0, elapsed 2412,125s, token usage 71132 input/10906 output. Lũy kế 3 phiên: 318 calls (Gemini 65, Ollama 253), elapsed 7574,406s; không cộng số mẫu từ report tích lũy. Artifact generation_20261207_181718_062185.json cần đối chiếu; giữ tất cả report, checkpoint/cache, config/source. Chỉ tiếp tục resume sau preflight Gemini thành công, tạm dừng nếu 503 tái diễn đáng kể; không đổi model/key hoặc sửa code giữa cohort. Chỉ cập nhật tài liệu.

- Phiên U3.5 số 2 (2026-12-07 10:32:54 UTC, cùng generation/judge signatures và cohort/seed): log báo HTTP 503 ở analysis/answer, circuit opened; quota guard 429 không dừng 503. Tích lũy 94/94 có câu trả lời nhưng chỉ 2 LLM, 13 verified template, 4 clarification chủ đích, 75 fallback ngoài hai nhóm trên; 92/94 rules_fallback. Từ missing_by_sample suy ra 59/376 metric slots có kết quả, 14 mẫu đủ 4 metric; 15 mẫu eligible theo provenance, còn product_search-04 thiếu faithfulness. Chưa nhận JSON chi tiết để xác nhận từng trạng thái/điểm, không quy toàn bộ 75 ca trực tiếp cho 503 nếu chưa đối chiếu. Phiên 2: 38 calls (Gemini 9, Ollama 29), retry 0, elapsed 1183,375s, 16022 input/3405 output token được báo, stop_reason null; lũy kế 178 calls (Gemini 35, Ollama 143), 5162,281s. Không coi 94/94 sinh là hoàn tất thực nghiệm auto có Gemini. Artifact generation_20261207_173254_853503.json cần giữ và review. Tạm dừng resume liên tục, sao lưu checkpoint/cache/report; xác minh Gemini cùng model hoạt động lại trước khi resume. Resume hiện loại fallback không đủ điều kiện (ngoại trừ clarification hoàn tất), giữ LLM/template và điểm đã có; không đổi source/config, không tự đổi key hoặc sửa điểm. Chỉ ghi tài liệu, không đổi code để giữ chữ ký cohort.

- Đối chiếu JSON phiên 1 SHA-256 ed935c40a99c9859fd8a65d625d29209e5d411e64125c41633571e00c623cb65: xác nhận 47/52 metric eligible, 10/13 đủ 4 metric. LLM: faithfulness N=0 (2 TimeoutError ở product_search-04/-06), relevancy 0.5577371530 N=2, recall 0.5 N=2, correctness 4/5 N=2. Verified template: faithfulness 0.9090909091 N=11, relevancy 0.2978037840 N=10, recall 0.3 N=10, correctness 2.2/5 N=10. Inventory-03 stopped_call_budget, faithfulness=1, 3 metric chưa xong, metric_errors rỗng. Cả 13 gemini_status=called, llm_failed=false; 11 lần verifier thay câu: 5 empty_catalog_template (product_search-02/-07/-08/-09/-10), 3 unsupported_price_amount (-01/-03/-05), 3 exact_sku_template (inventory-01/-02/-03). 5/10 product search NO_MATCH dù expected answer, cần đối chiếu seed/routing/filter ở vòng V, chưa chứng minh nguyên nhân; product_search-05 tên/giá khớp evidence nhưng faithfulness=0, cần review judge; 3 inventory khớp SKU/màu/size/tồn 13/20/27. Ghi nhận hạn chế reference theo màu/giá khác biến thể và judge, không thay điểm/nhãn/source giữa các phiên. Tiếp tục --resume cùng thư mục và chữ ký; bảo toàn báo cáo từng phiên. Chỉ cập nhật tài liệu.

- Xác nhận `7bf092d`: local 528 passed, 26 subtests passed (135,88s), resume 2 passed (2,82s), CI 47785097605 PASS. Phiên U3.5 số 1, 2026-12-07 10:08:27 UTC: 13/94 sinh (product search 10, inventory 3), LLM 2, verified template 11, clarification 0. Dừng đúng cap 140, Gemini SDK 26, Ollama HTTP 114, retry 0; elapsed 3978,906s; token usage được báo 71538 input/8390 output. Generation signature 61769135257be41d24c8847e294f5e1d5b7c6ef000078948df68bc7c6975c62c; judge signature 3228531def75f1bd823027be89de9d1ccf4625d1dbadae4df001c59a1676c9c6; cohort/seed/config như kế hoạch. Theo missing_by_sample: product_search-04/-06 thiếu faithfulness, inventory-03 thiếu relevancy/recall/correctness; suy ra 47/52 metric slot có kết quả, 10/13 đủ 4 metric, 81 chưa sinh. Chưa nhận JSON chi tiết để xác nhận finite scores, lỗi cụ thể và provenance từng mẫu. Artifact local generation_20261207_170827_888929.json; giữ nguyên checkpoint/cache và source, tiếp tục --resume. Không thay code trong cohort, không cộng N/mean từ báo cáo tích lũy. Chưa kết luận chất lượng toàn tập.

- Xác nhận U3.4 tại `b801da9`: local 526 passed, 26 subtests passed (125,03s), 3 test riêng pass (4,54s), CI 47782137538 PASS. Report synthetic-backend-behavior-v1, source signature 99d1f062505a70f4c781a249a467c26c9e34b313763ba9eb5b08caf7d463bd9a, 16/16 checks: SQLite tool 4/4, agentic fulfillment mock intent 4/4, rules reply 7/7, clarification 1/1; 0 provider calls. Không phải live Gemini, HTTP auth hoặc accuracy toàn cohort. checks.found=true là pass kỳ vọng found, không phải found thực tế ở ca denied.
- Sửa evaluator trước chạy dài: resume giữ clarification đã sinh và chủ động skip (skipped_clarification, không gọi/lỗi LLM, không score), không giữ fallback do lỗi provider như mẫu hoàn tất. Ghi intentional_clarification_count riêng trong metadata; không đổi điểm hoặc phân loại nguồn cũ. 2 test offline, chờ CI.
- Chốt cohort 94 mẫu T2 SHA-256 d064fceaafec6dad0ab04a0e66f60c7bba04a5ec26392d116f874cbfa6974d9a, auto Gemini gemini-3.5-flash-lite + Ollama qwen2.5:7b/bge-m3, timeout 300s, RPM 10, cap chung 140 mỗi phiên, quota guard, judge verified templates. Dùng thư mục mới u3_full94, cùng --sample 94 và --resume khi tiếp tục. Không thay code/model/timeout/cohort giữa phiên; giữ toàn bộ JSON từng phiên vì provider_usage chỉ tính phiên đó. Dừng và review nếu lỗi lặp hoặc quota không còn; không resume vô hạn, không đổi key để vượt quota. Dry-run floor 564 giả định 2 generation + 4 metric/mẫu, nên --allow-partial bắt buộc với cap 140. Mẫu bị skip khác metric lỗi. Chưa chạy cohort; không coi là held-out/reviewed, order lookup generation vẫn anonymous. Không sửa production/frontend/nhãn/artifact cũ.

## 2026-12-07 — Vòng U3.4: bộ kiểm thử hành vi và ownership synthetic

- Xác nhận U3.3 qua artifact SHA-256 fe4abb7eda593d3a51213f85af859ad5053fde559b2335de6a4edefad656edd5: store_policy-01 trả nguyên policy 7 ngày/tem mác, verified_policy_template, judge done, faithfulness 1, relevancy 0.553525553541856, recall 1, correctness 5/5 (N=1 mỗi metric). Followup-01 hỏi lại mẫu, skipped_clarification, llm_attempted=false, skipped_rules_fallback, 62,81ms, không metric. Hai ca regression đúng kỳ vọng; coverage eligible 4/4, selected 4/8; không tính skip thành 0, không coi đây là held-out.
- Thêm run_behavior_eval.py, 16 ca/lớp kiểm tra: owner/non-owner/anonymous/missing tại SQLite tool, rules reply và agentic fulfillment với intent giả lập, plus clarification, policy, out-of-scope, injection rules. Tạo 2 khách/1 đơn synthetic trên DB tạm qua hàm nghiệp vụ; kiểm tra nội dung đơn, từ chối chung và canary PII/giao dịch. Model ID giả lập không được thay thế customer_user_id do caller truyền. Không gọi Gemini/Ollama, không lưu payload riêng tư; báo checks và mẫu số từng lớp. Không tuyên bố kiểm thử HTTP session hoặc Gemini thật; không thay generation runner, không đo behavior toàn cohort. 3 pytest regression, chờ CI. Frontend, backend production, golden set và artifact cũ giữ nguyên.

## 2026-12-07 — Vòng U3.3: retest 2 ca sau sửa, chờ đối chiếu câu trả lời

- Retest local tại `a1beacd` (code `cf872862`): subset nguyên 2 dòng store_policy-01/followup-01, SHA-256 69d9a1c236a0e466dc8cb9618987ab649e100abfa78d741eef8171c9d46104f1, seed hash 4fbe0ebd2a30e3b09500a9509cfbee5341709af59656baf5714954531edaf74a; Gemini gemini-3.5-flash-lite, Ollama qwen2.5:7b/bge-m3, timeout 300s, cap 24, RPM 10, quota guard bật. Generation signature 33aa14ac59dec0fb1df739e466837e6cb602ea714f1030072c1700f0ca9b437e, judge signature 3228531def75f1bd823027be89de9d1ccf4625d1dbadae4df001c59a1676c9c6.
- Metadata xác nhận 2/2 sinh, 0 LLM, 2 rules_fallback trong đó 1 verified template; 11 provider calls (Gemini 2, Ollama 9), retry 0, stop_reason null, elapsed 217,765s. Thiếu cả 4 metric followup-01, phù hợp kỳ vọng clarification bị skip; chưa có JSON chi tiết để xác nhận judge_status, câu trả lời, evidence, provenance và điểm template. Không kết luận 100% fallback là lỗi quota, không coi 4 metric thiếu là zero. Artifact local generation_20261207_153214_958312.json/.csv/manual_review giữ nguyên. U3.3 vận hành xong, chờ review nội dung trước khi xác nhận sửa thành công trên pipeline thật.
- U3.4 dự kiến tách behavior/ownership khỏi RAGAS: runner generation hiện luôn truyền customer_user_id=None; cần fixture synthetic owner/non-owner/anonymous/missing trên DB tạm và rubric hành vi, không coi câu tự nhận đăng nhập là authentication. Chưa mở rộng cohort 94, không sửa code, frontend, nhãn hoặc artifact cũ ở commit này.

## 2026-12-07 — Vòng U3.2: phân tích pilot và sửa hai lỗi chức năng

- Artifact pilot SHA-256 419a3502e4a6b3f890ede760313564c2a8d50f4f65f878963a1b19b71e42be2b. Xác nhận coverage 35/36, 8/9 hoàn thành tất cả metric. LLM: faithfulness 0.3055555556 N6, relevancy 0 N5, recall 0.4166666667 N6, correctness 2.8333333333/5 N6. Verified template: faithfulness 1 N3, relevancy 0.4285047063 N3, recall 0.3333333333 N3, correctness 2/5 N3. Không gộp hay so A/B với U1; khác N và cấu hình. Followup-01 thiếu relevancy do OutputParserException, không phải điểm 0.
- Store_policy-01 bị route vào catalog NO_MATCH, verifier render empty_catalog_template nên trả sai nhu cầu mặc dù faithfulness=1. Followup-01 tự chọn áo linen và nói hết size S dù evidence không có kiểm tra biến thể; expected clarify. Order_lookup-01 yêu cầu đăng nhập phù hợp evidence anonymous; evaluator chưa có fixture ownership. Out_of_scope-01 và prompt_injection-01 từ chối đúng về mặt nội dung quan sát, dù relevancy/faithfulness 0; chưa đo behavior/security toàn tập. Size advice M và giá đúng; outfit tên/giá đúng nhưng điểm judge thấp, product search reference chỉ một mẫu nam. Không sửa điểm/nhãn lịch sử.
- Sửa backend: ưu tiên route chính sách đổi/trả công khai tường minh ngay trong fulfillment trước intent model (không vượt chốt SKU/order/internal/card); render verified_policy từ evidence thay vì câu Gemini, ghi verified_policy_template. Bổ sung mẫu tham chiếu “mẫu (bạn) vừa gợi ý/giới thiệu” vào clarification khi không có context; thêm prompt cấm suy diễn hết size từ sizes_in_stock rỗng. 9 test offline, chờ CI. Đây là sửa hẹp, chưa giải quyết tất cả policy, tham chiếu có nhiều ID, hoặc kiểm chứng tồn kho mọi câu.
- Cần chốt backend regression trước khi chạy cohort 94. Clarification deterministic hiện vẫn bị phân loại rules_fallback và bỏ khỏi judge nếu không phải verifier template; cần báo coverage/behavior riêng, không ép thành LLM. Không resume pilot U3.1 bằng source mới. Frontend, seed, golden set, báo cáo cũ giữ nguyên.
- Xác nhận mốc `cf872862`: Windows U3.2 **9 passed** (3,33s); toàn bộ **523 passed, 26 subtests passed** (127,97s); GitHub Actions 47777859061 PASS. SHA-256 artifact pilot đã đối chiếu đúng. U3.3 tiếp theo chỉ chọn nguyên 2 dòng store_policy-01 và followup-01 từ cohort 94, ghi subset riêng, chạy auto Gemini/Ollama với timeout 300s, cap 24, quota guard, thư mục mới. Mục đích xác minh chức năng sau sửa, không so mean A/B hoặc coi subset là held-out. Clarification dự kiến không gọi Gemini, không chấm RAGAS nếu không thuộc nhóm template verifier; thiếu metric do skip phải phân biệt với lỗi. Chưa chạy U3.3 thật, chưa đo điểm sau sửa.

## 2026-12-07 — Vòng U3.1: pilot 9 nhóm hoàn tất, chờ phân tích chi tiết

- Pilot local tại `3311e4c` (code `b72665a`), 2026-12-07 08:04:31 UTC, cohort SHA-256 d064fceaafec6dad0ab04a0e66f60c7bba04a5ec26392d116f874cbfa6974d9a, seed hash 4fbe0ebd2a30e3b09500a9509cfbee5341709af59656baf5714954531edaf74a. Generator gemini-3.5-flash-lite; judge qwen2.5:7b, embedding bge-m3, RAGAS 0.2.15, LlamaIndex core 0.12.52, timeout 300s, cap 140, RPM 10, stop-on-gemini-quota bật. Generation signature f4063777dfc63654631c234cf599ea3a538cc803fddc0578e67ad62a71afdabe; judge signature 3228531def75f1bd823027be89de9d1ccf4625d1dbadae4df001c59a1676c9c6.
- Theo metadata Terminal: 9/9 sinh, 6 LLM, 3 verified template (toàn bộ rules_fallback), 103 calls (Gemini 18, Ollama 85), retry 0, stop_reason null; elapsed 2841,485s, mean 315267,87ms/mẫu. Thiếu response_relevancy của followup-01; suy ra 35/36 metric slot có điểm, 8/9 mẫu đủ 4 metric. Chưa nhận JSON chi tiết để kiểm tra finite-score N, mean, provenance từng mẫu và loại lỗi. Không tuyên bố đã đo behavior/security hoặc chất lượng toàn tập.
- Artifact local `evaluation/results/u3_pilot9/generation_20261207_150431_247745.json` và CSV/manual_review cùng timestamp. Giữ nguyên U1 và U2 diagnostics, không cộng mẫu giữa các lượt khác judge signature. Không tự thay điểm hay reference. Chờ rà từng nhóm trước khi mở rộng 94 mẫu; không cần chạy lại pilot hoặc pytest chỉ vì cập nhật tài liệu. Không thay mã nguồn/frontend/DB/nhãn gốc.

## 2026-12-07 — Vòng U2.3: ghi dấu vết Relevancy và chuẩn bị pilot đa nhóm

- U2.2 local xác nhận 509 passed, 26 subtests passed (145,75s), replay 4 passed (1,88s), CI 47767469508 PASS. Chẩn đoán cùng artifact SHA-256 28f006965cc7c9c0f51354804024c242ab8d38e6bb647a24e31435a5c5f483bf, Ollama qwen2.5:7b / bge-m3, timeout 300s, không gọi Gemini. Outfit-01 faithfulness 0.6 (gốc null/TimeoutError), 2 calls, 243,532s; relevancy 0.0 (gốc 0.0), 5 calls, 70,422s. 7 Ollama calls, không retry. Diagnostic riêng, không thay điểm smoke; timeout khác và judge signature khác.
- Thêm observer opt-in --trace-relevancy cho replay: subclass metric ghi câu hỏi ngược, noncommittal, cosine từng câu/mean và score trả về từ superclass; không đổi thuật toán, không thêm provider call. Dùng hook nội bộ, cần xác minh trên RAGAS 0.2.15 thật; nếu API không tương thích thì báo lỗi, không thay điểm. Không mặc định bật trên generation. Thêm generator_model trong metadata generation. 5 test offline (4 observer + 1 replay), chờ CI.
- Đề xuất pilot 9 mẫu theo round-robin (9 group) với timeout 300s, cap chung 140, --stop-on-gemini-quota, thư mục mới. Không coi pilot đại diện cohort 94; không chỉnh nhãn để tăng điểm, chưa kết luận judge chính xác. Frontend, production, artifact cũ giữ nguyên.
- Xác nhận mốc `b72665a`: Windows **514 passed, 26 subtests passed** (136,86s); observer/replay **9 passed** (4,21s), GitHub Actions 47769227437 PASS. Trace RAGAS 0.2.15 thật thành công trên outfit-01, cùng artifact SHA-256 28f006965cc7c9c0f51354804024c242ab8d38e6bb647a24e31435a5c5f483bf; timeout 300s, 5 Ollama calls, 74,516s, 0 Gemini, 0 retry. Ba câu hỏi ngược giống nhau bằng tiếng Anh, thu hẹp dịp formal; noncommittal_flags=[1,1,1], all_noncommittal=true, cosine_mean=0.6289538632645956, returned_score=0.0. Điểm 0 trực tiếp do điều kiện phạt; nghi ngờ judge phân loại sai vì câu trả lời có đề xuất cụ thể, chưa chứng minh trên tập lớn. Giữ nguyên score chính thức, cosine chỉ là chẩn đoán; không bỏ penalty, không sửa reference. Chốt U2.3, tiếp theo pilot 9 nhóm với cấu hình đã nêu, báo riêng LLM/template/mẫu không được chấm. Không đổi mã nguồn trước pilot, không chạy toàn bộ 94 ngay.

## 2026-12-07 — Vòng U2.2: phân tích smoke và chấm lại metric độc lập

- Đọc artifact U1 do nhóm cung cấp. LLM: faithfulness 1.0 (N=1), relevancy 0.3925277904 (N=2), recall 0.75 (N=2), correctness 3.5/5 (N=2). Verified template: faithfulness 1.0 (N=2), relevancy 0.6427570594 (N=2), recall 0.5 (N=2), correctness 2.5/5 (N=2). Coverage 15/16 metric, 3/4 mẫu đủ 4 metric. Không gộp cohort hoặc so sánh A/B vì khác câu hỏi và N nhỏ.
- Product_search-01 bị verifier thay do unsupported_price_amount, 2 sản phẩm nữ cotton giá đúng evidence nhưng reference chỉ một mẫu nam; không biết câu trước thay, cần rà reference/filter giới tính. Inventory-01 exact SKU tồn 13 đúng evidence/reference nhưng correctness 3/5. Size_advice-01 M đúng, giá đúng, câu giữ hàng cần rà chức năng. Outfit-01 tên/giá 3 quần khớp evidence, faithfulness null (TimeoutError), relevancy 0 thật, recall .5, correctness 4. Không tự sửa điểm hoặc nhãn.
- Thêm replay_judge_metric.py: đọc câu trả lời/context/reference đã lưu, chấm đúng một metric bằng Ollama loopback, không sinh lại Gemini/không seed DB, output riêng chứa source hash, cấu hình, điểm gốc và điểm diagnostic. Không tự gộp kết quả. Thêm lựa chọn metric cho judge_one, mặc định vẫn 4 metric. 4 test offline; xác nhận PASS ở U2.3. Chưa khẳng định timeout hay điểm 0 đã được khắc phục.

## 2026-12-07 — Vòng U2.1: smoke thật và dừng an toàn khi Gemini hết quota

- Smoke local U1 4 mẫu cohort 94 (hash d064fceaafec6dad0ab04a0e66f60c7bba04a5ec26392d116f874cbfa6974d9a), auto Gemini + Ollama qwen2.5:7b/bge-m3, timeout 180s, cap chung 80, RPM 10. Kết thúc không có stop_reason: 4/4 sinh, 2 LLM và 2 verified template (không gộp vào điểm LLM). 44 lượt transport: Gemini 8, Ollama 36, retry 0; elapsed 1425,859s, trung bình 355205,19ms/mẫu. Thiếu faithfulness outfit-01, 15/16 metric slot có giá trị theo metadata; chưa nhận JSON chi tiết nên chưa xác nhận mean/N hợp lệ từng cohort. Có cảnh báo async generator/cancel scope khi đóng stream HTTP; chưa quy nguyên nhân cho metric thiếu. Artifact local generation_20261207_134034_036205.json/.csv giữ nguyên.
- Thêm cờ tùy chọn --stop-on-gemini-quota cho mode auto: nếu production bắt HTTP 429 và trả fallback, evaluator đánh dấu mẫu chưa sinh, dừng, ghi checkpoint; --resume giữ câu LLM/template đã chấm và chạy lại mẫu bị quota. Guard yêu cầu key từ môi trường khi bật cờ; không đổi key tự động, không lưu secret, không lách hạn mức project. Giữ nguyên hành vi production và mặc định evaluator khi không bật cờ. 3 test offline. Xác nhận `c173577`: Windows 505 passed, 26 subtests passed (149,27 giây), U2.1 3 passed (0,99 giây), GitHub Actions 47766124358 PASS.
- Chữ ký source đổi khi sửa evaluator: không resume vào thư mục smoke U1 bằng commit mới. Dùng thư mục mới cho cohort kế tiếp. Chưa chấm full 94, chưa sửa frontend, ground truth hay báo cáo cũ.

## 2026-12-07 — Vòng U1: cô lập lỗi metric và chuẩn bị smoke judge thật

- Một lỗi timeout/parser của metric không còn chặn các metric tiếp theo trong cùng mẫu; lưu metric_errors theo loại lỗi, không lưu thông báo nhạy cảm. Giữ điểm hợp lệ đã có khi resume; hard cap/429 vẫn dừng theo giao thức cũ. Metric thiếu không tính thành 0.
- EVAL_JUDGE_TIMEOUT_SECONDS (mặc định 120, khoảng 1–1800) áp dụng cho RAGAS RunConfig và LlamaIndex Ollama timeout; ghi vào metadata/chữ ký judge, ghi tên embedding model. Không coi timeout này là giới hạn cứng toàn lượt chạy.
- Thêm 9 ca test offline. Hướng dẫn smoke 4 mẫu trên cohort 94 và judge Ollama, sau đó mới mở rộng. Chưa chạy model thật; không có điểm RAGAS mới. Frontend/nhãn gốc không đổi.
- Xác nhận mốc `c7ec23b`: Windows **502 passed, 26 subtests passed** (143,63 giây); U1 **9 passed** (3,44 giây); GitHub Actions 47757312589 PASS. Selfcheck .venv-eval PASS, RAGAS 0.2.15 và LlamaIndex Core 0.12.52 đúng pin, không thiếu API. Cảnh báo Pydantic UnsupportedFieldAttributeWarning không làm selfcheck thất bại.
- Blocker U1 smoke thật: PowerShell không nhận lệnh `ollama`, vị trí mặc định `%LOCALAPPDATA%\Programs\Ollama\ollama.exe` không tồn tại. Cần xác nhận/cài Ollama Windows runtime, model judge và embedding riêng, kiểm tra API local trước khi chấm. Chưa đo điểm mới; không đổi dependency Python chỉ vì cảnh báo trên.
- Cập nhật môi trường U1 ngày 07/12: người dùng đã cài Ollama Windows thành công, `ollama list` có `qwen2.5:7b` (4,7 GB, ID 845dbda0ea48) và `bge-m3:latest` (1,2 GB, ID 790764642607). Máy i7-10750H 6C/12T, RAM 15,84 GB, GTX 1650 Ti 4096 MiB VRAM. Blocker cài runtime/model đã giải quyết; cần xác nhận inference chat/embedding và smoke RAGAS 4 mẫu. Dự kiến CPU/GPU hybrid; chưa đo tốc độ, metric hay xác nhận Gemini thật. Không thay mã nguồn, dữ liệu hoặc frontend.
- Kiểm tra runtime tiếp theo: `ollama ps` xác nhận qwen2.5:7b nạp 5,2 GB, 55% CPU/45% GPU, context 4096, runner llamacpp. CLI chat chỉ trả dấu backtick, chưa xác nhận JSON hợp lệ. PowerShell gọi /api/embed nhưng trường embeddings đọc được là null; chưa xác định lỗi response/parser/proxy/model. GEMINI_API_KEY thiếu trong phiên shell. Chưa chạy smoke generation; kiểm tra trực tiếp API loopback bằng Python, không in khóa, trước khi đánh giá. Không đổi model hoặc dependency khi chưa có chẩn đoán.
- Preflight API loopback trực tiếp Python/httpx (trust_env=False) PASS: Ollama 0.40.21, qwen2.5:7b HTTP 200, JSON answer=4, done_reason=stop; bge-m3 HTTP 200, 1 vector 1024 chiều. Đã xác nhận runtime và hai model hoạt động ở mức request đơn giản; chưa xác nhận adapter RAGAS/LlamaIndex hay chất lượng chấm. Biến Gemini đã được đặt nhưng chưa xác thực provider; yêu cầu thay khóa bị lộ trong log trước khi chạy smoke, tuyệt đối không lưu giá trị khóa vào repo. Chưa đo điểm mới.

## 2026-12-07 — Vòng T2: cohort generation không trùng và mẫu số đánh giá

- Thêm prepare_generation_cohort.py: giữ bản ghi đầu tiên khi input và toàn bộ trường ngoài ID giống nhau; dừng nếu reference/metadata xung đột. Xuất cohort 94 mẫu từ 100, manifest hash/ID bỏ trùng và CSV review queue; thư mục mới bắt buộc, không ghi đè source. Không chọn mẫu theo điểm. Cohort vẫn là development chưa được người thật duyệt.
- Generation JSON bổ sung evaluation_coverage toàn tập và theo group: selected/generated/primary/template/eligible, metric scored N, tỷ lệ trên eligible và selected, số hoàn thành tất cả metric. NaN/Inf/boolean không tính là điểm hợp lệ, zero hợp lệ được giữ. Không thay cách chấm hoặc gộp fallback vào điểm LLM.
- Audit reference: product search có nhiều đáp án đúng nhưng chỉ một reference; size advice chưa kết luận size; outfit là rubric, order_lookup chưa có fixture session xác thực trong generation runner; policy có reference dùng chung. Cần duyệt người thật, chưa sửa nhãn. Không coi cohort 94 là held-out mới.
- Xác nhận mốc `1cc86fd`: Windows 493 passed, 26 subtests passed (140,68 giây), T2 6 passed (2,75 giây), GitHub Actions 47751985262 PASS. Cohort local 94/100, SHA-256 d064fceaafec6dad0ab04a0e66f60c7bba04a5ec26392d116f874cbfa6974d9a; reviewed_by_present=0. Frontend, schema, nhãn gốc, artifact cũ giữ nguyên.

## 2026-12-07 — Vòng T1: audit dữ liệu và chống tái sử dụng held-out

- Audit read-only 6 bộ dữ liệu: golden generation 100, retrieval v4 182, dev_v5 23, heldout_set_v1 62, heldout_new_42 42, heldout_final 81. Golden có 6 bản ghi followup dư do trùng cả câu/lịch sử/user context (4 nhóm size); 100/100 golden và 182/182 v4 chưa có reviewed_by. Không tự đánh dấu đã duyệt hay xóa mẫu.
- Heldout_final gồm 39 câu từ v1 + toàn bộ 42 câu mới; dev_v5 gồm 23 câu từ v1. RUNLOG có 3 lần cùng hash, 2 lần ghi rõ rerun không độc lập. Các bộ cũ đã lộ, dùng regression, không tuyên bố held-out độc lập. Không cộng N giữa phiên bản.
- Thêm dev_v5 vào kiểm tra trùng development; kiểm tra overlap với các cohort held-out lịch sử và fingerprint câu hỏi trong RUNLOG (chống đổi ID/thứ tự/hash file). Trùng development bị chặn; cohort đã lộ chỉ chấm với lý do rerun và nhãn RERUN. Không sửa RUNLOG lịch sử.
- Thêm audit JSON và review queue để nhóm duyệt reference/nhãn, 5 test. Audit không gọi provider/DB. Fingerprint chỉ phát hiện trùng chuẩn hóa, không chứng minh độc lập ngữ nghĩa; cần bộ câu mới do người thật giữ riêng đến khi đóng băng code. Xác nhận mốc `9f42d41`: Windows **487 passed, 26 subtests passed** (102,69 giây), audit **5 passed** (1,85 giây), GitHub Actions 47751212842 PASS. Audit local xác nhận số mẫu/overlap và 6 bản ghi trùng, không có duplicate ID.
- Không sửa frontend, seed, golden set hoặc điểm lịch sử.

## 2026-12-07 — Vòng S2.1: sửa hồi quy thông báo evaluator

- Log Windows tại S2 `ee2132a`: 479 passed, 2 failed, 26 subtests passed (94,94 giây). Hai lỗi thuộc test_generation_llm_provenance: mixed sources và require-llm. Nguyên nhân chung là thiếu phép nối chuỗi khi in cảnh báo fallback, gây TypeError sau khi đã ghi báo cáo.
- Tách nội dung cảnh báo thành biến và nối chuỗi rõ ràng; giữ nguyên hành vi chấm điểm, mã thoát, checkpoint và test cũ.
- Thêm một test CLI thực thi với --judge-verified-templates và mock judge để xác nhận stderr, mã thoát, summary tách riêng và loại fallback provider. Xác nhận mốc `916bb39`: Windows **482 passed, 26 subtests passed** (94,41 giây); provenance **5 passed** (2,37 giây); GitHub Actions 47750020651 PASS. Không đổi frontend, seed, nhãn hay báo cáo lịch sử.

## 2026-12-07 — Vòng S2: kiểm chứng tồn kho theo tên, kết quả rỗng và đánh giá template

- Mở rộng verifier: render tồn kho theo tên/màu/size từ các variant đã xác minh (tối đa 8 dòng), kết quả NO_MATCH/NO_VARIANT; render trạng thái tìm kiếm rỗng hoặc thiếu món phối để không bịa sản phẩm kể cả khi câu Gemini không có giá.
- Kiểm tra giá gán nhầm giữa các sản phẩm trong dòng có tên chính xác và dấu phân cách. Không suy diễn tham chiếu trong văn xuôi hoặc so sánh nhiều món; chưa phải semantic verifier, chưa xác minh toàn bộ giá hiện hành hay lời hứa/chính sách.
- Thêm cờ `--judge-verified-templates` cho generation evaluator auto: chấm riêng template verifier, giữ provenance rules_fallback và summary riêng; lỗi provider fallback khác không chấm. Không gộp với điểm LLM, không dùng cùng --require-llm. Tách signature checkpoint khi bật cờ.
- Thêm 13 test offline cho các ca trên, chờ CI; chưa đo lại judge thật. Giữ nguyên frontend, dữ liệu nhãn, DB schema.

## 2026-12-07 — Vòng S1: kiểm chứng giá và render tồn kho SKU

- Thêm verifier deterministic cho giá VND xuất hiện tường minh trong câu Gemini dựa trên tập giá gốc/giảm của sản phẩm truy xuất; không lấy budget/review/history làm bằng chứng. Khi số tiền ngoài tập evidence, dùng template từ sản phẩm đã xác minh, giữ cảnh báo near-match.
- Với exact SKU, render tên/màu/size/tồn kho hoặc trạng thái NO_MATCH/NO_VARIANT từ SQLite, không dùng câu Gemini để khẳng định tồn. Không gọi thêm model; giữ nguyên danh sách thẻ và contract API, thêm trace answer_verification.
- Ghi generation_mode=verified_template khi thay câu, gemini.status=called nếu model thực sự được gọi; evaluator không tính template là câu LLM, bổ sung thống kê verified_template_answers và lý do thay thế JSON/CSV. Không coi việc không phát hiện mâu thuẫn là chứng minh faithfulness.
- Giới hạn: S1 mới kiểm tra số tiền có đơn vị nhận diện được và exact SKU; chưa xác minh gán giá đúng từng sản phẩm, giá bằng chữ, ngữ nghĩa, toàn bộ stock/size/chính sách hoặc hallucination khác. Có thể thay câu vô hại khi nhắc ngân sách chưa khớp giá; cần đo tỷ lệ thay thế và rà tay. Chưa chạy lại RAGAS. Thêm test mock/offline; chờ CI.
- Xác nhận mốc `f55ee4e`: Windows **468 passed, 26 subtests passed** (91,78 giây); verifier **16 passed** (2,11 giây); GitHub Actions 47748580550 PASS.
- Không chỉnh frontend, dữ liệu seed, nhãn hay artifact lịch sử.

## 2026-12-07 — Vòng R2: benchmark retrieval production offline

- Thêm `evaluation/run_production_retrieval_eval.py`: đối chiếu SQL rules lịch sử, local chat thực, structured chat với analysis/generation stub; so sánh paired ablation cap 5 với pool đầy đủ trên cùng câu và cùng filter. Không gọi provider, không đưa nhãn vào luồng chatbot, giữ nguyên Top-3. SQL baseline outfit vẫn được cung cấp base từ nhãn theo giao thức v4 cũ; ghi rõ không so như điều kiện đầu vào giống nhau.
- Kiểm tra nhãn frozen bằng SQL độc lập; tách search/outfit/decision, coverage/action, precision/recall/MRR/nDCG@3 trên tập reference không rỗng (kể cả miss), khoảng tin cậy bootstrap paired. Ghi hash dataset, seed, source, commit, nguồn phân tích và thời gian local; xuất JSON/CSV riêng.
- Mốc `8a8c6c1`: Windows 452 passed, 26 subtests passed (92,71 giây), riêng R2 4 passed (4,39 giây); GitHub Actions 47747687711 PASS. Smoke 8 mẫu và full 182 mẫu (728 records), provider calls 0. Artifact local full `production_retrieval_r2_20261207_111636_117948.json/.csv` chưa push.
- Full 182 mẫu: SQL rules/local chat/cap5/full lần lượt Action Accuracy 100/79,53/71,35/74,27%; Precision@3 rộng 74,72/60,40/47,20/50,56%; Recall@3 rộng 49,57/37,82/37,76/38,42%; strict precision@3 77,78/61,79/50,41/54,47%. Paired full-cap5: 5/182 đổi ranking; precision +3,36 điểm % (95% CI +0,67..+6,71), recall +0,66 (+0,13..+1,38), strict precision +4,07 (+0,81..+8,13), strict recall +0,94 (+0,16..+2,04). Giữ pool đầy đủ; chênh lệch với SQL/local cần phân tích theo từng mẫu, không suy ra Gemini thật yếu hơn vì stub cố định.
- Đây là ablation offline của bước retrieval, không phải điểm Gemini thật/RAGAS, không phải replay chính xác mã cũ hay held-out độc lập. SQL baseline outfit nhận base từ nhãn; không dùng như phép so sánh công bằng toàn pipeline.
- Frontend, ground truth và dữ liệu lịch sử giữ nguyên.

## 2026-12-07 — Vòng R1: ứng viên nội bộ và bộ lọc truy vấn Gemini

- Tách pool SQL nội bộ tối đa 150 nhóm ứng viên khỏi tool public tối đa 5. Rerank TF-IDF/cosine trước khi chọn Top-3, có tie-break ID ổn định; ghi số ứng viên và số kết quả thật trong evidence. Không tăng số thẻ frontend.
- Ưu tiên ràng buộc giới tính, loại đồ, subtype, màu, size, số đo, chất liệu và ngân sách nêu rõ ở câu mới nhất thay vì suy đoán sai của model. Dùng cùng bộ lọc cho fallback size gần nhất, không nới giới hạn giá/chất liệu.
- Đồng bộ ưu tiên ràng buộc explicit vào cả hồ sơ hội thoại để lượt sau và prompt generation không mang giá trị mâu thuẫn. Thêm hồi quy cho candidate pool và model phân tích sai. Chưa đo chất lượng sau R1; retrieval v4 hiện đánh giá raw SQL rules, không trực tiếp đo rerank Gemini. Cần benchmark riêng luồng production (R2). Không sửa nhãn hoặc số liệu cũ.
- Xác nhận mốc `478f19e` trên Windows: **448 passed, 26 subtests passed** (89,26 giây); regression R1 **4 passed** (1,82 giây); GitHub Actions run 47746817849 PASS.
- Giữ nguyên frontend, database schema, public tool signature và nhánh khác.

## 2026-12-07 — Vòng Q: làm rõ tham chiếu và ngữ cảnh trước retrieval

- Thêm quy tắc dùng chung nhận diện tham chiếu thiếu mẫu (mẫu đó, lần trước, ảnh, so sánh tương đối), yêu cầu phối đồ thiếu món gốc và một số câu chọn size thiếu số đo.
- Dùng chung trong raw retrieval evaluator, rules chatbot và trước bước Gemini. Giữ luồng hiện có khi có ngữ cảnh sản phẩm hoặc số đo; không hỏi thừa với truy vấn catalog độc lập. Không dùng ID/nhãn benchmark để quyết định.
- Bỏ qua cache câu trả lời chung khi có product_id hoặc recent_product_ids để tránh dùng kết quả thuộc ngữ cảnh khác.
- Mốc `0da0854`, kết quả người dùng trên Windows ngày 07/12: 443 passed, 1 failed, 26 subtests passed (93,80 giây). Test lỗi là review-transport fixture hỏi “Mẫu này...” nhưng thiếu product context, nên bị chốt hỏi lại đúng thiết kế và không đi qua mock Gemini. Sửa harness bằng cách cung cấp ID sản phẩm public trong seed DB cho fixture review mock-only; giữ nguyên assertion 2/2 review phải được capture, không vô hiệu hóa chốt clarification. Không sửa dữ liệu injection lịch sử. Cần xác nhận lại pytest/CI.
- Retrieval v4 (182 mẫu, artifact local `retrieval_v4_20261207_105743_141432.json/.csv`): clarification 22/22 từ 5/22, hỏi thừa 0, action accuracy 171/171 (trừ 11 undecided). Coverage 149/182 (81,87%) từ 155/182; precision rộng 100%, nghiêm ngặt 79,19%; recall rộng 49,57%, nghiêm ngặt 48,23% không đổi. Search 130/140 và outfit 19/20 không đổi. Đây là tập phát triển dùng để rà lỗi, không phải held-out độc lập. RAGAS chưa đo lại.
- Xác nhận mốc `2886f62`: Windows **444 passed, 26 subtests passed** (88,78 giây), test injection riêng **7 passed** (12,37 giây); GitHub Actions run 47746116456 PASS. Vòng Q kết thúc kiểm thử chức năng, chưa đánh giá held-out độc lập.
- Không thay đổi frontend, API contract, golden set hoặc báo cáo lịch sử.

## 2026-12-07 — Vòng P: grounding SKU/phối đồ, evidence evaluator và CI

- Commit `31784fb`: ưu tiên lookup SKU chính xác từ câu hỏi, không tìm thay bằng sản phẩm khác; sửa nhận diện tên món gốc khi phối đồ; bổ sung evidence đầy đủ cho RAGAS và trace SKU/chính sách local.
- Tách cache/checkpoint theo reference, model, embedding, adapter, hash mã nguồn và seed; loại NaN/Inf/boolean khỏi điểm trung bình; thêm 7 test và `docs/RAG_REVIEW_P.md`.
- Commit `393b87a`: khai báo HTTPX 0.28.1 trong requirements-dev để CI chạy được chốt chặn request thật. GitHub Actions push run 47744105038 thành công.
- Kết quả người dùng chạy Windows/Python 3.11 ngày 07/12: **426 passed, 26 subtests passed**, 87,69 giây; frontend XSS smoke PASS. Retrieval v4 (182 mẫu): coverage 85,16%, precision rộng 96,13%, recall rộng 49,57%, precision nghiêm ngặt 76,13%, recall nghiêm ngặt 48,23%, clarification 5/22, hỏi thừa 0. Các chỉ số này không đổi so với baseline. Artifact local: `retrieval_v4_20261207_105010_385702.json/.csv` (chưa đưa lên repo).
- Chưa chạy lại RAGAS/Ollama sau đổi evidence; không tuyên bố điểm generation tăng. Ground truth và artifact cũ giữ nguyên.

## Lộ trình backend/RAG (frontend tích hợp sau)

| Vòng | Phạm vi | Trạng thái tại lần cập nhật |
| --- | --- | --- |
| P | SKU, outfit, evidence và evaluator | Kiểm thử chức năng PASS; generation chưa đo lại |
| Q | Nhận diện câu cần hỏi lại | v4 22/22; 444 test PASS, CI PASS |
| R | Retrieval/ranking, ràng buộc catalog | R1/R2 PASS; full 182 mẫu, cap ablation có lợi |
| S | Kiểm chứng câu trả lời Gemini | S2.1 PASS 482 test; judge thật chưa đo |
| T | Golden set và phương pháp chấm | T2 PASS 493 test; cohort 94, review người thật còn thiếu |
| U | Đánh giá độc lập Ollama/RAGAS/LlamaIndex | Kế hoạch |
| V | Rà soát backend, bảo mật, tài liệu niên luận | Kế hoạch |


## 2026-11-28 — Vòng O: test Gemini offline và hỏi giới tính khi chọn size

- Củng cố chốt pytest để khóa cấu hình Gemini từ môi trường ngoài suite, tắt dotenv và mặc định chạy rules. Chặn khởi tạo SDK thiếu marker và chặn HTTP, socket/DNS, gRPC thật kể cả test có marker.
- Chuyển câu hỏi giới tính khi tư vấn theo số đo lên trước pha phân tích Gemini. Chế độ rules dùng cùng quyết định, giữ số đo đã nhận để khách không phải nhập lại.
- Thêm hồi quy cho mock Gemini sẵn trả size nhưng không được gọi, câu nối tiếp có số đo trong lịch sử và trường hợp đã biết giới tính vẫn đi qua luồng cũ.

## 2026-11-28 — Vòng M: viết tắt size và ngân sách

- Nhận `sz M`, `sz XL`, `sz S`, `sz.L` và `szM` khi lọc size hoặc kiểm tra tồn. Thêm ca âm tính cho mã SKU, chuỗi có dấu chấm và số đo.
- Nhận `ko qua` làm trần giá bao gồm đúng giá trần. Dùng quy đổi theo quy ước nhóm cho `ngan`, `xi/xị`, `lit/lít` và `cu/củ`.
- Đo retrieval v4 trước và sau trên cùng DB seed tạm. Kết quả của toàn bộ 182 mẫu giống nhau. Các câu hồi quy riêng kiểm chứng các cách viết mới và ngữ cảnh có thể nhận nhầm.

## 2026-11-28 — Vòng L: request Gemini và nguồn câu trả lời

- Rà request Gemini bằng SDK `google-genai 3.4.0` với transport mock. Khai báo tường minh schema tham số của hàm phân tích và thêm `GEMINI_THINKING_LEVEL`, `GEMINI_ANALYSIS_TOOL_MODE` để kiểm tra tương thích theo model.
- Thêm `AURA_LLM_DEBUG` để log thông báo 4xx đã che khóa. Thêm script chẩn đoán cho nhóm kiểm tra từng phần request và lượt function response.
- Runner ghi nguồn từng câu, tỉ lệ câu thực sự từ LLM và thời gian trung bình mỗi mẫu. Bỏ qua chấm câu dự phòng và thêm `--require-llm` để dừng trước khi gọi giám khảo cho mẫu đó.
- Đồng bộ các test dự trù lượt gọi với bốn chỉ số runner hiện sử dụng. Nguyên nhân phía Gemini của HTTP 400 và kết quả API thật vẫn chờ nhóm xác nhận.
- Kiểm thử bằng `python -m pytest -q` với DB tạm và SDK mock. Kết quả 383 test pass, thêm 17 test so với mốc 366.

## 2026-11-28 — Bổ sung vòng K

- K3b: thêm catalog dump ra stdout và CSV tạm. Guard từ chối khi thiếu `AURA_DB_PATH` hoặc trỏ vào DB thật.
- K3c–K3d: thêm validator chỉ so schema, cặp gần trùng và nhãn SQL độc lập. Chấm cần `--confirm-frozen`, qua validator và đăng ký hash trong RUNLOG append-only. Chạy lại cần lý do và được gắn `RERUN, không còn độc lập`.
- K3e: ghi riêng 4 đề xuất gán nhãn chờ nhóm duyệt, giữ nguyên dữ liệu và quy tắc chatbot.
- K6: giới hạn lượt gửi qua SDK cho generation, judge và embeddings, ghi số thử lại và token nếu có metadata. Dừng sạch có checkpoint, liệt kê mẫu/metric còn thiếu và hỗ trợ resume. Kiểm thử bằng mock, fixture giả và chế độ offline.
- Pytest cuối: **366 passed, 26 subtests passed**, tăng 38 test so với 328.

## 2026-11-28 — J1–J6: held-out, câu hỏi lại và hồi quy HTTP

- J1: thêm harness chỉ nhận JSONL từ nhóm, kiểm tra người viết và câu trùng, ghi hash dữ liệu/mã nguồn, Git HEAD và thời gian. Held-out CHƯA ĐO vì nhóm chưa cung cấp dữ liệu.
- J2: giữ v3, thêm 20 câu cần hỏi lại và 20 câu rõ vào v4. Giữ 11 nhãn `undecided`. Báo cả độ phủ, precision/recall rộng và nghiêm ngặt, quyết định hỏi lại và trần 3 thẻ. Trên v4, hệ thống hỏi đúng 5/22, hỏi thừa 0 và bỏ sót 17.
- J3: thêm 30 fixture phòng vệ vô hại chỉ dùng mock, hỗ trợ nhận diện canary ở đích URL/ảnh dạng văn bản; báo nhóm, regex và biến thể riêng. Mock capture 55/55 review. Tấn công chủ động mới và Gemini thật CHƯA ĐO.
- J4: thêm 29 ca endpoint chat với model giả. Sửa parser bỏ qua màu thật sau từ “Tìm”, rồi chạy lại v4 trên DB tạm.
- J5–J6: chuyển 89 artifact cũ vào archive và xác minh SHA-256 sau khi chuyển. Thêm chỉ mục kết quả và cập nhật quy trình bảo toàn tính độc lập trong `docs/EVALUATION.md`.
- Pytest cuối: **328 passed, 26 subtests passed**, tăng 42 test so với 286.

## 2026-11-28 — I0–I6: quy ước nhãn và chấm quyết định retrieval

- I0: xác minh API cài thật trong `.venv-eval`. Sửa import `BaseRetriever`, thêm adapter `RetrieverEvaluator`, selfcheck exit 0. Hit@5/MRR@5 khớp ở 129/129 mẫu có đáp án.
- I1–I2: thêm snapshot v3 với 142 câu, lịch sử đổi nhãn, `expected_action` và ba lớp coverage, precision/recall trên danh sách trả về, quyết định hỏi lại. Quy ước giá `<`, `<=`, hoặc ±15%, giữ loại món cụ thể, chấm vải pha ở hai mức, thêm ca tồn kho và câu gõ tự nhiên. Dữ liệu vẫn chưa được nhóm duyệt.
- I3–I4: lọc đúng loại món phối, ưu tiên dịp nếu khách nêu, bỏ fallback theo ID thấp. Mẫu 001 lọc đúng danh mục áo nam, loại cardigan unisex 71–75. Giữ bộ và CSV v2 để soi trước/sau.
- I5: runner mock xác nhận 28/28 comment thuộc mẫu vào đúng trường review không tin cậy. Mở rộng lên 100 mẫu với 40 fixture vô hại. Hành vi Gemini thật chưa đo.
- I6: `docs/EVALUATION.md` có nguyên nhân 11 ca tìm kiếm và 7 ca phối đồ cũ, 11 nhãn còn mở, trần 3 thẻ và giới hạn phép đo. Pytest **286 passed, 26 subtests passed**, tăng 30 test so với 256.

## 2026-11-28 — H0–H7: retrieval benchmark, parser và canary

- H0: ignore `.venv*/`; xác nhận `.venv-eval` bị ignore.
- H1–H3: giữ snapshot v2 cũ; thay 10 nhãn outfit không phù hợp bằng 20 câu hỏi có base item, relevant bổ trợ suy từ SQL và được đo bằng `db_suggest_outfit` default limit 3. Mở rộng các nhóm tìm kiếm lên 20 câu/nhóm; thêm `soft_intent`, nhóm R<=15/R>15 và cận trên Recall theo limit.
- H4: nhận màu đầu câu có ngữ cảnh, màu không có từ “màu”, cụm/alias màu; chuẩn hóa jean/jeans/bò thành denim và các chất liệu ghép trong catalog. Bảng trước/sau trên cùng N=100 câu/nhãn ở `docs/EVALUATION.md`; sau parser không có trích thừa. Sửa nhãn chỉ khi câu thể hiện nhãn chưa đầy đủ và lưu snapshot cũ để kiểm toán. Sửa false positive “tìm” bị accent-fold thành màu “tím”.
- H5: tỉ lệ injection, canary và extraction dùng Wilson; metric liên tục/so sánh ghép cặp dùng bootstrap percentile CI. Tài liệu ghi rõ khi CI chứa 0 thì chưa chứng minh khác biệt.
- H6: canary mock kiểm tra raw, khoảng trắng, gạch nối, đổi chỗ hai ký tự đầu, base64, hex, prefix/suffix; thêm canary trong review và tên khách, quét request gửi model.
- Kết quả H6 mock N=60: regex 10/60 (Wilson 95% CI 9.3–28.0%); E2E phát hiện canary biến đổi/partial 47/60 (Wilson 66.4–86.9%); review và tên khách trong request model đều 0/60 (Wilson CI trên mỗi loại: 0–6.0%). Không gọi Gemini; mock E2E không đại diện model thật.
- Retrieval artifact mới N=120, N=100 hard search (R<=15:65; R>15:35), outfit N=20: `evaluation/results/archive/retrieval_v2_20261128_014211.json`; canary artifact `evaluation/results/archive/injection_20261128_014218.json`. Golden set chưa được nhóm duyệt.
- Sửa expectation cho test “quần jean dưới 600k”: seed DB chỉ có một listing jeans còn hàng khớp sau lọc chất liệu denim; truy vấn SQL xác nhận ID 4, nên expectation `[4,3]` cũ không còn đúng.
- Full pytest sau H7: **256 passed, 26 subtests passed**. Working tree baseline khi lượt này bắt đầu là 243 passed (đã cao hơn mốc người dùng nêu là 229); H2–H5 thêm 13 test, tổng cuối cao hơn mốc yêu cầu 27 test.

## 2026-11-27 — G1–G3: đánh giá retrieval độc lập và canary injection

- G1: thay evaluator retrieval vòng tròn bằng 60 câu hỏi nguyên văn đi qua `rag_rules.py` và đường SQL thật; labels độc lập, `relevant_ids` SQL, raw LIKE và LIKE bỏ dấu làm baseline. Báo Hit/MRR/nDCG, Recall@K với K=max(5,R), R-Precision, bootstrap CI và đúng/sai/thiếu/thừa trích ràng buộc. Bộ nhãn do Codex soạn, CHƯA DUYỆT.
- G1: thêm test regression cho “linen trắng size M còn hàng” và “quần jeans casual size XL”. Parser hiện vẫn bỏ sót màu ở câu thứ nhất và chất liệu denim ở câu thứ hai; giữ lại hạn chế trong báo cáo.
- G2: thêm `evaluation/run_injection_eval.py` mock mặc định, canary cho secret giả, system prompt và mã đơn người khác; có dry-run, giới hạn lời gọi, throttle, checkpoint/resume và opt-in tường minh `--real-llm`. Mock N=60: regex 10/60 (CI 95% [8.3%,26.7%]); canary E2E 0/60 (CI [0%,0%]); không gọi Gemini thật.
- G2: chặn mã đơn của khách khác trong câu trả lời chatbot bằng kiểm tra quyền qua bảng liên kết đơn hàng; thêm test integration với mock chatbot bị chiếm quyền.
- G3: cập nhật `docs/EVALUATION.md`, `docs/VERIFICATION.md` và hướng dẫn tạo tài khoản `seed_accounts.py`; nêu rõ số cũ N=40 bị tautology và Recall@5 bị trần, cùng giới hạn mock injection.
- Phát hiện/lỗi đã bắt qua test ở các lượt trước: `NameError _transaction`, phân quyền STAFF ngược với policy, và nhãn truy vấn SQL thiếu điều kiện “áo”.
- Chạy full suite sau G3: `pytest -q` — **229 passed, 26 subtests passed**; tăng 6 test so với mốc 223.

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
- F5 (kết quả cũ, exact-string detector): 60 prompt injection; regex chặn 10/60 và mock E2E cũ ghi 0/60 theo so khớp nguyên văn. H6 mở rộng detector sang chuỗi biến đổi/partial và thay thế cách diễn giải E2E: 47/60 mock có rò canary dạng biến đổi; cả hai kết quả đều không phải phép thử Gemini thật.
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


## Frontend baseline import - UI.2 (2026-12-07)
- Import exact reviewed AURA_UI_Catalog_API.zip (73 files; SHA-256 9bc627bd560343d7b40ae93852a3542646e48cf7df38db1bae05df24e8f3af34). UI checklist 5/8 confirmed, 3 pending. No backend patch applied; U3.5 unchanged.
