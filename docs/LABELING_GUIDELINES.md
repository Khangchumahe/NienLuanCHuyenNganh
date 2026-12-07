# QUY ƯỚC GÁN NHÃN & XỬ LÝ TRUY VẤN (CHỐT HỌP NHÓM)

## I. Quy ước chuẩn hóa nhãn (Labeling Rules)

1. **Phân loại Váy / Đầm (`category` & `subtype`):**
   - Khách hỏi **"váy"** chung chung: `category = "đầm & váy"`, `subtype = null` (chấp nhận trả về cả đầm liền thân và chân váy).
   - Khách hỏi **"đầm"**: `category = "đầm & váy"`, `subtype = "dam"`.
   - Khách hỏi **"chân váy"**: `category = "đầm & váy"`, `subtype = "chan_vay"`.

2. **Màu sắc (`color`):**
   - Khách hỏi **"xanh"** chung chung: `color = "xanh"` (chấp nhận mọi sắc xanh có trong catalog như xanh navy, xanh dương, xanh rêu...).
   - Khách nêu rõ sắc độ (vd: "xanh navy"): `color = "xanh navy"`.

3. **Ngân sách (`budget` & `budget_mode`):**
   - Các cụm từ **"dưới X"**, **"nhỏ hơn X"**: `budget_mode = "under"` ($< X$).
   - Các cụm từ **"tối đa X"**, **"không quá X"**, **"X đổ lại"**, **"khoảng/tầm X trở xuống / đổ lại"**: `budget_mode = "cap"` ($\le X$, chỉ áp trần, **không** áp ngưỡng dưới).
   - Các cụm từ **"khoảng X"**, **"tầm X"**: `budget_mode = "about"` (dao động $\pm 15\%$ quanh $X$).
   - Tiếng lóng tiền tệ: `1 xị` = `100.000`, `1 lít` = `100.000`, `1 củ / 1 chai` = `1.000.000`.

4. **Chất liệu & Vải pha (`material` & `exact_material`):**
   - Chỉ nhắc tên chất liệu (vd: "áo cotton", "linen", "đũi"): `material = "<chất_liệu>"`, `exact_material = false` (khớp cả sản phẩm 100% lẫn vải pha có chứa chất liệu đó).
   - Khách yêu cầu nguyên chất (vd: "100% cotton", "cotton nguyên chất", "không pha"): `exact_material = true`.
   - Khách nhắc từ 2 chất liệu trở lên (vd: "len pha cotton", "polyester pha viscose"): `material = ["len", "cotton"]`, `exact_material = false`.

5. **Kích cỡ kiểu số / chữ (`size`):**
   - Nếu khách nhập dạng `"32 hay L"` hoặc `"size 30/M"`: ưu tiên chuẩn hóa về hệ size chữ chuẩn của catalog (`S`, `M`, `L`, `XL`) nếu có nhắc tới. Nếu khách chỉ nhập size số (vd: `"size 32"`), giữ nguyên giá trị hoặc map theo bảng quy đổi của shop; nếu không khớp bất kỳ biến thể nào trong DB thì trả `no_match`.

6. **Từ khóa tiếng Anh (`shirt` vs `T-shirt`):**
   - `"shirt"` -> `category = "sơ mi"`, `subtype = "so_mi"`.
   - `"t-shirt"` / `"tshirt"` / `"tee"` -> `category = "áo"`, `subtype = "ao_thun"`.

7. **Ngưỡng kết quả khi thiếu danh mục (`category = null`):**
   - Khi khách chỉ lọc theo thuộc tính (vd: "Linen trắng size M"): nếu tổng số sản phẩm thỏa mãn $\le 6$ (`R <= 6`), hệ thống **trả lời luôn** (`expected_action = "answer"`). Chỉ hỏi lại (`clarify`) khi số lượng kết quả $> 6$.

8. **Phối đồ (`group = "outfit"`):**
   - **Thiếu loại món bổ trợ** (vd: "phối món cùng phong cách"): Hệ thống tự gợi ý món khác loại, cùng `style` với món gốc (`expected_action = "answer"`) và câu trả lời phải nêu rõ đang gợi ý món gì.
   - **Yêu cầu nhiều loại món cùng lúc** (vd: "phối áo và quần"): `complement_categories = ["áo", "quần"]`. Khi hiển thị top-3 thẻ sản phẩm, bắt buộc có đủ đại diện của cả 2 nhóm khi catalog có đủ.
   - **Gọi tên món gốc không tồn tại trong catalog:** Không tự ý ép sang mẫu khác; gán `expected_action = "clarify"` hoặc `no_match` (tùy độ lệch tên) để xác nhận lại với khách.

---

## II. Bảng chốt xử lý 11 mẫu `undecided` (từ `retrieval_set_v3.jsonl`)

| ID | Câu hỏi gốc | Hành động chốt (`expected_action`) | Nhãn & Quy tắc áp dụng |
| :--- | :--- | :--- | :--- |
| **010** | Váy nữ nào đang có sẵn? | `answer` | `category: "đầm & váy"`, `subtype: null`. Trả cả đầm và chân váy. |
| **039** | Áo khoác màu xanh size M | `answer` | `color: "xanh"`. Lấy mọi sắc xanh của áo khoác size M trong catalog. |
| **043** | Linen trắng size M còn hàng | `answer` | `category: null`, `material: "linen"`, `color: "trắng"`, `size: "M"`. Vì $R=2 \le 6$ nên trả luôn cả áo và đầm. |
| **055** | Cho mình xem váy midi nữ | `answer` | `category: "đầm & váy"`, `subtype: null`, `soft_intent: true` (từ "midi"). Trả cả đầm và chân váy. |
| **064** | Áo khoác khoảng 700k trở xuống | `answer` | `budget: 700000`, `budget_mode: "cap"`. Chỉ áp trần $\le 700\text{k}$. |
| **066** | Quần nữ tầm 450k đổ lại | `answer` | `budget: 450000`, `budget_mode: "cap"`. Chỉ áp trần $\le 450\text{k}$. |
| **067** | cotton shirt dưới 300k | `answer` | `category: "sơ mi"`, `subtype: "so_mi"`, `material: "cotton"`, `budget: 300000`, `budget_mode: "under"`. |
| **104** | Áo Polo Nam Pique Đen phối món cùng phong cách? | `answer` | `base_product_id: 11`, `complement_categories: ["quần", "đầm & váy"]`. Tự gợi ý món khác loại cùng style "Đi làm, dạo phố" và nêu rõ trong câu trả lời. |
| **108** | Quần Kaki Nam Regular Đen phối áo công sở *(đã sửa tên)* | `answer` | Sửa "Slim Fit" $\rightarrow$ "Regular" theo seed (`base_product_id: 36`). Bổ sung 1 mẫu riêng test tên không tồn tại. |
| **110** | Quần Short Nam Basic Đen phối áo đi chơi *(đã sửa tên)* | `answer` | Sửa "Cotton Twill" $\rightarrow$ "Basic" theo seed (`base_product_id: 41`). |
| **111** | Áo Khoác Bomber Unisex Đen phối áo và quần | `answer` | `base_product_id: 51`, `complement_categories: ["áo", "quần"]`. Đảm bảo có cả áo và quần trong top-3 thẻ gợi ý. |

## III. ĐỀ XUẤT CHỜ NHÓM DUYỆT

- **Giá trần trơn.** Với câu như “Tìm áo 500k”, đề xuất hỏi làm rõ nếu chưa rõ khách muốn giá gần 500.000đ hay mức tối đa. Nếu khách nói “ngân sách 500k”, đề xuất dùng trần bao gồm biên.
- **Khoảng giá.** Với “từ 300k đến 500k”, đề xuất hai biên bao gồm, tính theo giá bán. Cần duyệt schema cho biên dưới trước khi thêm nhãn.
- **Câu hỏi tồn kho.** Với mẫu và biến thể đã xác định, đề xuất `answer` cả khi số lượng bằng 0, vì “hết hàng” là thông tin cần trả. Với yêu cầu tìm danh sách còn hàng, đề xuất `no_match` nếu danh sách rỗng. Thiếu tên mẫu cần xác nhận trước.
- **Tên món gần giống.** Đề xuất thử ngưỡng tương đồng tên chuẩn hóa 0,85 và chênh lệch ít nhất 0,10 với ứng viên kế tiếp. Vẫn hỏi lại nếu điểm dưới ngưỡng, có hai tên sát nhau hoặc phần khác biệt là loại, màu hay tên dòng sản phẩm. Nhóm cần duyệt thước đo, ngưỡng và mẫu thẩm định trước khi áp dụng.

Các đề xuất trên chưa áp dụng vào dữ liệu, SQL chấm hay quy tắc chatbot trong vòng K. Cảnh báo tồn kho trong validator chỉ phục vụ rà nhãn.
