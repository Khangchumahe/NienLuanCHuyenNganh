<!-- WORD_LAYOUT A4; margins top=3 cm bottom=3 cm left=3.5 cm right=2 cm; Times New Roman 13 pt; line spacing 1.2 -->

# BÌA NGOÀI

**TRƯỜNG ĐẠI HỌC CẦN THƠ**\
**TRƯỜNG CÔNG NGHỆ THÔNG TIN – TRUYỀN THÔNG**

**NIÊN LUẬN NGÀNH KỸ THUẬT PHẦN MỀM**

**Đề tài**

**AURA FASHION — HỆ THỐNG BÁN HÀNG THỜI TRANG TÍCH HỢP TRỢ LÝ TƯ VẤN VÀ THANH TOÁN VNPAY SANDBOX**

**Sinh viên thực hiện**

Nguyễn Đức Khang — B2303874\
Nguyễn Trường Thịnh — B2303905\
Trịnh Hoàng Nam Phương — B2303895

**Khóa** [CẦN SINH VIÊN BỔ SUNG: khóa của nhóm.]

**Cần Thơ, [CẦN SINH VIÊN BỔ SUNG: tháng/năm nộp.]**

<!-- PAGE_BREAK -->

# BÌA TRONG

**TRƯỜNG ĐẠI HỌC CẦN THƠ**\
**TRƯỜNG CÔNG NGHỆ THÔNG TIN – TRUYỀN THÔNG**\
**KHOA CÔNG NGHỆ PHẦN MỀM**

**NIÊN LUẬN NGÀNH KỸ THUẬT PHẦN MỀM**

**Đề tài**

**AURA FASHION — HỆ THỐNG BÁN HÀNG THỜI TRANG TÍCH HỢP TRỢ LÝ TƯ VẤN VÀ THANH TOÁN VNPAY SANDBOX**

| Người hướng dẫn | Sinh viên thực hiện |
|---|---|
| [CẦN SINH VIÊN BỔ SUNG: học hàm, học vị và họ tên giảng viên hướng dẫn.] | Nguyễn Đức Khang — B2303874 |
| | Nguyễn Trường Thịnh — B2303905 |
| | Trịnh Hoàng Nam Phương — B2303895 |
| | Khóa [CẦN SINH VIÊN BỔ SUNG: khóa của nhóm.] |

**Cần Thơ, [CẦN SINH VIÊN BỔ SUNG: tháng/năm nộp.]**

<!-- PAGE_BREAK -->

# LỜI CẢM ƠN

Nhóm thực hiện trân trọng cảm ơn quý thầy cô Khoa Công nghệ phần mềm, Trường Công nghệ Thông tin – Truyền thông, Trường Đại học Cần Thơ đã trang bị kiến thức và phương pháp thực hiện đề tài. Nhóm xin gửi lời cảm ơn đến giảng viên hướng dẫn đã dành thời gian góp ý về phạm vi, thiết kế và cách trình bày kết quả niên luận.

# MỤC LỤC

<!-- WORD_FIELD TOC_HEADINGS -->

- Lời cảm ơn
- Danh mục hình ảnh
- Danh mục bảng biểu
- Tóm lược và Abstract
- Giới thiệu
- Chương 1. Mô tả bài toán
- Chương 2. Thiết kế và cài đặt giải pháp
- Chương 3. Kiểm thử và đánh giá
- Kết luận
- Tài liệu tham khảo
- Phụ lục. Hướng dẫn cài đặt và sử dụng

# DANH MỤC HÌNH ẢNH

<!-- WORD_FIELD TOC_FIGURES -->

- Hình 1.1. Use Case của khách và cổng thanh toán
- Hình 1.2. Use Case của Staff và Admin
- Hình 2.1. Kiến trúc tổng thể AURA Fashion
- Hình 2.2. Trình tự tạo đơn và giữ tồn
- Hình 2.3. Trình tự thanh toán và đối soát VNPay Sandbox
- Hình 2.4. Luồng xử lý truy vấn Stylist
- Hình 2.5. Quan hệ dữ liệu catalog, tài khoản và đơn hàng
- Hình 2.6. Quan hệ dữ liệu thanh toán và vận hành
- Hình 3.1. Minh chứng giao dịch VNPay Sandbox
- Hình 3.2. Minh chứng tư vấn Stylist và trạng thái chỉ mục

# DANH MỤC BẢNG BIỂU

<!-- WORD_FIELD TOC_TABLES -->

- Bảng 0.1. Kế hoạch công việc của nhóm
- Bảng 1.1. Tác nhân và quyền nghiệp vụ
- Bảng 1.2. So sánh các lựa chọn giải pháp
- Bảng 1.3. Yêu cầu chức năng và truy vết
- Bảng 1.4. Yêu cầu phi chức năng và truy vết
- Bảng 1.5. Danh mục Use Case
- Bảng 2.1. Nhóm bảng và quan hệ lưu trữ
- Bảng 2.2. Chỉ mục và trigger
- Bảng 2.3. Nhóm giao diện lập trình ứng dụng
- Bảng 2.4. Môi trường và phụ thuộc
- Bảng 3.1. Chiến lược kiểm thử
- Bảng 3.2. Các trường hợp kiểm thử tiêu biểu
- Bảng 3.3. Kết quả hồi quy tại 0a7d173
- Bảng 3.4. Định nghĩa chỉ số truy xuất
- Bảng 3.5. Kết quả truy xuất lịch sử
- Bảng 3.6. So sánh truy xuất lịch sử tại top 5
- Bảng 3.7. Chỉ số đánh giá câu trả lời
- Bảng 4.1. Đối chiếu kết quả với mục tiêu

# TÓM LƯỢC

AURA Fashion là hệ thống bán hàng thời trang trên nền web, tích hợp trợ lý tư vấn và thanh toán VNPay Sandbox. Đề tài giải quyết ba vấn đề gồm quản lý tồn theo biến thể màu và kích cỡ, duy trì tính nhất quán giữa đơn hàng và thanh toán, và tư vấn sản phẩm từ dữ liệu cửa hàng. Giao diện React giao tiếp với máy chủ Flask. Cơ sở dữ liệu SQLite lưu catalog, đơn hàng, tồn kho và dữ liệu vận hành. Quá trình đặt hàng dùng giao dịch ghi để kiểm tra tồn, giữ hàng và tạo đơn. Việc đối soát VNPay xác minh thông điệp trước khi cập nhật trạng thái thanh toán.

Trợ lý Stylist áp dụng truy xuất tăng cường sinh (Retrieval-Augmented Generation, RAG). Hệ thống lấy dữ liệu phù hợp từ catalog trước khi tạo câu trả lời và có thể bổ sung điểm tương đồng vector theo cấu hình. Ở thực nghiệm truy xuất lịch sử trên 182 câu hỏi phát triển, 155 câu nhận được ít nhất một thẻ sản phẩm, tương ứng độ bao phủ 85,16%. Chỉ số này phản ánh khả năng trả thẻ trong điều kiện thực nghiệm tại thời điểm đo.

Tại commit 0a7d173, bộ hồi quy đạt 6/6 bước, gồm 579 kiểm thử backend và 26 kiểm thử con, 89/89 kiểm thử frontend và 20/20 kịch bản Chromium đầu cuối. Các kịch bản thanh toán tự động sử dụng dữ liệu và phản hồi mô phỏng. Nghiệm thu thủ công VNPay Sandbox và đánh giá so sánh truy xuất từ khóa với truy xuất kết hợp thuộc phạm vi cần bổ sung bằng chứng.

**Từ khóa** — thương mại điện tử, quản lý biến thể, truy xuất tăng cường sinh, đối soát thanh toán, SQLite.

# ABSTRACT

AURA Fashion is a web-based fashion retail system that integrates a styling assistant and VNPay Sandbox payments. The project addresses inventory management for color and size variants, consistency between orders and payments, and product advice grounded in store data. A React interface communicates with a Flask server, while SQLite stores catalog, order, inventory, and operational data. Checkout uses a write transaction to validate stock, reserve items, and create an order. Payment reconciliation verifies gateway messages before updating payment status.

The Stylist assistant uses retrieval-augmented generation (RAG). It retrieves relevant catalog evidence before generating a response and can incorporate vector similarity when configured. In a historical retrieval experiment on 182 development questions, 155 queries received at least one product card, yielding 85.16% coverage. This result measures product-card coverage under the conditions of that experiment.

At commit 0a7d173, all six regression stages passed, including 579 backend tests and 26 subtests, 89 frontend tests, and 20 end-to-end Chromium scenarios. Automated payment scenarios use fixtures and simulated gateway responses. Manual VNPay Sandbox acceptance and a controlled comparison between lexical and hybrid retrieval remain evidence gaps.

**Keywords** — e-commerce, product variants, retrieval-augmented generation, payment reconciliation, SQLite.

# GIỚI THIỆU

## 0.1. Đặt vấn đề

Một mẫu quần áo có thể được bán với nhiều màu và kích cỡ. Mỗi tổ hợp được quản lý theo SKU (Stock Keeping Unit, mã đơn vị lưu kho). Số lượng hiển thị lúc xem sản phẩm có thể thay đổi trước khi khách gửi yêu cầu đặt hàng. Nếu hai khách cùng chọn biến thể cuối, hệ thống cần xác định yêu cầu nào giữ được hàng và phản hồi rõ ràng cho yêu cầu còn lại. Khi cổng thanh toán gửi nhiều thông báo cho cùng một giao dịch, kho và trạng thái đơn phải phản ánh một kết quả nghiệp vụ duy nhất.

Người mua thường mô tả nhu cầu bằng cách kết hợp giá, mục đích sử dụng, kiểu dáng và kích cỡ. Bộ lọc catalog giúp người dùng khai báo điều kiện cụ thể. Stylist bổ sung khả năng diễn đạt nhu cầu bằng tiếng Việt và tra cứu dữ liệu cửa hàng trước khi trả lời. Giá, tình trạng còn hàng và quyền xem đơn là thông tin cần lấy từ hệ thống tại thời điểm xử lý.

## 0.2. Bối cảnh và lịch sử giải quyết vấn đề

Ở Việt Nam, Sách trắng Thương mại điện tử năm 2022 do Cục Thương mại điện tử và Kinh tế số công bố cung cấp bối cảnh về mức độ ứng dụng thương mại điện tử [1]. Trong thanh toán, VNPay cung cấp Sandbox và quy trình tích hợp gồm tạo yêu cầu, nhận thông báo và tra cứu kết quả giao dịch [2], [3]. Các tài liệu này được dùng để xác định phạm vi tích hợp và cách phân biệt chuyển hướng trình duyệt với xác nhận kết quả phía máy chủ.

Ở phạm vi quốc tế, Shopify mô hình hóa biến thể bằng các tùy chọn như màu và kích cỡ, đồng thời hỗ trợ quản lý tồn theo từng biến thể [4]. Trong truy vấn ngôn ngữ tự nhiên, Lewis và cộng sự kết hợp truy xuất tài liệu với sinh câu trả lời để đưa tri thức ngoài mô hình vào quá trình trả lời [5]. AURA Fashion áp dụng ý tưởng truy xuất theo ngữ cảnh cửa hàng, với dữ liệu có cấu trúc về sản phẩm, biến thể và tồn kho.

[CẦN SINH VIÊN BỔ SUNG: tên đề tài liên quan đã thực hiện trong Khoa, tác giả, năm, nguồn tra cứu và kết quả đối chiếu.]

Khoảng trống mà niên luận tập trung xử lý nằm trong phạm vi ứng dụng demo của nhóm. Một luồng mua hàng cần phối hợp ba lớp bằng chứng gồm dữ liệu SKU còn bán được, bản ghi đơn nhất quán khi có yêu cầu đồng thời và kết quả thanh toán đã được xác minh. Tư vấn cần sử dụng cùng nguồn catalog và kiểm tra tồn ở thời điểm trả lời. Các chức năng này được xem xét chung trong một quy trình, từ chọn hàng đến đối soát.

## 0.3. Mục tiêu

- **M1 — Nghiệp vụ cửa hàng.** Xây dựng catalog theo SKU, giỏ hàng, địa chỉ, coupon, đặt hàng và quản lý đơn. Cung cấp công cụ nhập kho và thống kê theo quyền.
- **M2 — Tư vấn Stylist.** Xây dựng trợ lý truy xuất thông tin cửa hàng, định tuyến yêu cầu, kiểm tra bằng chứng và trả lời bằng mô hình hoặc mẫu phù hợp. Đánh giá riêng truy xuất sản phẩm và chất lượng câu trả lời.
- **M3 — Thanh toán và đối soát.** Tích hợp VNPay PAY 2.1.0 trong Sandbox, xử lý Return, thông báo máy chủ IPN (Instant Payment Notification) và truy vấn giao dịch QueryDR. Kiểm thử điều kiện xác nhận và xử lý thông báo lặp.

## 0.4. Đối tượng và phạm vi

Bốn nhóm người dùng gồm khách vãng lai, khách hàng đăng nhập (Customer), nhân viên (Staff) và quản trị viên (Admin). VNPay Sandbox là hệ thống bên ngoài. Gemini và Ollama cung cấp năng lực xử lý ngôn ngữ hoặc vector theo cấu hình. Dữ liệu demo kiểm chứng có 6 danh mục, 150 sản phẩm và 600 biến thể SKU. Phạm vi nghiệm thu đặt trong môi trường thử nghiệm, với catalog mẫu và thanh toán Sandbox. Vận hành bằng tiền thật, tích hợp nhà vận chuyển và đánh giá tải thương mại thuộc hướng phát triển.

## 0.5. Nội dung nghiên cứu và kế hoạch nhóm

Phương pháp thực hiện gồm đặc tả quyền và luồng nghiệp vụ, triển khai theo phân hệ, kiểm thử hồi quy và phân tích thực nghiệm. Các gói việc dưới đây xác định đầu ra có thể kiểm tra. Phân công và thời hạn cần được nhóm xác nhận.

Bảng 0.1. Kế hoạch công việc của nhóm

| Gói việc | Đầu ra cần đối chiếu | Phụ trách và mốc |
|---|---|---|
| Yêu cầu và thiết kế | Ma trận tác nhân, yêu cầu, Use Case, kiến trúc và dữ liệu | [CẦN SINH VIÊN BỔ SUNG: thành viên và mốc bàn giao.] |
| Cửa hàng và vận hành | Catalog, giỏ, địa chỉ, đơn, coupon, kho, dashboard | [CẦN SINH VIÊN BỔ SUNG: thành viên và mốc bàn giao.] |
| Thanh toán | Khởi tạo, Return, IPN, QueryDR và kiểm thử đối soát | [CẦN SINH VIÊN BỔ SUNG: thành viên và mốc bàn giao.] |
| Stylist và thực nghiệm | Định tuyến, bằng chứng catalog, truy xuất, tập câu hỏi và đánh giá | [CẦN SINH VIÊN BỔ SUNG: thành viên và mốc bàn giao.] |
| Kiểm thử và báo cáo | Hồi quy, minh chứng, tài liệu sử dụng và bảo vệ | [CẦN SINH VIÊN BỔ SUNG: thành viên và mốc bàn giao.] |

## 0.6. Đóng góp chính

Đề tài hiện thực hóa quy trình mua hàng thời trang mà tồn kho được giữ theo biến thể trong giao dịch tạo đơn. Hệ thống bổ sung cơ chế đối soát theo trạng thái thanh toán để xử lý thông báo lặp. Stylist liên kết ý định với dữ liệu catalog, cho phép mở rộng từ xếp hạng từ khóa sang kết hợp embedding và duy trì đường trả lời dự phòng. Kết quả được trình bày theo từng mốc, kèm phạm vi của dữ liệu và môi trường kiểm chứng.

## 0.7. Bố cục

Chương 1 mô tả bài toán, tác nhân, yêu cầu và 21 Use Case. Chương 2 trình bày cơ sở lý thuyết, kiến trúc, dữ liệu và cơ chế thực hiện. Chương 3 trình bày kế hoạch, kết quả kiểm thử và đánh giá Stylist. Phần Kết luận đối chiếu M1–M3. Phụ lục hướng dẫn cài đặt và sử dụng theo vai trò.

# CHƯƠNG 1. MÔ TẢ BÀI TOÁN

## 1.1. Bối cảnh nghiệp vụ và tác nhân

Cửa hàng công bố catalog theo danh mục, giá và biến thể. Khách có thể đưa biến thể vào giỏ trước khi đăng nhập. Khi đặt hàng, hệ thống tải lại giá, kiểm tra tính hợp lệ của giỏ và lấy tồn hiện hành. Đơn chờ thanh toán giữ tồn trong phạm vi quy trình lưu trữ. Thay đổi trạng thái đơn và khoản thanh toán được kiểm soát phía máy chủ. Nhân viên vận hành theo quyền được cấp, còn quản trị viên chịu trách nhiệm cấu hình catalog, coupon và theo dõi hệ thống.

Bảng 1.1. Tác nhân và quyền nghiệp vụ

| Tác nhân | Nghiệp vụ |
|---|---|
| Khách vãng lai | Đăng ký, đăng nhập, duyệt catalog, xem đánh giá, quản lý giỏ cục bộ và hỏi Stylist về thông tin công khai. |
| Customer | Mua hàng, quản lý hồ sơ và địa chỉ, yêu thích, đánh giá, xem đơn của mình, thanh toán và đề nghị hủy đơn khi đủ điều kiện. |
| Staff | Đọc catalog quản trị, cập nhật tồn, lập phiếu nhập và xử lý trạng thái đơn theo quy tắc. |
| Admin | Thực hiện nghiệp vụ vận hành, quản lý catalog và coupon, xem báo cáo bán hàng, đồng bộ chỉ mục và xem thống kê hệ thống. |
| VNPay Sandbox | Tiếp nhận giao dịch, chuyển hướng trình duyệt, gửi IPN và phản hồi truy vấn QueryDR. |

## 1.2. So sánh và lựa chọn giải pháp

Bảng 1.2. So sánh các lựa chọn giải pháp

| Quyết định | Phương án | Cơ sở lựa chọn |
|---|---|---|
| Giao diện | Render từng trang hoặc ứng dụng một trang | React và Vite phù hợp với giỏ, lựa chọn SKU và màn hình quản trị có nhiều trạng thái tương tác. Flask thống nhất xác thực và quy tắc nghiệp vụ ở máy chủ. |
| Lưu trữ | SQLite hoặc hệ quản trị chạy độc lập | SQLite đáp ứng phạm vi demo, hỗ trợ khóa ngoại, trigger và giao dịch ghi [6]. Hệ quản trị máy chủ là hướng xem xét khi tải ghi đồng thời hoặc yêu cầu triển khai tăng. |
| Tìm kiếm và tư vấn | Bộ lọc, từ khóa, mô hình sinh hoặc RAG | Bộ lọc xử lý điều kiện rõ ràng. RAG kết hợp dữ liệu cửa hàng với tư vấn bằng tiếng Việt [5]. SQLite và sqlite-vec phục vụ tính tương đồng trên tập ứng viên. Ollama sinh embedding, Gemini hỗ trợ trả lời và luật duy trì khả năng phục vụ khi thiếu mô hình. |
| Kiểm thử thanh toán | Mô phỏng nội bộ, Sandbox hoặc cổng thương mại | Mô phỏng hỗ trợ kiểm thử tự động có thể lặp lại. Sandbox cho phép kiểm chứng giao thức PAY, IPN và QueryDR [2], [3]. Tích hợp thương mại nằm ngoài phạm vi. |

## 1.3. Yêu cầu và truy vết

Bảng 1.3. Yêu cầu chức năng và truy vết

| Mã | Yêu cầu | Use Case và thành phần |
|---|---|---|
| FR-01 | Tạo tài khoản Customer và quản lý phiên | UC-01, UC-02 · Xác thực |
| FR-02 | Duyệt catalog và xem giá, màu, kích cỡ, tồn biến thể | UC-03, UC-04 · Catalog |
| FR-03 | Thêm, đổi số lượng, xóa SKU trong giỏ | UC-05 · Trạng thái giỏ |
| FR-04 | Quản lý sổ địa chỉ riêng | UC-06 · Hồ sơ giao hàng |
| FR-05 | Kiểm tra coupon và tính lại tổng khi tạo đơn | UC-07, UC-08 · Checkout |
| FR-06 | Tạo đơn, liên kết chủ đơn và giữ tồn trong cùng giao dịch | UC-08 · Đơn và kho |
| FR-07 | Khởi tạo và xác minh thanh toán VNPay | UC-09 · Cổng thanh toán |
| FR-08 | Xem đơn, lịch sử và yêu cầu hủy theo quyền | UC-10 · Cổng khách hàng |
| FR-09 | Quản lý yêu thích và đánh giá của chính mình | UC-11, UC-12 · Tương tác sản phẩm |
| FR-10 | Tư vấn, hỏi làm rõ và cung cấp dữ liệu theo quyền | UC-13 · Stylist |
| FR-11 | Quản lý catalog, biến thể và phiếu nhập | UC-14, UC-15 · Catalog và kho |
| FR-12 | Xử lý đơn theo ma trận chuyển trạng thái | UC-16 · Vận hành đơn |
| FR-13 | Quản lý coupon và theo dõi doanh số | UC-17, UC-18 · Công cụ quản trị |
| FR-14 | Đồng bộ chỉ mục từ dữ liệu cửa hàng | UC-19 · Chỉ mục tư vấn |
| FR-15 | Thay đổi hồ sơ cá nhân Customer | UC-20 · Hồ sơ tài khoản |
| FR-16 | Xem dữ liệu SQL, chỉ mục và sử dụng LLM | UC-21 · Giám sát hệ thống |

Bảng 1.4. Yêu cầu phi chức năng và truy vết

| Mã | Tiêu chí chấp nhận | Cơ chế và kiểm chứng |
|---|---|---|
| NFR-01 | Thao tác ghi và dữ liệu cá nhân tuân quyền và quyền sở hữu | Kiểm tra vai trò, phiên và bảo vệ chống giả mạo yêu cầu liên trang (CSRF). Đối chiếu TC-02, TC-03, TC-10. |
| NFR-02 | Tạo đơn và nhập kho giữ nhất quán khi phát hiện dữ liệu sai | Giao dịch ghi, khóa ngoại, cập nhật tồn có điều kiện, trigger. Đối chiếu TC-04, TC-05, TC-11. |
| NFR-03 | Thông báo thanh toán lặp giữ một kết quả nghiệp vụ | Xác minh chữ ký, kiểm tra trạng thái trước khi chuyển và ràng buộc giao dịch. Đối chiếu TC-06 đến TC-09. |
| NFR-04 | Câu trả lời sản phẩm có căn cứ và duy trì phương án dự phòng | Công cụ truy xuất, kiểm tra bằng chứng và xếp hạng từ khóa khi embedding không sẵn sàng. Đối chiếu TC-12, TC-13. |
| NFR-05 | Có thể tái lập hồi quy với dữ liệu cách ly | SQLite tạm, dữ liệu kiểm thử và phản hồi mô phỏng. Đối chiếu Bảng 3.3. |
| NFR-06 | Có thể xác định trạng thái từ phản hồi nghiệp vụ | Trạng thái đơn, lỗi xác thực, báo hết tồn và trạng thái chưa đối soát được hiển thị theo kết quả xử lý. Chỉ tiêu độ trễ cần được đo riêng. |

## 1.4. Sơ đồ Use Case

Sơ đồ nhóm các ca sử dụng theo mục tiêu của từng tác nhân. Quan hệ nối biểu thị tác nhân tham gia vào nhóm hành vi. Các quyền chi tiết nằm trong mục 1.5.

```mermaid
flowchart TB
  G["Khách vãng lai"]
  C["Customer"]
  V["VNPay Sandbox"]
  A(["Tài khoản và catalog – UC-01 đến UC-05"])
  B(["Địa chỉ, đặt hàng và quản lý đơn – UC-06 đến UC-08, UC-10"])
  P(["Thanh toán – UC-09"])
  D(["Tương tác và hồ sơ – UC-11, UC-12, UC-20"])
  S(["Tư vấn Stylist – UC-13"])
  G --- A
  G --- S
  C --- A
  C --- B
  C --- P
  C --- D
  C --- S
  V --- P
```
Hình 1.1. Use Case của khách và cổng thanh toán

```mermaid
flowchart TB
  S["Staff"]
  A["Admin"]
  K(["Catalog và tồn – UC-14"])
  P(["Nhập kho và xử lý đơn – UC-15, UC-16"])
  C(["Coupon và doanh số – UC-17, UC-18"])
  R(["Chỉ mục và giám sát – UC-19, UC-21"])
  S --- K
  S --- P
  A --- K
  A --- P
  A --- C
  A --- R
```
Hình 1.2. Use Case của Staff và Admin

## 1.5. Đặc tả Use Case

Bảng 1.5. Danh mục Use Case

| Nhóm | Các Use Case |
|---|---|
| Tài khoản và mua sắm | UC-01 Đăng ký, UC-02 Đăng nhập và đăng xuất, UC-03 Duyệt catalog, UC-04 Chọn SKU, UC-05 Quản lý giỏ, UC-06 Sổ địa chỉ |
| Đặt hàng và tương tác | UC-07 Áp dụng coupon, UC-08 Tạo đơn, UC-09 Thanh toán VNPay, UC-10 Xem hoặc hủy đơn, UC-11 Yêu thích, UC-12 Đánh giá, UC-13 Stylist |
| Vận hành và quản trị | UC-14 Catalog và kho, UC-15 Phiếu nhập, UC-16 Trạng thái đơn, UC-17 Coupon, UC-18 Dashboard, UC-19 Đồng bộ chỉ mục |
| Hồ sơ và giám sát | UC-20 Cập nhật hồ sơ Customer, UC-21 Xem thống kê SQL và sử dụng LLM |

### 1.5.1. UC-01 — Đăng ký tài khoản

- **Tác nhân và kích hoạt** — Khách vãng lai gửi thông tin đăng ký.
- **Tiền điều kiện** — Màn hình đăng ký sẵn sàng. Khách cung cấp thông tin định danh và mật khẩu.
- **Luồng chính** — (1) Khách nhập thông tin. (2) Máy chủ xác thực dữ liệu và kiểm tra email. (3) Hệ thống lưu mật khẩu đã băm và tạo tài khoản với vai trò Customer.
- **Ngoại lệ** — Email đã tồn tại, thông tin sai hoặc vượt giới hạn yêu cầu. Hệ thống trả lỗi phù hợp.
- **Hậu điều kiện** — Tài khoản Customer hợp lệ sẵn sàng đăng nhập.

### 1.5.2. UC-02 — Đăng nhập và đăng xuất

- **Tác nhân và kích hoạt** — Khách xác thực hoặc người dùng yêu cầu kết thúc phiên.
- **Tiền điều kiện** — Có tài khoản với thông tin hợp lệ để đăng nhập, có phiên đang hoạt động để đăng xuất.
- **Luồng chính** — (1) Máy chủ xác thực thông tin. (2) Hệ thống tạo phiên, trả danh tính, vai trò và thông tin chống CSRF. (3) Giao diện cập nhật trạng thái. (4) Khi đăng xuất, máy chủ xóa phiên và giao diện cập nhật quyền.
- **Ngoại lệ** — Sai thông tin, quá giới hạn hoặc phiên hết hạn. Yêu cầu thay đổi trạng thái cần thông tin chống CSRF phù hợp.
- **Hậu điều kiện** — Phiên có quyền theo vai trò hoặc kết thúc theo yêu cầu.

### 1.5.3. UC-03 — Duyệt và tìm kiếm sản phẩm

- **Tác nhân và kích hoạt** — Khách vãng lai hoặc Customer mở catalog.
- **Tiền điều kiện** — Catalog công khai có thể truy cập.
- **Luồng chính** — (1) Giao diện tải danh mục. (2) Khách chọn danh mục hoặc tìm theo từ khóa. (3) Máy chủ lấy dữ liệu công khai. (4) Giao diện hiển thị sản phẩm phù hợp.
- **Ngoại lệ** — Tập kết quả rỗng hoặc dữ liệu tạm thời không tải được. Giao diện hiển thị trạng thái tương ứng.
- **Hậu điều kiện** — Khách có thể chuyển tới sản phẩm trong kết quả.

### 1.5.4. UC-04 — Xem chi tiết và chọn SKU

- **Tác nhân và kích hoạt** — Khách chọn một sản phẩm trong catalog.
- **Tiền điều kiện** — Sản phẩm được công bố.
- **Luồng chính** — (1) Giao diện tải chi tiết, giá và biến thể. (2) Khách chọn màu, kích cỡ. (3) Giao diện xác định SKU ứng với tổ hợp và tình trạng có thể mua.
- **Ngoại lệ** — Sản phẩm đã ẩn, tổ hợp không tồn tại hoặc hết hàng. Giao diện thông báo tình trạng tương ứng.
- **Hậu điều kiện** — SKU hợp lệ có thể được thêm vào giỏ qua UC-05.

### 1.5.5. UC-05 — Quản lý giỏ hàng

- **Tác nhân và kích hoạt** — Khách vãng lai hoặc Customer thêm, đổi số lượng hoặc xóa hàng.
- **Tiền điều kiện** — SKU đã chọn hợp lệ đối với thao tác thêm.
- **Luồng chính** — (1) Giao diện nhận SKU và số lượng. (2) Gộp dòng trùng SKU. (3) Tính giá trị hiển thị. (4) Lưu và tải lại giỏ theo cơ chế lưu cục bộ.
- **Ngoại lệ** — Số lượng không hợp lệ hoặc vượt lượng hiển thị. Lúc đặt hàng, máy chủ xác minh lại giá và tồn.
- **Hậu điều kiện** — Giỏ phản ánh thao tác của khách. Checkout yêu cầu phiên Customer.

### 1.5.6. UC-06 — Quản lý sổ địa chỉ

- **Tác nhân và kích hoạt** — Customer mở sổ địa chỉ.
- **Tiền điều kiện** — Phiên Customer hợp lệ.
- **Luồng chính** — (1) Hệ thống liệt kê địa chỉ thuộc tài khoản. (2) Customer tạo, sửa, xóa hoặc chọn mặc định. (3) Máy chủ xác thực dữ liệu, quyền sở hữu và số lượng. (4) Giao diện tải lại danh sách để chọn tại checkout.
- **Ngoại lệ** — Địa chỉ thuộc người khác, không tồn tại, dữ liệu sai hoặc vượt giới hạn. Hệ thống trả lỗi và giữ tính nhất quán.
- **Hậu điều kiện** — Danh sách riêng được cập nhật, với tối đa một địa chỉ mặc định.

### 1.5.7. UC-07 — Áp dụng coupon khi đặt hàng

- **Tác nhân và kích hoạt** — Customer nhập mã trên màn hình checkout.
- **Tiền điều kiện** — Phiên hợp lệ và giỏ có hàng.
- **Luồng chính** — (1) Giao diện gửi mã cùng yêu cầu đặt hàng. (2) Máy chủ chuẩn hóa mã, kiểm tra hiệu lực, giá trị tối thiểu và lượt sử dụng. (3) Tính mức giảm và tổng phải trả. (4) Lưu quan hệ coupon–đơn khi giao dịch thành công.
- **Ngoại lệ** — Mã không hợp lệ hoặc hết lượt. Hệ thống giải thích lỗi để khách sửa hoặc bỏ mã trước khi gửi lại.
- **Hậu điều kiện** — Đơn thành công ghi nhận dữ liệu giảm giá dùng cho thanh toán và báo cáo.

### 1.5.8. UC-08 — Tạo đơn hàng

- **Tác nhân và kích hoạt** — Customer xác nhận giỏ và thông tin giao hàng.
- **Tiền điều kiện** — Phiên hợp lệ, dữ liệu giao hàng hợp lệ và có SKU cần mua.
- **Luồng chính** — (1) Máy chủ chuẩn hóa giỏ và lấy giá hiện hành. (2) Kiểm tra tồn và coupon trong giao dịch ghi. (3) Giữ tồn, tạo đơn, dòng hàng, chủ sở hữu và thanh toán chờ. (4) Xác nhận giao dịch và trả trạng thái PENDING_PAYMENT.
- **Ngoại lệ** — Thiếu tồn hoặc sai dữ liệu làm hủy giao dịch. Cùng khóa yêu cầu và nội dung trả lại đơn đã tạo. Khác nội dung với cùng khóa trả xung đột.
- **Hậu điều kiện** — Đơn, khoản thanh toán chờ và tồn được ghi nhất quán.

### 1.5.9. UC-09 — Thanh toán VNPay Sandbox

- **Tác nhân và kích hoạt** — Customer chọn VNPay. VNPay Sandbox tiếp nhận giao dịch và gửi kết quả.
- **Tiền điều kiện** — Đơn thuộc Customer, đủ điều kiện thanh toán và cấu hình Sandbox hợp lệ.
- **Luồng chính** — (1) Máy chủ tạo lượt thanh toán và ký yêu cầu. (2) Customer chuyển sang Sandbox. (3) Return đưa trình duyệt về đơn. (4) Máy chủ nhận IPN hoặc đối soát theo trạng thái, xác minh bằng chứng và cập nhật đơn. (5) Giao diện đọc lại trạng thái.
- **Ngoại lệ** — Dữ liệu không khớp bị từ chối. Nếu trạng thái chưa xác định, đơn chờ đối soát. Thất bại được xác minh có thể hoàn kho và cho phép thử lại theo điều kiện.
- **Hậu điều kiện** — Đơn, trạng thái thanh toán và tham chiếu giao dịch nhất quán với kết quả xác minh.

### 1.5.10. UC-10 — Xem hoặc hủy đơn của mình

- **Tác nhân và kích hoạt** — Customer mở lịch sử, chi tiết hoặc yêu cầu hủy.
- **Tiền điều kiện** — Có phiên Customer và đơn thuộc tài khoản.
- **Luồng chính** — (1) Máy chủ lấy đơn theo chủ sở hữu. (2) Giao diện hiển thị thông tin và trạng thái. (3) Khi yêu cầu hủy đơn đủ điều kiện, hệ thống áp dụng quy tắc hủy, đối soát trước nếu đơn có giao dịch VNPay.
- **Ngoại lệ** — Đơn ngoài quyền, đã thanh toán hoặc cổng chưa xác minh thất bại. Trạng thái được giữ theo kết quả đối soát.
- **Hậu điều kiện** — Customer thấy trạng thái mới nhất. Hủy hợp lệ hoàn tồn theo quy tắc đúng một lần.

### 1.5.11. UC-11 — Quản lý sản phẩm yêu thích

- **Tác nhân và kích hoạt** — Customer chọn lưu hoặc bỏ lưu sản phẩm.
- **Tiền điều kiện** — Phiên Customer hợp lệ. Sản phẩm còn công khai khi thêm.
- **Luồng chính** — (1) Giao diện gửi thao tác. (2) Máy chủ kiểm tra quyền và sản phẩm. (3) Lưu hoặc xóa quan hệ theo cặp tài khoản–sản phẩm. (4) Đồng bộ giao diện.
- **Ngoại lệ** — Phiên hết hạn hoặc sản phẩm không còn khả dụng. Giao diện hiển thị kết quả của máy chủ.
- **Hậu điều kiện** — Danh sách yêu thích riêng phản ánh thao tác đã xác nhận.

### 1.5.12. UC-12 — Đăng, sửa hoặc xóa đánh giá sản phẩm

- **Tác nhân và kích hoạt** — Customer thao tác với đánh giá của mình. Khách vãng lai có thể đọc đánh giá công khai.
- **Tiền điều kiện** — Customer đăng nhập và sản phẩm đủ điều kiện truy cập.
- **Luồng chính** — (1) Khách chọn số sao và nhập nội dung. (2) Máy chủ kiểm tra quyền, số sao từ 1 đến 5 và nội dung. (3) Tạo hoặc cập nhật đánh giá theo người dùng và sản phẩm. Customer có thể xóa đánh giá của mình. (4) Hiển thị số liệu tổng hợp mới.
- **Ngoại lệ** — Dữ liệu sai, sản phẩm không có quyền truy cập hoặc phiên không hợp lệ. Hệ thống từ chối thao tác.
- **Hậu điều kiện** — Đánh giá và điểm tổng hợp phản ánh dữ liệu thực tế.

### 1.5.13. UC-13 — Tư vấn thời trang bằng Stylist RAG

- **Tác nhân và kích hoạt** — Khách vãng lai hoặc Customer gửi câu hỏi tiếng Việt.
- **Tiền điều kiện** — Tính năng tư vấn được bật.
- **Luồng chính** — (1) Hệ thống nhận diện ý định và ràng buộc. (2) Chọn công cụ tra catalog, size, phối đồ, tồn hoặc đơn. (3) Kiểm tra quyền và bằng chứng. (4) Trả câu trả lời, thẻ phù hợp hoặc câu hỏi làm rõ.
- **Ngoại lệ** — Thiếu thông tin, thiếu kết quả, yêu cầu ngoài quyền hoặc dịch vụ mô hình gặp lỗi. Hệ thống hỏi lại, dùng lời đáp phù hợp hoặc chuyển sang cơ chế dự phòng.
- **Hậu điều kiện** — Người dùng nhận kết quả trong phạm vi dữ liệu được phép.

### 1.5.14. UC-14 — Quản lý catalog và tồn theo SKU

- **Tác nhân và kích hoạt** — Staff hoặc Admin chọn sản phẩm, biến thể hoặc lượng tồn cần điều chỉnh.
- **Tiền điều kiện** — Phiên và vai trò quản trị phù hợp.
- **Luồng chính** — (1) Đọc catalog và biến thể. (2) Staff hoặc Admin cập nhật tồn. (3) Admin thực hiện tạo, sửa, đổi hiển thị, xóa hoặc tạo biến thể. (4) Máy chủ kiểm tra dữ liệu, ràng buộc và ghi biến động kho khi áp dụng.
- **Ngoại lệ** — Quyền không phù hợp, SKU trùng, dữ liệu sai hoặc sản phẩm còn ràng buộc nghiệp vụ. Máy chủ từ chối thay đổi.
- **Hậu điều kiện** — Catalog và tồn cập nhật theo quyền, lịch sử biến động có thể kiểm tra.

### 1.5.15. UC-15 — Lập phiếu nhập kho

- **Tác nhân và kích hoạt** — Staff hoặc Admin gửi phiếu nhập.
- **Tiền điều kiện** — Có vai trò phù hợp, số phiếu và danh sách SKU.
- **Luồng chính** — (1) Nhập số phiếu và số lượng theo SKU. (2) Kiểm tra trùng và dữ liệu. (3) Ghi phiếu, dòng hàng và tăng tồn trong cùng giao dịch. (4) Giao diện hiển thị phiếu đã lưu.
- **Ngoại lệ** — SKU sai làm hoàn tác toàn phiếu. Gửi lại cùng số phiếu và nội dung trả kết quả đã ghi. Nội dung khác với cùng số phiếu bị từ chối.
- **Hậu điều kiện** — Phiếu và tồn khớp nhau, mỗi lượt nhập hợp lệ chỉ tăng tồn một lần.

### 1.5.16. UC-16 — Quản lý trạng thái đơn

- **Tác nhân và kích hoạt** — Staff hoặc Admin chọn một chuyển trạng thái.
- **Tiền điều kiện** — Đơn tồn tại và người dùng có quyền quản lý.
- **Luồng chính** — (1) Tải đơn và trạng thái hiện tại. (2) Yêu cầu chuyển trạng thái hợp lệ. (3) Kiểm tra điều kiện thanh toán, cập nhật và ghi lịch sử. (4) Nếu quy tắc yêu cầu, hủy hoặc hoàn tồn trong giao dịch tương ứng.
- **Ngoại lệ** — Chuyển trạng thái bất hợp lệ hoặc giao dịch cần đối soát. Máy chủ trả lỗi và giữ dữ liệu nhất quán.
- **Hậu điều kiện** — Trạng thái đơn được ghi và có thể truy vết. Trạng thái hoàn tiền nội bộ phản ánh nghiệp vụ quản lý đơn.

### 1.5.17. UC-17 — Quản lý coupon

- **Tác nhân và kích hoạt** — Admin mở danh sách hoặc gửi thay đổi coupon.
- **Tiền điều kiện** — Có phiên Admin.
- **Luồng chính** — (1) Xem cấu hình và số lượt dùng. (2) Nhập mã, kiểu giảm, giá trị, điều kiện và trạng thái. (3) Máy chủ chuẩn hóa, xác thực và lưu. (4) Danh sách phản ánh thay đổi.
- **Ngoại lệ** — Mã trùng, giá trị sai hoặc vai trò không phù hợp. Máy chủ từ chối cập nhật.
- **Hậu điều kiện** — Checkout sử dụng cấu hình coupon đã được xác nhận.

### 1.5.18. UC-18 — Xem dashboard bán hàng

- **Tác nhân và kích hoạt** — Admin mở dashboard và chọn kỳ báo cáo.
- **Tiền điều kiện** — Có phiên Admin.
- **Luồng chính** — (1) Máy chủ trả dữ liệu tổng quan. (2) Áp dụng khoảng ngày theo múi giờ Việt Nam cho số bán và doanh thu. (3) Tổng hợp các trạng thái phù hợp. (4) Giao diện hiển thị chỉ số và biểu đồ.
- **Ngoại lệ** — Khoảng ngày sai bị báo lỗi. Nếu không có giao dịch, hệ thống hiển thị số liệu rỗng hoặc bằng không phù hợp.
- **Hậu điều kiện** — Admin xem được tổng hợp theo kỳ, dữ liệu nghiệp vụ được giữ nguyên.

### 1.5.19. UC-19 — Đồng bộ chỉ mục RAG

- **Tác nhân và kích hoạt** — Admin yêu cầu đồng bộ chỉ mục.
- **Tiền điều kiện** — Phiên quản trị hợp lệ và catalog có thể truy cập.
- **Luồng chính** — (1) Xác nhận thao tác. (2) Máy chủ đọc lại catalog công khai. (3) Cập nhật chỉ mục từ vựng, đồng bộ vector theo cấu hình. (4) Thông báo kết quả và cập nhật số liệu chỉ mục.
- **Ngoại lệ** — Thiếu cấu hình embedding thì truy xuất từ khóa vẫn phục vụ. Lỗi đồng bộ được ghi nhận để kiểm tra và thử lại.
- **Hậu điều kiện** — Chỉ mục khả dụng phản ánh catalog theo kết quả lần đồng bộ.

### 1.5.20. UC-20 — Cập nhật hồ sơ Customer

- **Tác nhân và kích hoạt** — Customer chọn sửa hồ sơ.
- **Tiền điều kiện** — Có phiên Customer và thông tin chống CSRF hợp lệ.
- **Luồng chính** — (1) Giao diện hiển thị hồ sơ của phiên hiện hành. (2) Customer sửa họ tên và điện thoại. (3) Máy chủ xác thực, cập nhật theo định danh của phiên và trả kết quả. (4) Giao diện tải lại hồ sơ.
- **Ngoại lệ** — Tên rỗng, dữ liệu quá dài, phiên hết hạn hoặc vai trò sai làm yêu cầu bị từ chối.
- **Hậu điều kiện** — Họ tên và điện thoại được lưu cho chủ tài khoản. Vai trò và thông tin xác thực giữ nguyên.

### 1.5.21. UC-21 — Xem thống kê SQL và sử dụng LLM

- **Tác nhân và kích hoạt** — Admin mở màn hình thống kê hệ thống hoặc yêu cầu tải lại.
- **Tiền điều kiện** — Có phiên Admin.
- **Luồng chính** — (1) Giao diện gửi các yêu cầu đọc thống kê. (2) Máy chủ tổng hợp số lượng sản phẩm, biến thể, đơn, nhật ký gần đây và trạng thái chỉ mục. (3) Hệ thống hiển thị sử dụng mô hình ngôn ngữ lớn (LLM) theo ngày, gồm lượt gọi và token ước tính khi có dữ liệu.
- **Ngoại lệ** — Thiếu chỉ mục vector, chưa có lượt sử dụng hoặc một nhóm dữ liệu chưa tải được. Màn hình hiển thị trạng thái tương ứng. Staff và Customer bị từ chối.
- **Hậu điều kiện** — Admin có số liệu quan sát phục vụ vận hành. Việc đồng bộ chủ động theo UC-19 là thao tác riêng.

# CHƯƠNG 2. THIẾT KẾ VÀ CÀI ĐẶT GIẢI PHÁP

## 2.1. Cơ sở lý thuyết

### 2.1.1. Giao diện web và kiểm soát truy cập

SPA (Single-Page Application) là ứng dụng một trang, điều hướng giữa các màn hình bằng trạng thái phía trình duyệt. AURA Fashion dùng React cho giao diện và Flask để xử lý yêu cầu. Máy chủ nhận biết người dùng qua phiên, áp dụng RBAC (Role-Based Access Control, kiểm soát truy cập theo vai trò) và kiểm tra quyền sở hữu trên tài nguyên cá nhân. Yêu cầu ghi dựa vào phiên được kiểm tra mã chống CSRF (Cross-Site Request Forgery) theo chính sách của thao tác. Phân quyền tại giao diện hỗ trợ điều hướng, còn quyền thực thi do máy chủ quyết định.

### 2.1.2. Giao dịch, tồn kho và tính lặp an toàn

ACID gồm nguyên tử, nhất quán, cô lập và bền vững. SQLite cho phép khởi tạo giao dịch ghi bằng `BEGIN IMMEDIATE` và chỉ cho một giao dịch ghi hoạt động tại một thời điểm [6]. Checkout lấy quyền ghi trước khi kiểm tra tồn, sau đó cập nhật tồn cùng bản ghi đơn. Ràng buộc và trigger bổ sung lớp bảo vệ tính nhất quán. Phép đo khả năng chịu tải ghi cần thay đổi số phiên đồng thời và ghi thời gian chờ hoặc lỗi bận.

`Idempotency-Key` là trường tiêu đề HTTP tùy chọn giúp máy chủ nhận diện yêu cầu đặt hàng phát lại. Cặp định danh Customer và khóa giúp tìm yêu cầu trước. Dấu vân tay của nội dung phân biệt gửi lại cùng yêu cầu với dùng lại khóa cho giỏ khác. Đối soát thanh toán áp dụng tính lặp an toàn bằng tham chiếu giao dịch và quy tắc chuyển trạng thái, thay vì tái sử dụng khóa checkout.

### 2.1.3. Truy xuất và sinh câu trả lời

Trong RAG, bộ truy xuất chọn ngữ cảnh trước khi tầng sinh tạo câu trả lời [5]. Tầng từ vựng dùng trọng số kiểu TF-IDF (Term Frequency–Inverse Document Frequency), giúp từ có khả năng phân biệt sản phẩm đóng góp nhiều hơn. Embedding là biểu diễn vector có thể phản ánh quan hệ ngữ nghĩa. Độ tương đồng cosine đo góc giữa hai vector khác không.

$$
\operatorname{cos}(\mathbf{x},\mathbf{y})=\frac{\mathbf{x}\cdot\mathbf{y}}{\lVert\mathbf{x}\rVert_2\lVert\mathbf{y}\rVert_2}
\tag{2.1}
$$

Hệ thống dùng dữ liệu có cấu trúc để lọc ứng viên và kiểm tra quyền. Xếp hạng áp dụng trong tập ứng viên đủ điều kiện. Lớp xác minh giúp giữ các thông tin về hàng hóa trong phạm vi bằng chứng đã truy xuất.

### 2.1.4. Giao thức thanh toán và xác thực thông điệp

HMAC-SHA512 là mã xác thực thông điệp dựa trên khóa bí mật và hàm băm SHA-512. PAY 2.1.0 và QueryDR có quy tắc khác nhau khi tạo chuỗi ký [2], [3]. Return trả quyền điều khiển cho trình duyệt. IPN chuyển kết quả từ máy chủ cổng tới máy chủ cửa hàng. QueryDR là truy vấn do cửa hàng chủ động gửi để tra cứu kết quả. Hệ thống đối chiếu dữ liệu nhận được với khoản thanh toán lưu trữ trước khi chấp nhận chuyển trạng thái.

## 2.2. Kiến trúc tổng thể

Giao diện khách và quản trị dùng chung tầng gọi API (Application Programming Interface). Các nhóm trạng thái trên React quản lý riêng phiên, giỏ và yêu thích. Màn hình nghiệp vụ tải lại dữ liệu sau thao tác ghi khi cần. Giỏ hàng được lưu trong trình duyệt. Các thao tác riêng tư và dữ liệu quyết định giá, tồn, vai trò, quyền sở hữu và tình trạng thanh toán được xử lý ở máy chủ.

Flask bố trí các nhóm mô-đun xác thực, catalog, checkout, cổng khách hàng, vận hành, thanh toán và Stylist. SQLite lưu trạng thái nghiệp vụ. VNPay phục vụ luồng Sandbox. Ollama phục vụ embedding tùy cấu hình và Gemini hỗ trợ sinh câu trả lời khi đủ điều kiện.

```mermaid
flowchart TB
  U["Customer, Staff và Admin"]
  F["Giao diện React"]
  B["Máy chủ Flask"]
  D[("SQLite")]
  V["VNPay Sandbox"]
  G["Gemini"]
  O["Ollama"]
  U --> F
  F -->|"Yêu cầu nghiệp vụ"| B
  B -->|"Đọc và ghi dữ liệu"| D
  B <-->|"Thanh toán và đối soát"| V
  B <-->|"Sinh câu trả lời"| G
  B <-->|"Tạo embedding"| O
```
Hình 2.1. Kiến trúc tổng thể AURA Fashion

## 2.3. Cơ chế xử lý nghiệp vụ

### 2.3.1. Tạo đơn, giữ tồn và xử lý yêu cầu lặp

Máy chủ xác thực Customer, chuẩn hóa dữ liệu giao hàng và gom số lượng theo SKU. Nếu có khóa yêu cầu, máy chủ kiểm tra dấu vân tay trong phạm vi tài khoản. Yêu cầu mới được xử lý bằng giao dịch ghi. Từng SKU cần công khai và còn đủ tồn. Giá được lấy từ catalog trên máy chủ. Coupon được kiểm tra điều kiện và lượt dùng, rồi giảm giá được lưu cùng đơn khi áp dụng.

Nếu cập nhật tồn có điều kiện không thành công hoặc dữ liệu không hợp lệ, giao dịch được hoàn tác. Khi thành công, đơn ở trạng thái PENDING_PAYMENT cùng dòng hàng, quyền sở hữu và khoản thanh toán chờ được ghi nhất quán. Phiếu nhập kho áp dụng cùng nguyên tắc nguyên tử trên nhóm dòng SKU, với số phiếu dùng để xử lý lần gửi lại. Tồn kho được giải phóng theo quy tắc của từng đường hủy hoặc xác nhận thất bại.

```mermaid
sequenceDiagram
  participant C as Customer
  participant F as React
  participant B as Checkout
  participant D as SQLite
  C->>F: Xác nhận giỏ và giao hàng
  F->>B: Gửi yêu cầu tạo đơn
  B->>D: Mở giao dịch ghi và kiểm tra khóa
  alt Yêu cầu đã ghi nhận
    D-->>B: Đơn đã có hoặc xung đột
  else Yêu cầu mới
    B->>D: Kiểm tra SKU, giá, tồn và coupon
    alt Dữ liệu hợp lệ
      B->>D: Giữ tồn và ghi dữ liệu đơn
      B->>D: Xác nhận giao dịch
    else Dữ liệu không hợp lệ
      B->>D: Hoàn tác giao dịch
    end
  end
  B-->>F: Trả đơn hoặc thông báo lỗi
```
Hình 2.2. Trình tự tạo đơn và giữ tồn

### 2.3.2. Thanh toán, xác nhận và đối soát VNPay

Sau khi kiểm tra chủ đơn và điều kiện thanh toán, máy chủ tạo lượt giao dịch, tham chiếu và yêu cầu PAY đã ký. Số tiền khi truyền sang VNPay dùng đơn vị theo giao thức, bằng giá trị VND nhân 100. Khi nhận kết quả, hệ thống kiểm tra chữ ký, merchant, tham chiếu, số tiền và trạng thái phù hợp. Trường hợp thành công dùng đồng thời mã kết quả và mã trạng thái thành công. Cổng chuyển sang VERIFIED, khoản thanh toán sang SUCCESS và đơn sang PAID trong giao dịch.

Return công khai xác minh thông tin rồi chuyển hướng. Trong chế độ localhost, Return thành công hợp lệ có thể lưu bằng chứng đã xác minh. Khi Customer yêu cầu đối soát, máy chủ có thể xác nhận theo bằng chứng đã lưu trước khi gửi QueryDR. Ở đường có IPN, máy chủ có thể xác nhận từ thông báo hợp lệ. Khi trạng thái chưa xác định, trạng thái đơn chưa được quyết định theo dữ liệu chưa đủ. Thất bại đã xác minh có thể chuyển đơn sang CANCELLED, hoàn tồn và cho phép thử lại với tham chiếu mới theo quy tắc. Thông báo lặp đọc hoặc đối chiếu trạng thái đã xác nhận trước khi phát sinh thay đổi.

```mermaid
sequenceDiagram
  participant C as Trình duyệt
  participant B as Flask
  participant D as SQLite
  participant V as VNPay Sandbox
  C->>B: Yêu cầu khởi tạo thanh toán
  B->>D: Kiểm tra đơn và lưu lượt
  B-->>C: Trả liên kết PAY đã ký
  C->>V: Thực hiện thanh toán Sandbox
  V-->>C: Chuyển hướng Return
  C->>B: Gửi thông điệp Return
  B->>B: Xác minh và kiểm tra chế độ
  opt Localhost đủ điều kiện
    B->>D: Lưu bằng chứng Return
  end
  opt Có IPN từ cổng
    V->>B: Thông báo có chữ ký
    B->>D: Ghi kết quả nếu xác minh được
  end
  C->>B: Yêu cầu đối soát theo quyền
  alt Có bằng chứng localhost hợp lệ
    B->>D: Xác nhận từ bằng chứng đã lưu
  else Cần tra cứu cổng
    B->>V: Gửi QueryDR
    V-->>B: Trả kết quả truy vấn
    B->>D: Cập nhật nếu kết quả xác định
  end
  B-->>C: Trả trạng thái hiện tại
```
Hình 2.3. Trình tự thanh toán và đối soát VNPay Sandbox

### 2.3.3. Định tuyến, truy xuất và xác minh Stylist

1. **Phân tích ý định.** Hệ thống xác định nhóm yêu cầu như tìm sản phẩm, tư vấn size, phối đồ, kiểm tra tồn hoặc tra cứu đơn. Ràng buộc có thể gồm loại sản phẩm, giá, chất liệu, màu và kích cỡ. Yêu cầu thiếu dữ kiện có thể được chuyển thành câu hỏi làm rõ.
2. **Lấy bằng chứng.** Công cụ phù hợp tra SQLite. Với tra đơn, Customer chỉ được truy cập dữ liệu thuộc tài khoản. Với câu hỏi về sản phẩm, việc lọc ưu tiên điều kiện nghiệp vụ và dữ liệu công khai.
3. **Xếp hạng.** Nhánh xếp hạng ứng viên kết hợp điểm từ vựng với cosine vector khi được cấu hình và có embedding. Với điểm từ vựng $l$ và điểm vector $v$, quy tắc pha trộn trong nhánh này là

$$
s(l,v)=
\begin{cases}
\max(l,0{,}6l+0{,}4v), & v\geq 0{,}50 \\
l, & v<0{,}50
\end{cases}
\tag{2.2}
$$

   Điểm được tổng hợp theo nhóm ứng viên và nhánh xếp hạng trả tối đa ba thẻ. Khi embedding chưa có hoặc không truy cập được, hệ thống tiếp tục xếp hạng từ vựng. Embedding mô tả nội dung sản phẩm. Giá và tồn được đọc từ dữ liệu nghiệp vụ hiện hành.
4. **Tạo và kiểm tra đầu ra.** Khi mô hình được dùng, ngữ cảnh đã truy xuất là căn cứ tạo câu trả lời. Bộ xác minh kiểm tra bằng chứng. Luật hoặc mẫu đã xác minh được dùng theo trạng thái xử lý, gồm lúc thiếu mô hình hoặc đầu ra cần dự phòng.
5. **Duy trì chỉ mục.** Hệ thống tạo embedding theo lô, lưu theo sản phẩm, mô hình và dấu vân tay nội dung. Thay đổi nội dung làm mất hiệu lực embedding liên quan. Admin có thể yêu cầu làm mới và kiểm tra số sản phẩm đã lập chỉ mục.

```mermaid
flowchart TB
  Q["Câu hỏi tiếng Việt"]
  I["Định tuyến ý định"]
  P{"Đủ thông tin và quyền?"}
  T["Chọn công cụ dữ liệu"]
  R["Lọc và xếp hạng ứng viên"]
  V["Điểm vector theo cấu hình"]
  E["Xác minh bằng chứng"]
  A["Sinh đáp án hoặc dùng mẫu"]
  H["Hỏi lại hoặc trả trạng thái"]
  Q --> I --> P
  P -->|Có| T --> R
  P -->|Thiếu| H
  V --> R
  R --> E --> A
```
Hình 2.4. Luồng xử lý truy vấn Stylist

## 2.4. Thiết kế cơ sở dữ liệu

Lược đồ trên SQLite mới sau khi áp dụng các bước nâng cấp gồm 24 bảng, 16 chỉ mục được đặt tên và 7 trigger. Các đối tượng tự sinh nội bộ của SQLite được bỏ khỏi phép đếm. Tên bên dưới là tên thực thể lưu trữ. Sơ đồ tách hai cụm nghiệp vụ và lặp lại các thực thể dùng chung để giữ độ đọc khi in A4.

```mermaid
erDiagram
  categories ||--o{ products : "phân nhóm"
  products ||--o{ product_variants : "có SKU"
  products ||--o| catalog_embeddings : "có embedding"
  product_variants ||--o{ order_items : "được mua"
  product_variants ||--o{ inventory_logs : "có biến động"
  orders ||--o{ order_items : "gồm dòng"
  orders ||--o{ order_status_history : "có lịch sử"
  orders ||--o| customer_order_links : "liên kết chủ"
  users ||--o{ customer_order_links : "sở hữu"
  users ||--o{ customer_addresses : "lưu địa chỉ"
  users ||--o{ product_favorites : "lưu yêu thích"
  products ||--o{ product_favorites : "được lưu"
  users ||--o{ product_reviews : "viết đánh giá"
  products ||--o{ product_reviews : "được đánh giá"
```
Hình 2.5. Quan hệ dữ liệu catalog, tài khoản và đơn hàng

```mermaid
erDiagram
  orders ||--o{ payments : "có khoản thanh toán"
  orders ||--o| gateway_attempts : "có lượt cổng hiện hành"
  payments ||--o| gateway_attempts : "liên kết tham chiếu"
  orders ||--o{ vnpay_failed_attempts : "lưu lượt thất bại"
  orders ||--o| order_coupons : "áp dụng giảm giá"
  coupons ||--o{ order_coupons : "được sử dụng"
  users ||--o{ checkout_attempts : "gửi yêu cầu"
  orders ||--o| checkout_attempts : "gắn với yêu cầu"
  users ||--o{ stock_receipts : "lập phiếu"
  stock_receipts ||--o{ stock_receipt_items : "gồm dòng nhập"
  product_variants ||--o{ stock_receipt_items : "nhập theo SKU"
```
Hình 2.6. Quan hệ dữ liệu thanh toán và vận hành

Bảng 2.1. Nhóm bảng và quan hệ lưu trữ

| Nhóm | Bảng | Nội dung và ràng buộc chính |
|---|---|---|
| Catalog, kho | categories, products, product_variants, inventory_logs | Biến thể tham chiếu sản phẩm. SKU và tổ hợp sản phẩm–màu–size là duy nhất. Nhật ký tham chiếu biến thể. |
| Đơn, thanh toán | orders, order_items, payments, order_status_history, gateway_attempts, vnpay_failed_attempts | Dòng đơn tham chiếu đơn và biến thể. Gateway tham chiếu đơn và mã giao dịch thanh toán. Lịch sử giữ các lần chuyển trạng thái và lượt VNPay thất bại. |
| Tài khoản, tương tác | users, customer_order_links, customer_addresses, product_favorites, product_reviews | Các dữ liệu cá nhân gắn với chủ sở hữu. Yêu thích và đánh giá theo cặp tài khoản–sản phẩm. |
| Coupon, nhập kho, checkout | coupons, order_coupons, stock_receipts, stock_receipt_items, checkout_attempts | Mỗi liên kết coupon gắn với một đơn. Dòng nhập tham chiếu phiếu và biến thể. Khóa checkout định danh theo Customer và tham chiếu một đơn. |
| Chỉ mục, thống kê | catalog_embeddings, llm_usage, admin_audit_logs, schema_migrations | Embedding lưu BLOB và tham chiếu sản phẩm. Thống kê LLM, nhật ký quản trị và các bước nâng cấp phục vụ vận hành. |

Bảng 2.2. Chỉ mục và trigger

| Nhóm | Quy tắc |
|---|---|
| Chỉ mục catalog và tương tác | Theo danh mục và hiển thị, giá, sản phẩm của biến thể, cùng các cột tìm đánh giá và yêu thích theo sản phẩm. Tổ hợp sản phẩm–màu–size có chỉ mục duy nhất được đặt tên. |
| Chỉ mục đơn và kho | Hỗ trợ truy vấn chi tiết theo đơn, giao dịch theo mã và đơn, lịch sử theo đơn, biến động theo biến thể, chủ đơn và lượt dùng coupon. |
| Chỉ mục tài khoản và thống kê | Hỗ trợ tìm địa chỉ theo chủ, mỗi chủ có tối đa một địa chỉ mặc định và dữ liệu LLM được tra theo ngày. |
| Trigger nghiệp vụ | Chặn cập nhật tồn âm, ghi biến động tồn, ghi lịch sử chuyển trạng thái đơn. |
| Trigger gateway | Bảo vệ trạng thái đơn và thanh toán khi đã có lượt cổng chính thức. |
| Trigger embedding | Làm mất hiệu lực vector khi trường nội dung sản phẩm liên quan thay đổi hoặc khi tên danh mục đổi. |

## 2.5. Cài đặt và giao tiếp giữa các thành phần

Bảng 2.3. Nhóm giao diện lập trình ứng dụng

| Nhóm | Thao tác điển hình | Quyền |
|---|---|---|
| Xác thực và catalog | Đăng ký, đăng nhập, đọc phiên, duyệt danh mục và sản phẩm | Công khai theo từng thao tác, có kiểm tra phiên cho đăng xuất và chức năng riêng |
| Customer | Hồ sơ, sổ địa chỉ, yêu thích, đánh giá, checkout, tra cứu và hủy đơn | Customer và kiểm tra quyền sở hữu |
| Thanh toán | Xem lượt, khởi tạo, đối soát, Return, IPN | Chủ đơn với thao tác Customer. Return và IPN xác thực theo giao thức |
| Vận hành | Đọc catalog, cập nhật tồn, phiếu nhập và trạng thái đơn | Staff và Admin theo phạm vi |
| Quản trị | Sửa catalog, coupon, doanh số, đồng bộ và giám sát SQL/LLM | Admin |
| Stylist | Gửi truy vấn và nhận kết quả tư vấn | Khách hoặc Customer. Dữ liệu riêng cần xác thực |

React tổ chức các màn hình theo chức năng và dùng thành phần chung cho khung trang, thông báo và trạng thái tải. Các nhóm trạng thái riêng phụ trách phiên, giỏ và yêu thích. Flask tách nhóm giao diện lập trình theo miền nghiệp vụ, dùng chung lớp truy cập dữ liệu và cơ chế kiểm tra quyền. Thông tin cấu hình gồm kết nối frontend–backend, khóa phiên, đường dẫn cơ sở dữ liệu SQLite, cấu hình VNPay, chế độ Stylist, mô hình Gemini và endpoint Ollama. Phiên bảo mật và cổng thanh toán phải dùng đúng cấu hình của môi trường triển khai.

Bảng 2.4. Môi trường và phụ thuộc

| Nhóm | Phiên bản hoặc cấu hình xác minh |
|---|---|
| Giao diện | React và React DOM 19.3.1, Vite 5.4.21, lucide-react 1.66.0 theo bộ phụ thuộc đã khóa |
| Máy chủ | Flask 3.1.3, Flask-Cors 6.0.1, google-genai 3.4.0, python-dotenv 1.2.4, sqlite-vec 0.1.9 |
| Phục vụ và tích hợp | gunicorn 23.0.0, waitress 3.0.2, qrcode 8.2 theo khai báo phụ thuộc |
| Kiểm thử | Python 3.12 và Node.js 24 theo cấu hình CI, pytest 9.2.0, httpx 0.28.1, Playwright 1.58.0 |
| Đánh giá | RAGAS 0.2.15 và llama-index-core 0.12.52 trong môi trường đánh giá được khai báo tại mốc kiểm toán |

Phiên bản đã khai báo ở mốc tích hợp mô tả môi trường tái lập dự kiến. Phiên bản của một lần đo lịch sử cần đối chiếu với dữ liệu cấu hình của chính lần chạy đó.

# CHƯƠNG 3. KIỂM THỬ VÀ ĐÁNH GIÁ

## 3.1. Mục tiêu, phạm vi và chiến lược

Kiểm thử kiểm tra quyền truy cập, tính nhất quán của đơn và kho, trạng thái thanh toán, xử lý lỗi và hành vi đầu cuối. Đánh giá Stylist đo hai tầng gồm khả năng truy xuất sản phẩm và chất lượng câu trả lời. Thử nghiệm thủ công trên merchant Sandbox là một hoạt động nghiệm thu riêng. Bộ hồi quy chạy trên SQLite tạm, dùng dữ liệu mẫu và phản hồi mô phỏng cho tích hợp ngoài.

Bảng 3.1. Chiến lược kiểm thử

| Tầng | Dữ liệu và thao tác | Tiêu chí đạt |
|---|---|---|
| Backend pytest | Dữ liệu mẫu, yêu cầu qua API, truy cập SQLite và phản hồi cổng mô phỏng | Quyền, trạng thái, giao dịch, ràng buộc và lỗi khớp kỳ vọng |
| Frontend Node | Dữ liệu mô phỏng của các nhóm API và chức năng xử lý trạng thái | Dữ liệu gửi và nhận, kiểm tra lỗi và cập nhật trạng thái đúng hợp đồng |
| Chromium E2E | Backend và frontend chạy cùng trình duyệt với dữ liệu cách ly | Luồng theo vai trò hoàn tất và kết quả cuối khớp nghiệp vụ |
| Stylist | Tra cứu, phân tích ý định, xác minh, chỉ mục và chế độ dự phòng | Đạt các xác nhận chức năng, định lượng chất lượng bằng phép đo riêng |
| Nghiệm thu Sandbox | Một giao dịch cùng mã tham chiếu, cùng số tiền, qua cửa hàng và cổng | Có trạng thái trước/sau và bằng chứng máy chủ đã xác minh |

## 3.2. Trường hợp kiểm thử tiêu biểu

Chuỗi liên kết TC–UC–FR ở Bảng 3.2 giúp truy từ kết quả kiểm thử đến yêu cầu. Các kết quả tự động lấy từ lần hồi quy tại commit 0a7d173. TC-16 là kịch bản nghiệm thu cần thu minh chứng.

Bảng 3.2. Các trường hợp kiểm thử tiêu biểu

| Mã và liên kết | Dữ liệu vào | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| TC-01 · UC-03–05, FR-02–03 | Mở catalog, chọn biến thể, đổi số lượng và xóa giỏ | Giao diện tải catalog và cập nhật giỏ đúng SKU | Kịch bản catalog và giỏ Chromium đạt | Pass |
| TC-02 · UC-06, FR-04 | Tạo địa chỉ, chọn mặc định và dùng phiên của tài khoản khác | Chỉ một địa chỉ mặc định và truy cập theo chủ | Ca mặc định, cách ly và kịch bản vận hành đạt | Pass |
| TC-03 · UC-20, FR-15 | Customer mở hồ sơ và gửi dữ liệu cập nhật | Ghi hồ sơ theo danh tính phiên và tải lại | Kịch bản hồ sơ Customer đạt | Pass |
| TC-04 · UC-07–08, FR-05–06 | Tạo đơn với coupon hợp lệ và thử tình huống lỗi | Tổng tiền sau giảm đúng, giao dịch giữ nhất quán | Kiểm thử nghiệp vụ coupon, doanh thu và checkout đạt | Pass |
| TC-05 · UC-08, FR-06 | Hai yêu cầu đồng thời cho một đơn vị tồn | Chỉ một yêu cầu giữ được SKU, tồn không âm | Ca tranh chấp backend đạt | Pass |
| TC-06 · UC-09, FR-07 | Return công khai hợp lệ, sau đó IPN hợp lệ và IPN lặp | Cập nhật một lần sau khi có bằng chứng xác nhận | Ca Return và IPN lặp đạt | Pass |
| TC-07 · UC-09, FR-07 | QueryDR có chữ ký hoặc tham chiếu không phù hợp | Từ chối xác nhận giao dịch sai | Ca xác minh QueryDR đạt | Pass |
| TC-08 · UC-09, FR-07 | Return thành công hợp lệ ở localhost, chủ đơn yêu cầu đối soát | Xác nhận dựa trên bằng chứng đã lưu khi đủ điều kiện | Ca backend và Chromium của nhánh localhost đạt | Pass |
| TC-09 · UC-09–10, FR-07–08 | VNPay xác nhận thất bại hoặc kết quả chưa xác định | Thất bại xác định hoàn tồn một lần, trạng thái chưa xác định vẫn chờ | Ca thất bại và đối soát chưa xác định đạt | Pass |
| TC-10 · UC-10, FR-08 | Chủ đơn hoặc tài khoản khác tìm chi tiết và dữ liệu thanh toán | Chỉ chủ đơn đọc được dữ liệu riêng | Kiểm tra backend theo chủ và kịch bản lịch sử đơn đạt | Pass |
| TC-11 · UC-15, FR-11 | Phiếu có SKU sai, sau đó gửi hợp lệ và gửi lại cùng nội dung | Hoàn tác phiếu lỗi, tăng tồn một lần cho phiếu hợp lệ | Ca giao dịch và gửi lại phiếu đạt | Pass |
| TC-12 · UC-13, FR-10 | Câu hỏi catalog và tình huống thiếu dữ kiện | Trả thẻ có căn cứ hoặc hỏi làm rõ | Ca truy vấn catalog và ngữ cảnh Stylist đạt | Pass |
| TC-13 · UC-13, UC-19, FR-10, FR-14 | Đổi nội dung sản phẩm, dùng phản hồi embedding mô phỏng | Bản ghi cũ mất hiệu lực và được làm mới theo dữ liệu | Kiểm thử lưu và vô hiệu hóa vector đạt | Pass |
| TC-14 · UC-14, UC-16, FR-11–12 | Admin quản lý catalog, Staff đổi tồn và xử lý đơn | Thao tác thực hiện đúng phạm vi quyền | Kịch bản catalog, kho và quản trị đơn đạt | Pass |
| TC-15 · UC-18, UC-21, FR-13, FR-16 | Admin mở dashboard và màn hình hệ thống | Nguồn dữ liệu khả dụng đúng vai trò | Kịch bản dashboard và hệ thống đạt | Pass |
| TC-16 · UC-09, FR-07 | Merchant Sandbox, cùng một mã giao dịch và số tiền | Lưu bằng chứng trước/sau và trạng thái đối soát | [CẦN SINH VIÊN BỔ SUNG: minh chứng giao dịch thủ công.] | Chưa nghiệm thu |

## 3.3. Kết quả hồi quy

Mốc chính thức là commit **0a7d173** [7]. Lần chạy hoàn tất ngày 11/12/2026 trong môi trường Python 3.12.16, Node.js 24.24.0, Playwright 1.58.0, Chromium headless 147.0.7727.0 và SQLite tạm. Hai bước Stylist chạy ngoại tuyến và mô phỏng kế hoạch đánh giá. Kết quả tổng hợp gồm 6/6 bước, 0 lỗi điều phối kiểm thử.

Bảng 3.3. Kết quả hồi quy tại 0a7d173

| Bước | Kiểm chứng | Kết quả |
|---|---|---|
| 1 | Backend pytest | 579 kiểm thử và 26 kiểm thử con đạt |
| 2 | Biên dịch mã Python được quản lý phiên bản | 146 đơn vị mã qua kiểm tra |
| 3 | Frontend Node | 89/89 đạt |
| 4 | Kiểm tra nhanh Stylist ngoại tuyến | Đạt, 10 mẫu được chọn |
| 5 | Kiểm tra kế hoạch chạy đánh giá Stylist | Đạt, cấu hình yêu cầu 10 mẫu |
| 6 | Biên dịch frontend và Chromium E2E | 20/20 đạt, 0 lỗi trình chạy trình duyệt |

Bộ hồi quy chứng minh các xác nhận được định nghĩa trên cấu hình chạy. Những phần phụ thuộc vào nhà cung cấp được kiểm tra bằng dữ liệu kiểm thử, mô phỏng hoặc chế độ ngoại tuyến. Đánh giá độ trễ dưới tải, trải nghiệm đa trình duyệt và giao dịch qua merchant Sandbox cần phép đo hoặc nghiệm thu ở môi trường tương ứng.

[CẦN SINH VIÊN BỔ SUNG: ảnh hoặc nhật ký đã ẩn thông tin nhạy cảm của cùng một giao dịch VNPay Sandbox, gồm trạng thái PENDING_PAYMENT, mã giao dịch, số tiền và trạng thái cuối do máy chủ xác nhận.]

Hình 3.1. Minh chứng giao dịch VNPay Sandbox

## 3.4. Thực nghiệm Stylist

### 3.4.1. Dữ liệu và quy trình truy xuất

Mốc lịch sử ngày 28/11/2026 dùng 182 câu hỏi tiếng Việt của tập phát triển [8], gồm tìm kiếm, phối đồ và tình huống cần làm rõ. Tập sản phẩm liên quan được suy ra từ nhãn ràng buộc và dữ liệu mẫu bằng truy vấn SQL. Điều kiện có thể gồm loại sản phẩm, màu, size, chất liệu, giá và tồn. Hai mức nhãn rộng và nghiêm ngặt biểu diễn mức đáp ứng khác nhau. Phương án truy xuất lịch sử dùng luật và SQL, với cấu hình giới hạn đầu ra chính là ba kết quả. Nguồn lần chạy không ghi mã commit thực thi. Kết quả được lưu theo ngày, cấu hình, tập dữ liệu và mẫu số có sẵn.

Bảng 3.4. Định nghĩa chỉ số truy xuất

| Chỉ số | Cách tính ở mức truy vấn |
|---|---|
| Precision@k | Số kết quả liên quan trong $k$ vị trí đầu chia cho $k$. Phép đo có điều kiện khi trả thẻ dùng số kết quả thực tế làm mẫu số. |
| Recall@k | Số kết quả liên quan trong $k$ vị trí đầu chia cho số phần tử trong tập đáp án. |
| Hit Rate@k | Nhận giá trị 1 nếu có ít nhất một đáp án đúng trong $k$ vị trí đầu, rồi lấy trung bình. |
| MRR@k | Trung bình nghịch đảo hạng của đáp án đúng đầu tiên, bằng 0 khi không tìm thấy đáp án trong giới hạn. |
| nDCG@k | Điểm tích lũy có chiết khấu theo hạng, chuẩn hóa bằng cách chia cho điểm của thứ hạng lý tưởng. |
| Coverage | Tỷ lệ câu hỏi nhận ít nhất một thẻ sản phẩm trên toàn bộ tập đo. |

Bảng 3.5. Kết quả truy xuất lịch sử

| Chỉ số | Kết quả | Phạm vi tính |
|---|---:|---|
| Coverage | 85,16% | 155/182 câu nhận ít nhất một thẻ |
| Precision khi có thẻ, nhãn rộng | 96,13% | Trung bình trên 155 câu có thẻ |
| Precision khi có thẻ, nhãn nghiêm ngặt | 76,13% | Trung bình trên 155 câu có thẻ |
| Recall khi có thẻ, nhãn rộng | 49,57% | 149 câu có thẻ và tập đáp án rộng khác rỗng |
| Recall khi có thẻ, nhãn nghiêm ngặt | 48,23% | 123 câu có thẻ và tập đáp án nghiêm ngặt khác rỗng |
| Tỷ lệ hỏi làm rõ đúng | 22,73% | 5/22 câu cần làm rõ |

Có 27 câu không trả thẻ. Nhóm này có thể gồm các tình huống cần hỏi lại hoặc thiếu kết quả phù hợp. Precision giảm khoảng 20 điểm phần trăm khi áp dụng nhãn nghiêm ngặt, cho thấy mức phù hợp thay đổi đáng kể theo cách xác định đáp án. Recall có điều kiện chịu tác động của giới hạn thẻ và số sản phẩm đáp ứng mỗi truy vấn. Kết quả 5/22 cho thấy hành vi hỏi lại là một điểm cần cải thiện trong mốc lịch sử.

Phép so sánh cặp dưới đây dùng 130 truy vấn có tập đáp án, ngoài nhóm phối đồ. Top 5 là ngưỡng tính điểm. Cấu hình sinh danh sách của phương án luật/SQL giới hạn tối đa ba kết quả. Chỉ số trên tập con này không đại diện cho toàn bộ 182 câu.

Bảng 3.6. So sánh truy xuất lịch sử tại top 5

| Chỉ số | Luật và SQL | LIKE | LIKE chuẩn hóa dấu |
|---|---:|---:|---:|
| Precision@5 | 42,62% | 30,92% | 36,31% |
| Recall@5 | 53,45% | 43,05% | 45,96% |
| Hit Rate@5 | 100,00% | 69,23% | 81,54% |
| MRR@5 | 1,0000 | 0,6705 | 0,7872 |
| nDCG@5 | 0,7657 | 0,5519 | 0,6251 |

Việc chuẩn hóa dấu cải thiện các chỉ số của tìm kiếm chuỗi trên tập con này. Phương án luật và SQL đạt điểm cao hơn trên năm chỉ số được báo cáo. Đây là đối chiếu lịch sử với baseline tìm kiếm chuỗi. Đánh giá ảnh hưởng của vector cần thiết lập phép so sánh riêng.

### 3.4.2. Đánh giá câu trả lời

RAGAS cung cấp các chỉ số về bám bằng chứng, liên quan và độ bao phủ ngữ cảnh [9]. LlamaIndex cung cấp bộ đánh giá Correctness đối chiếu câu trả lời với câu tham chiếu [10]. Giám khảo cần biết câu hỏi, ngữ cảnh, đầu ra và câu tham chiếu theo yêu cầu từng chỉ số. Mẫu chưa sinh đầu ra, mẫu chủ động hỏi làm rõ và mẫu thiếu điểm cần được báo theo nhóm, để tránh làm sai mẫu số giữa các lần chạy.

Bảng 3.7. Chỉ số đánh giá câu trả lời

| Chỉ số | Phạm vi đánh giá |
|---|---|
| Faithfulness | Mức các phát biểu trong câu trả lời được ngữ cảnh hỗ trợ |
| Response Relevancy | Mức câu trả lời phù hợp với câu hỏi |
| Context Recall | Mức ngữ cảnh truy xuất hỗ trợ các nội dung cần có theo câu tham chiếu |
| Correctness | Mức đúng của câu trả lời khi đối chiếu câu hỏi và câu tham chiếu |

U3.5 là đợt thử nghiệm lịch sử trước khi đưa truy xuất vector vào ứng dụng. Mốc backend đóng băng được ghi nhận là 84af61e. Cấu hình được ghi nhận gồm Gemini gemini-3.5-flash-lite, judge Ollama qwen2.5:7b và embedding bge-m3, với cohort phát triển dự kiến 94 câu. Chưa đủ dữ liệu gốc để chốt bảng điểm và số lượng hợp lệ của từng phiên. Kết quả 85,16% ở Bảng 3.5 là độ bao phủ thẻ sản phẩm của phép đo truy xuất.

[CẦN SINH VIÊN BỔ SUNG: dữ liệu gốc U3.5 theo từng câu, định danh phiên, cỡ mẫu đã chấm và đủ điểm, cấu hình giám khảo, hàm băm bộ dữ liệu và nhật ký lỗi.]

### 3.4.3. Đánh giá trên mốc tích hợp và giới hạn

Bản tích hợp có kiểm thử tự động cho lưu vector và làm mất hiệu lực embedding khi nội dung thay đổi. Phản hồi embedding được mô phỏng trong kiểm thử. Để lượng hóa tác động của hybrid, cần so sánh hai cấu hình trên cùng catalog, cùng tập câu hỏi độc lập đã duyệt và cùng giới hạn đầu ra. Mỗi cấu hình cần ghi mốc commit, hash dữ liệu, mô hình, cỡ mẫu, số mẫu lỗi và kết quả theo từng câu. Bộ 81 câu đã được xem trong quá trình điều chỉnh có thể dùng cho hồi quy.

Khi phân tích lỗi, cần kiểm tra riêng các nhóm thiếu ràng buộc, truy vấn hết hàng, phối đồ theo món gốc, tìm đúng SKU và truy vấn không đủ quyền. Tỷ lệ lỗi dịch vụ, độ trễ và tỷ lệ chuyển sang phương án dự phòng cần ghi cùng chất lượng câu trả lời để giải thích trải nghiệm thực tế.

[CẦN SINH VIÊN BỔ SUNG: kết quả đối chiếu từ khóa–hybrid tại 0a7d173 hoặc tại mốc thực nghiệm được ghi rõ, kèm cấu hình cố định và tập câu hỏi độc lập.]

[CẦN SINH VIÊN BỔ SUNG: ảnh câu hỏi Stylist, thẻ sản phẩm và trạng thái chỉ mục từ cùng phiên demo.]

Hình 3.2. Minh chứng tư vấn Stylist và trạng thái chỉ mục

# KẾT LUẬN

## 4.1. Kết quả đạt được

AURA Fashion tích hợp catalog, giỏ hàng, hồ sơ, quản lý kho và quy trình tạo đơn trên cùng dữ liệu nghiệp vụ. Stylist truy xuất dữ liệu cửa hàng để trả lời theo quyền. Thanh toán VNPay Sandbox được tổ chức thành các bước khởi tạo, tiếp nhận, kiểm tra và đối soát. Kết quả được đối chiếu với mục tiêu của đề tài dưới đây.

Bảng 4.1. Đối chiếu kết quả với mục tiêu

| Mục tiêu | Kết quả đã kiểm chứng | Bằng chứng cần bổ sung |
|---|---|---|
| M1 · Nghiệp vụ cửa hàng | Có catalog theo SKU, giỏ, địa chỉ, checkout, sổ đơn, coupon, phiếu nhập và số liệu bán hàng theo quyền. Hồi quy chức năng đạt ở mốc 0a7d173. | Đo thời gian xử lý dưới tải ghi đồng thời nếu đặt mục tiêu hiệu năng. |
| M2 · Stylist | Có định tuyến, xác minh dữ liệu, truy xuất từ vựng và tích hợp vector tùy cấu hình. Thực nghiệm truy xuất lịch sử đạt coverage 85,16% trên 182 câu phát triển. Kiểm thử chức năng trên mốc tích hợp đạt. | Dữ liệu từng câu và kết quả giám khảo của U3.5. So sánh từ khóa–hybrid trên tập độc lập. |
| M3 · VNPay | Có PAY 2.1.0, Return, IPN, QueryDR, kiểm tra thông điệp và đối soát lặp an toàn. Các trường hợp tự động có phản hồi mô phỏng đạt ở mốc 0a7d173. | Chuỗi minh chứng nghiệm thu của cùng một giao dịch merchant Sandbox. |

## 4.2. Hạn chế và hướng phát triển

Dữ liệu demo có quy mô giới hạn và bộ đánh giá phát triển đã phục vụ điều chỉnh hệ thống. Kết quả chưa bao quát phân bố nhu cầu người mua thật. Hướng phát triển là xây dựng tập đánh giá độc lập đã duyệt, so sánh hai cấu hình truy xuất trên cùng dữ liệu và chấm tách theo nguồn câu trả lời. Kết quả cần kèm tỷ lệ đủ điểm và các lỗi dịch vụ.

Luồng VNPay có bằng chứng tự động cho các nhánh thành công, thất bại và chờ đối soát. Nghiệm thu cần đối chiếu cùng tham chiếu và số tiền trên cửa hàng và cổng. Khi mở rộng triển khai, cần đo thời gian đáp ứng, tỷ lệ lỗi và hành vi khi nhiều khách cùng cập nhật kho hoặc đối soát. Kết quả thử tải là căn cứ xem xét điều chỉnh tầng lưu trữ và cấu hình phục vụ.

# TÀI LIỆU THAM KHẢO

[1] Báo Điện tử Chính phủ, “Ra mắt Sách Trắng Thương mại điện tử Việt Nam năm 2022,” 13/09/2022. [Trực tuyến](https://baochinhphu.vn/ra-mat-sach-trang-thuong-mai-dien-tu-viet-nam-nam-2022-102220913164852303.htm).

[2] VNPay, “Tích hợp thanh toán PAY,” tài liệu Cổng thanh toán VNPay Sandbox. [Trực tuyến](https://sandbox.vnpayment.vn/apis/docs/thanh-toan-pay/pay.html).

[3] VNPay, “API yêu cầu truy vấn kết quả thanh toán và yêu cầu hoàn tiền Cổng thanh toán VNPAY,” tài liệu Cổng thanh toán VNPay Sandbox. [Trực tuyến](https://sandbox.vnpayment.vn/apis/docs/truy-van-hoan-tien/querydr%26refund.html).

[4] Shopify, “Adding variants,” Shopify Help Center. [Trực tuyến](https://help.shopify.com/en/manual/products/variants/add-variants).

[5] P. Lewis *et al.*, “Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks,” trong *Advances in Neural Information Processing Systems*, tập 33, tr. 9459–9474, 2020. [Trực tuyến](https://proceedings.neurips.cc/paper/2020/hash/6b493230205f780e1bc26945df7481e5-Abstract.html).

[6] SQLite Authors, “Transaction,” SQLite Documentation. [Trực tuyến](https://www.sqlite.org/lang_transaction.html).

[7] Nhóm AURA Fashion, “Mốc tích hợp và kiểm thử hồi quy,” commit 0a7d173, 11/12/2026. [Trực tuyến](https://github.com/Khangchumahe/NienLuanCHuyenNganh/commit/0a7d1739fcef724b730fe1eee92a1403074e6a3a).

[8] Nhóm AURA Fashion, “Thực nghiệm truy xuất trên tập phát triển 182 câu,” 28/11/2026, lưu trong lịch sử dự án tại mốc 1d1d589. [Trực tuyến](https://github.com/Khangchumahe/NienLuanCHuyenNganh/commit/1d1d5895f860a19a751a91c13c1d13fe7f638b23).

[9] S. Es, J. James, L. Espinosa-Anke và S. Schockaert, “RAGAs: Automated Evaluation of Retrieval Augmented Generation,” trong *Proc. EACL System Demonstrations*, tr. 150–158, 2024, doi: 10.18653/v1/2024.eacl-demo.16. [Trực tuyến](https://aclanthology.org/2024.eacl-demo.16/).

[10] LlamaIndex, “Correctness Evaluation,” LlamaIndex API Reference. [Trực tuyến](https://docs.llamaindex.ai/en/stable/api_reference/evaluation/correctness/).

Các nguồn trực tuyến được đối chiếu ngày 11/12/2026.

# PHỤ LỤC. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG

## A.1. Chuẩn bị môi trường

Chuẩn bị Python 3.12, Node.js 24, npm và trình duyệt. Tạo môi trường Python riêng và cài các phụ thuộc máy chủ. Ollama chỉ cần cho cấu hình embedding ngữ nghĩa. Thực hiện từ bản sao mã nguồn của AURA Fashion. Tạo môi trường, kích hoạt bằng cơ chế tương ứng với hệ điều hành, rồi cài phụ thuộc trong môi trường này.

```bash
python -m venv venv
```

```bash
python -m pip install -r requirements.txt
```


## A.2. Cấu hình môi trường

Dùng tệp cấu hình biến môi trường cục bộ hoặc đặt biến cho tiến trình. Chọn vùng dữ liệu SQLite dành riêng cho demo và để thư mục cha có quyền ghi. Thông tin khóa và mật khẩu do người vận hành cung cấp.

- **Máy chủ demo** — đặt `APP_ENV=development`, chọn `AURA_DB_PATH` và cấu hình `SECRET_KEY` khi cần giữ phiên qua các lần khởi động.
- **Tài khoản vận hành** — đặt `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `STAFF_EMAIL`, `STAFF_PASSWORD` theo vai trò cần tạo. Customer có thể tự đăng ký bằng giao diện.
- **Stylist** — đặt `CHATBOT_ENABLED=1`. Với demo không cần dịch vụ mô hình, chọn `CHATBOT_MODE=rules`. Với Gemini, đặt `GEMINI_API_KEY`, `GEMINI_MODEL` và dùng chế độ phù hợp. Với embedding, chạy Ollama, nạp `bge-m3`, đặt `AURA_EMBEDDING_MODEL=bge-m3` và `AURA_OLLAMA_URL`, sau đó yêu cầu Admin đồng bộ chỉ mục.
- **VNPay Sandbox** — với merchant thử nghiệm, đặt `AURA_GATEWAY_ENABLED=1`, `AURA_VNPAY_TMN_CODE` và `AURA_VNPAY_HASH_SECRET`. Cấu hình `AURA_GATEWAY_FRONTEND_URL` theo giao diện demo. Ở chế độ localhost dùng `AURA_VNPAY_LOCAL_ONLY=1`. Khi dùng callback công khai, đặt `AURA_GATEWAY_CALLBACK_BASE` theo máy chủ thử nghiệm và đăng ký nơi nhận phù hợp với merchant.

## A.3. Nạp dữ liệu và chạy ứng dụng

Tại thư mục gốc của dự án, nạp catalog và tài khoản demo vào cơ sở dữ liệu đã chọn. Tham số `--no-html` giữ nguyên giao diện khi nạp dữ liệu catalog.

```bash
python seed_products.py --no-html
python seed_accounts.py
python app.py
```

Trong một terminal khác, chuyển sang thư mục dự án giao diện React. Cài phụ thuộc và chạy Vite.

```bash
npm ci
npm run dev
```

Mở địa chỉ Vite hiển thị trên terminal, mặc định `http://127.0.0.1:5173`. Trong môi trường phát triển, Flask chạy tại cổng 5000 và Vite chuyển tiếp yêu cầu nghiệp vụ tới Flask.

## A.4. Chạy hồi quy

Trong môi trường thử nghiệm, cài phụ thuộc kiểm thử và Chromium. Cài phụ thuộc frontend như ở mục A.3. Đóng các tiến trình đang dùng cổng kiểm thử hoặc chuyển sang môi trường chạy cách ly.

```bash
python -m pip install -r requirements-dev.txt -r requirements-e2e.txt
python -m playwright install chromium
python scripts/run_all_tests.py
```

Đọc tóm tắt sáu bước và mã thoát. Bộ chạy tổng hợp thiết lập SQLite tạm và chế độ Stylist ngoại tuyến. Nếu bước trình duyệt chưa khởi động, kiểm tra cài đặt Chromium và môi trường trước khi quy lỗi cho một kịch bản nghiệp vụ.

## A.5. Sử dụng nhanh theo vai trò

- **Khách vãng lai** — mở catalog, chọn sản phẩm và SKU, thử thêm giỏ hoặc hỏi Stylist về sản phẩm công khai. Đăng ký và đăng nhập để tiếp tục checkout.
- **Customer** — cập nhật hồ sơ, lưu địa chỉ, kiểm tra giỏ, nhập coupon nếu có, rồi tạo đơn. Chọn VNPay khi Sandbox khả dụng. Sau khi quay về, đọc trạng thái đơn và yêu cầu đối soát nếu còn chờ.
- **Staff** — mở khu vực vận hành, kiểm tra biến thể, lập phiếu nhập với số phiếu riêng và xem đơn. Chỉ chuyển trạng thái theo thao tác được phép.
- **Admin** — quản lý catalog và biến thể, cấu hình coupon, xem dashboard theo kỳ, kiểm tra số liệu SQL và LLM. Khi thử cấu hình embedding, đồng bộ chỉ mục và kiểm tra số lượng sản phẩm đã lập chỉ mục.
