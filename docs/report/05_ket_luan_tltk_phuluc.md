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
