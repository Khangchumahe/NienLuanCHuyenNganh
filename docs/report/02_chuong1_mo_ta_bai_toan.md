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
