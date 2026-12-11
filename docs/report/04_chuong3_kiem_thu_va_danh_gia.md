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
