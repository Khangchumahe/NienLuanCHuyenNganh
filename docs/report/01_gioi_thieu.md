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
