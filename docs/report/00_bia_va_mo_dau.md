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
