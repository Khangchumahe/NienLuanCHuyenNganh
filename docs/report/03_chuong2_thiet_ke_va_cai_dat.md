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
  direction LR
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
  direction LR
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
