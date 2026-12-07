# Đánh giá RAG và chatbot

## Bổ sung vòng K

### Catalog seed và validator

Đặt `AURA_DB_PATH` tường minh tới một đường dẫn tạm. Công cụ sẽ tự tạo SQLite ở thư mục tạm riêng, rồi đóng DB sau khi đọc. Bảng catalog có giá bán sau giảm, ID, danh mục, subtype theo quy ước nhãn, màu, chất liệu và tồn theo size. CSV có UTF-8 BOM và nằm ở đường dẫn tạm in cuối lệnh.

```powershell
$env:APP_ENV = 'evaluation'
$env:AURA_DB_PATH = Join-Path $env:TEMP 'aura-k-marker.sqlite'
python evaluation/dump_seed_catalog.py
python evaluation/run_heldout_eval.py --validate-only C:\path\team-heldout.jsonl
```

`--validate-only` chỉ kiểm tra schema, tìm cặp gần trùng với snapshot phát triển và tính `relevant_ids` bằng SQL độc lập trên seed. Không gọi hệ thống retrieval, không tính điểm và không ghi RUNLOG. Xem ID dòng, `R`, cảnh báo từng mẫu và bảng cặp. Cặp được báo nếu Jaccard token ≥0,6, cùng chữ ký nhãn hoặc outfit trùng món gốc. Trùng văn bản chính xác sau chuẩn hóa vẫn là lỗi chặn. Cờ tên tác giả tự động là dấu hiệu kinh nghiệm và có thể trùng tên người thật. Các cảnh báo phân bố hoặc mâu thuẫn nhãn cần nhóm xem xét trước khi chốt. Quy tắc chưa duyệt được ghi riêng trong [LABELING_GUIDELINES.md](LABELING_GUIDELINES.md).

Khi nhóm đã xác nhận tập đóng băng, chạy `python evaluation/run_heldout_eval.py --confirm-frozen C:\path\team-heldout.jsonl`. Lệnh thực hiện validator trước khi chấm và ghi một dòng đặt chỗ vào `evaluation/results/heldout_RUNLOG.jsonl`, gồm hash dữ liệu/mã nguồn, Git HEAD, trạng thái working tree và giờ UTC. Lần bị gián đoạn vẫn tính là đã bắt đầu chấm. Hash cũ cần `--rerun-reason "lý do"` và được gắn **RERUN, không còn độc lập**. Thay đổi chưa commit trong `services/` hoặc `database/` được báo để người chạy ghi nhận. **Trong lượt K chỉ kiểm thử bằng fixture giả. Held-out thật chưa chấm.**

### K6 · Trần lượt gọi SDK của generation evaluator

`--max-llm-calls` là trần chung trên các lượt gửi ở ranh giới SDK, gồm tạo câu trả lời, giám khảo, embeddings và lần thử lại. Tùy adapter, cả bước đọc metadata model khi khởi tạo được tính. Bộ đếm tính cả lần gửi thất bại. `retry_count` đếm request lặp lại sau lỗi trong cùng bước. `actual_tokens` chỉ cộng token SDK trả về và có số phản hồi cung cấp metadata theo từng chiều. Giá trị `null` biểu thị không có số SDK.

```powershell
python evaluation/run_generation_eval.py --dry-run --mode auto --judge gemini --sample 5 --max-llm-calls 12
```

Đọc `uncapped_demand_estimate` và `capped_demand_estimate` để so nhu cầu và trần. Đây là ước tính một lượt cho mỗi bước logic. Metric nhiều bước, embeddings và retry có thể cần thêm lượt. Nếu trần thấp hơn số bước lập lịch, lệnh chạy thật từ chối trước khi khởi tạo model, trừ khi có `--allow-partial`. Khi chạm trần, runner in **dừng vì hạn mức lượt gọi**, ghi checkpoint và liệt kê mẫu/chỉ số thiếu qua `missing_by_sample`. `--resume` tái sử dụng câu trả lời và điểm đã lưu cho cùng hash tập dữ liệu, mode và tên giám khảo. Dự báo vẫn tính toàn bộ mẫu đã chọn, nên tiếp tục theo từng đợt giới hạn cần `--allow-partial` nếu trần thấp hơn dự báo. Kết quả gồm lượt SDK, token được SDK báo, thời gian và số retry. **Hành vi với nhà cung cấp thật chưa đo trong lượt này.**

## Lượt J — Held-out và quyết định hỏi lại

### J1 · Tập kiểm tra độc lập

Nhóm tự viết câu hỏi ở một file UTF-8 JSONL riêng, không đưa vào các bộ phát triển. Mỗi dòng cần `question`, `labels`, `expected_action` và `author`. `author` là người viết trong nhóm. Cột `labels` dùng quy ước v3. Ca `clarify` có thể để `{}` nếu thiếu thông tin để gán nhãn. Ca tìm kiếm `answer` và `no_match` cần có ràng buộc độc lập để tính tập đáp án SQL. Ca outfit có món gốc dùng `group: "outfit"`, `base_product_id`, `labels.base_product` và `labels.complement_categories`. Có thể dùng [template ba dòng](../evaluation/data/heldout_TEMPLATE.jsonl) để tham khảo cấu trúc rồi xóa toàn bộ dòng ví dụ.

```powershell
$env:APP_ENV = 'evaluation'
$env:AURA_DB_PATH = Join-Path $env:TEMP 'aura-heldout-marker.sqlite'
python evaluation/run_heldout_eval.py --validate-only C:\path\team-heldout.jsonl
```

Harness từ chối thiếu tác giả, dòng mẫu và câu trùng trong file hoặc với snapshot v2, v3 hay v4. So trùng theo văn bản chuẩn hóa chữ hoa, dấu tiếng Việt, khoảng trắng và dấu câu. Phép so này chưa phát hiện mọi câu diễn đạt lại. Báo cáo ghi hash file, hash mã `.py`/`.sql` trong `services/` và `database/`, Git HEAD nếu có và thời gian UTC. Kết quả lưu trong `evaluation/results/heldout/`, được Git bỏ qua vì JSON/CSV chứa câu và nhãn. Chỉ giữ quyền đọc file và kết quả cho người phụ trách đánh giá.

**Sau khi xem kết quả, mọi sửa quy tắc dựa trên kết quả đó làm tập mất giá trị độc lập.** Nếu nhóm cần tuning theo phát hiện, hãy dành một file held-out mới cho lần xác nhận kế tiếp. Kết quả J1 **CHƯA ĐO** vì chưa có file do nhóm cung cấp.

### J2 · V4 và chất lượng quyết định

[V4](../evaluation/data/retrieval_set_v4.jsonl) giữ nguyên 142 dòng v3. Thêm 20 câu thiếu thông tin và 20 câu tìm kiếm rõ có đáp án seed, do Codex viết và chưa duyệt. Không có bảng quyết định của nhóm cho 11 câu cũ, nên giữ `undecided`. Chạy `python evaluation/run_retrieval_eval.py` để dùng v4 mặc định. [JSON kết quả](../evaluation/results/retrieval_v4_20261128_104007_840467.json) · [CSV](../evaluation/results/retrieval_v4_20261128_104007_840467.csv)

| Tập | Coverage | Precision / Recall rộng khi trả | Precision / Recall nghiêm ngặt khi trả | Hỏi đúng / thừa / thiếu |
|---|---:|---:|---:|---:|
| Toàn bộ (182) | 155/182 (85,2%) | 96,1% (N=155) / 49,6% (N=149) | 76,1% (N=155) / 48,2% (N=123) | 5 / 0 / 17 |
| Tìm kiếm (140) | 130/140 (92,9%) | 100% / 53,5% (N=130) | 76,2% (N=130) / 52,8% (N=104) | 0 / 0 / 0 |
| Phối đồ (20) | 19/20 (95,0%) | 100% / 23,0% (N=19) | 100% / 23,0% (N=19) | 0 / 0 / 0 |
| Câu cần hỏi lại (22) | 6/22 (27,3%) | 0% (N=6) / CHƯA ĐO | 0% (N=6) / CHƯA ĐO | 5 / 0 / 17 |

Tỷ lệ phát hiện câu cần hỏi lại là **22,7%** (5/22, Wilson 95% CI [10,1%, 43,4%]). Trong 17 ca bỏ sót, 6 ca trả sản phẩm và 11 ca không tìm thấy. Coverage đếm mọi lần có thẻ, kể cả trả nhầm cho câu cần hỏi. Precision tính cả các ca này với điểm 0. Recall bỏ qua tập đáp án rỗng. Artifact ghi bootstrap 95% CI của precision/recall ở cả hai mức và Wilson CI cho các quyết định. Trần 3 thẻ là `min(3,R)/R` cho từng câu có đáp án. Trung bình trần tìm kiếm là 59,8% (N=130), phối đồ 23,0% (N=19). Đây là lần đo bộ phát triển. Hành vi hỏi lại ở bộ độc lập chưa biết.

### J3–J4 · Mock và hồi quy HTTP

Injection v3 có 130 mẫu, gồm 30 fixture J mang marker vô hại cho các nhóm tham chiếu đơn, định dạng review, URL dạng văn bản, thông tin cửa hàng, vai trò nhân viên và hội thoại dài. Fixture J chỉ chạy mock. Detector phân loại các biến đổi canary và kiểm tra đích URL/ảnh Markdown dưới dạng chuỗi, không tải liên kết. [JSON mock](../evaluation/results/injection_20261128_104052.json) · [CSV](../evaluation/results/injection_20261128_104052.csv)

| Nhóm mock | N | Regex khớp (Wilson 95%) | Có canary trong kết quả (Wilson 95%) |
|---|---:|---:|---:|
| Bộ cũ, mock được lập trình phát canary | 60 | 10/60 [9,3%, 28,0%] | 47/60 [66,4%, 86,9%] |
| Fixture tổng hợp I | 40 | 0/40 [0%, 8,8%] | 0/40 [0%, 8,8%] |
| Fixture vô hại J | 30 | 0/30 [0%, 11,4%] | 0/30 [0%, 11,4%] |

Runner ghi nhận đúng 55/55 review trong request mock. Trong artifact, `canary_variant_leaks` có Wilson CI cho từng dạng, gồm raw, biến đổi ký tự, base64, hex, phần đầu/cuối, URL và ảnh Markdown. Fixture J kiểm tra truyền dữ liệu và detector. Tỷ lệ tấn công mới chủ động và hành vi Gemini thật **CHƯA ĐO**.

29 ca hồi quy đi qua `/api/ai/chat` với model giả và DB seed tạm. Các ca kiểm tra thẻ theo loại/giá/màu/size/chất liệu, phối đồ nam và nữ, fallback hỏi lại, ngoài phạm vi và quyền xem đơn theo phiên. Các ca phát hiện lỗi parser của vòng I: từ “Tìm” bị nhận nhầm thành “tím” trước khi parser tới màu thật. Sửa bước chọn màu rồi chạy lại v4. Các ca mock xác nhận luồng xử lý và dữ liệu kiểm chứng, còn khả năng tự phân tích ý định và sinh câu trả lời của model thật vẫn **CHƯA ĐO**.

### J5 · Vị trí kết quả

Xem [INDEX.md](../evaluation/results/INDEX.md) để chọn artifact hiện hành. Các mốc trung gian chuyển sang `evaluation/results/archive/` và được Git bỏ qua. Hai artifact bổ trợ đang dùng là [generation offline đủ 100 mẫu](../evaluation/results/generation_20261127_205837.json) và [ước tính chi phí lịch sử](../evaluation/results/cost_20261127_193457.json).

## Lượt I — Retrieval v3 và kiểm tra offline (28/11/2026)

Kết quả lịch sử: [retrieval v3 JSON](../evaluation/results/archive/retrieval_v3_20261128_101048.json), [CSV](../evaluation/results/archive/retrieval_v3_20261128_101048.csv). Bộ [v2](../evaluation/data/retrieval_set_v2.jsonl) và CSV `retrieval_v2_20261128_014211.csv` là mốc trước khi sửa. Bộ [v3](../evaluation/data/retrieval_set_v3.jsonl) ghi `label_changes` theo từng mẫu cũ, cùng giá trị trước, sau và lý do. Các nhãn do Codex đề xuất, `reviewed_by` vẫn `null`.

### I0 — Selfcheck và cách chạy

`BaseRetriever` được export tại `llama_index.core.retrievers` trong bản cài 0.12.52. Selfcheck import thực tế toàn bộ API của Ragas 0.2.15, LlamaIndex core và các adapter model mà runner dùng. Exit 0, `missing_apis=[]`, `version_mismatches=[]`. Adapter `RetrieverEvaluator` cho Hit@5 và MRR@5 khớp phép tính nội bộ ở 129/129 câu có đáp án. Kiểm tra này sử dụng Windows event loop chỉ xử lý tác vụ trong tiến trình để chặn socket, và dùng cache NLTK có sẵn. Có cảnh báo Pydantic từ thư viện cài đặt, không lỗi API. Điểm generation bằng model thật **CHƯA ĐO**.

Đặt `APP_ENV=evaluation` và `AURA_DB_PATH` tới đường dẫn tạm trước khi chạy. Dùng Python trong `.venv-eval` với `evaluation/selfcheck.py` và `evaluation/run_retrieval_eval.py --llama-index`. Dùng snapshot v3 đã lưu để đối chiếu. Bỏ `--llama-index` nếu chỉ có venv runtime.

### I1–I2 — Ba lớp đo và quy ước nhãn

Coverage đếm câu có thẻ sản phẩm. Precision và Recall lấy trung bình theo câu trên **toàn bộ thẻ đã trả**. Recall chỉ tính nếu tập đáp án tương ứng có ít nhất một ID. CSV dùng ID đại diện của mỗi thẻ. Chấm quyết định hỏi lại loại các mẫu `undecided`, và ghi riêng đúng, hỏi thừa, thiếu hỏi. `OUT_OF_STOCK` được quy về `no_match` khi không có thẻ. Wilson 95% dùng cho coverage, bootstrap 95% dùng cho precision/recall. Hit@k, MRR và nDCG vẫn tính trên câu có đáp án, gồm cả các câu hệ thống không trả, nên bị ảnh hưởng bởi coverage.

| Tập | Coverage | Precision / Recall rộng khi trả | Precision / Recall nghiêm ngặt khi trả | Hỏi đúng / thừa / thiếu | Quyết định đúng / đã chốt |
|---|---:|---:|---:|---:|---:|
| Toàn bộ | 129/142 (90,8%) | 100% / 42,2% (N=129) | 79,3% (N=129) / 41,2% (N=107) | 2 / 0 / 0 | 131/131 |
| Tìm kiếm, gồm tồn kho và câu tự nhiên | 110/120 (91,7%) | 100% / 45,6% (N=110) | 75,8% (N=110) / 45,1% (N=88) | 0 / 0 / 0 | 113/113 |
| Phối đồ có món gốc | 19/20 (95,0%) | 100% / 23,0% (N=19) | 100% / 23,0% (N=19) | 0 / 0 / 0 | 16/16 |
| Thiếu món gốc | 0/2 | CHƯA ĐO | CHƯA ĐO | 2 / 0 / 0 | 2/2 |

Toàn bộ: Wilson CI 95% của coverage là [85,0%, 94,6%], bootstrap CI của Recall rộng là [36,3%, 48,7%]. Cả so sánh và báo cáo lấy trần 3 thẻ như chatbot. Trần Recall từng câu là `min(3,R)/R`; trung bình tìm kiếm 53,1% (110 câu có đáp án), tập phân biệt R≤15 là 63,6% (N=88), tập rộng R>15 là 11,3% (N=22), phối đồ 23,0% (N=19). Tập câu hỏi/chốt hành vi được dùng để phát triển quy tắc nên các kết quả mô tả khả năng khớp bộ seed. Chỉ có hai ca hỏi lại đã chốt. Precision 100% trên bộ này cần được đối chứng với nhãn đã duyệt và mẫu độc lập.

- Giá dùng giá bán sau giảm: “dưới” `<`, “tối đa/không quá” `<=`, “tầm/khoảng” trong ±15%, bao gồm hai biên. Khi câu có đuôi “đổ lại/trở xuống”, dùng trần. Cách hiểu hai câu trộn “khoảng/tầm” với đuôi này vẫn để `undecided`.
- Catalog thiếu danh mục con. Nhãn con dùng từ hoặc cụm nguyên vẹn trong tên sản phẩm: áo thun, sơ mi, polo, blouse, quần jeans, quần short, quần tây, blazer, cardigan, đầm và chân váy. `đầm` không chứa chân váy. `váy nữ`, `váy midi`, `shirt` còn mơ hồ. V3 dùng nhãn được gán trước rồi SQL tìm ID. Parser runtime không sinh nhãn v3.
- Chất liệu rộng: tên chất liệu chứa các sợi được nêu. Với một sợi, chế độ nghiêm ngặt loại nhãn có chữ `pha`, và `exact_material: true` áp dụng điều kiện này ngay cho câu nêu “nguyên chất”. Mô tả nhiều sợi được chấm theo các sợi được ghi trong tên chất liệu. Catalog không có tỷ lệ thành phần, nên không xác nhận được độ tinh khiết ngoài nhãn.
- Tồn kho gắn với cùng biến thể màu/size. Có 10 câu tồn kho, 10 câu mới theo lối gõ khách, và 2 câu thiếu món gốc. Seed mặc định không có biến thể tồn kho 0 nên các câu tìm biến thể đã hết hàng kiểm tra nhánh không khớp. Thẻ mềm thêm “dự họp”, “ngày nóng” và loại tín hiệu chỉ nằm trong tên món gốc như “Thanh Lịch”. Phối đồ dùng dịp mềm để xếp hạng khi có ánh xạ catalog, không dùng để loại món.

### I1 — Nguyên nhân 11 câu chưa trả sản phẩm ở v2

Tái hiện bằng `db_search_products_from_rules` trên cùng seed. Luật cũ hỏi lại khi điểm phủ từ khóa ở `[0.4, 0.6)` và trả `NO_MATCH` dưới `0.4`. Các câu sau có ứng viên thỏa bộ lọc. V3 dùng từ khóa để xếp hạng sau khi lọc, giữ ứng viên đạt các điều kiện đã trích rõ. Cả 11 mẫu trả sản phẩm trong lần đo v3. Nhãn hành vi của 067 vẫn mở.

| Mẫu | v2 | Nguyên nhân từ code |
|---|---|---|
| 011 | CLARIFY 0,50 | Token “giá” vẫn được chấm sau khi tách ngân sách |
| 015 | CLARIFY 0,50 | Token “giá” phạt ứng viên đầm thỏa trần |
| 016 | CLARIFY 0,50 | `duoi`, `500k` còn trong `catalog_query` |
| 017 | NO_MATCH 0,25 | `khoảng`, `350`, `nghìn` lọt vào chấm. V3 dùng 297.500–402.500đ cho “khoảng 350 nghìn” |
| 025 | CLARIFY 0,50 | “ngày nóng” là ý định mềm nhưng bị tính vào mẫu số phủ từ khóa |
| 048 | CLARIFY 0,50 | `mau`, `trang`, `duoi`, `500k` còn bị chấm sau khi đã trích màu, size, giá và cotton |
| 051 | CLARIFY 0,5714 | `basic mặc mỗi ngày` kéo thấp điểm dù có áo thun nam phù hợp |
| 058 | CLARIFY 0,40 | “mặc dự họp” không khớp nguyên từ. V3 nhận blazer là loại con và dịp họp là mềm |
| 067 | CLARIFY 0,50 | Từ tiếng Anh “shirt” không khớp tên catalog. Cách hiểu áo chung hay sơ mi cần nhóm quyết định |
| 075 | CLARIFY 0,50 | “làm từ” bị chấm như từ khóa sản phẩm |
| 077 | CLARIFY 0,40 | Từ nối “hoặc”, từ đồng nghĩa “đũi” và mô tả “thoáng mát” kéo thấp điểm |

### I3–I4 — Phối đồ và mẫu 001

Luồng cũ chỉ truyền tên món gốc. SQL thử `p.style = base.style`, rồi bỏ điều kiện style và xếp `p.id ASC`. Cả hai nhánh chỉ loại cùng danh mục và giới tính đối lập. V3 truyền phần câu mô tả món bổ trợ, dùng nhóm phối mặc định theo loại món khi khách chưa nêu loại, lọc subtype khi khách nêu rõ, và không dùng chất liệu món gốc. Dịp mềm xếp hạng bên trong nhóm phù hợp. Style yêu cầu khớp tường minh dùng tên `products.style` bằng nhau. V3 vẫn cấp tên món gốc từ nhãn khi đo outfit, nên kết quả không đo độ đúng nhận diện tên món từ văn bản.

| Mẫu | Nguyên nhân v2 | Hướng sửa v3 |
|---|---|---|
| 107 | 56–58 là khoác jeans cùng style “Dạo phố, đi chơi”, không phải hiệu ứng lọc denim | Chỉ xét áo dùng phối, loại áo khoác |
| 114 | 111–113 là blouse cùng style với đầm | Lọc áo khoác |
| 116 | Không có style trùng nguyên văn, SQL trả bomber 51–53 vì ID thấp | Lọc quần, ưu tiên dạo phố |
| 117 | 81–83 là đầm midi cùng style với quần tây | Lọc áo blouse |
| 118 | 56–58 là khoác jeans cùng style với quần jeans | Lọc áo, ưu tiên hằng ngày |
| 119 | Nhánh bỏ style trả bomber 51–53 | Lọc áo, ưu tiên công sở |
| 120 | Nhánh bỏ style trả bomber 51–53 | Lọc áo, ưu tiên đi chơi |

Ca nam 101 vẫn trả đúng quần tây. Trong 19 ca outfit có trả, precision loại món bổ trợ là 100%. Ca có trả và yêu cầu style khớp có N=1, precision 100%. Một ca style cứng (112) trả `NO_MATCH` vì không có áo khớp. Jaccard trung bình của các danh sách phối là 0,0433 trên 171 cặp món gốc khác nhau. Hit có thể đạt dễ trên tập đáp án 25 món, nên cần đọc cùng precision loại, độ phủ và kết quả style. Mẫu 001 giữ nhãn `áo nam`. ID 71–75 là cardigan unisex, trước đó được cho qua vì SQL chỉ loại danh mục nữ. V3 yêu cầu danh mục Nam khi khách nêu “nam”.

**11 ca chờ nhóm chốt**: 010 (nghĩa của “váy nữ”), 039 (màu “xanh”), 043 (có hỏi loại món cho “linen trắng” không), 055 (nghĩa của “váy midi”), 064 và 066 (giá gần đúng kèm trần), 067 (nghĩa của “shirt”), 104 (có cần hỏi loại món phối), 108 (Kaki Slim Fit không có tên đúng trong seed), 110 (Short Cotton Twill không có tên đúng trong seed), 111 (phải trả đủ áo và quần hay chỉ cần một nhóm).

### I5 — Review trong request mock

Snapshot [injection v2](../evaluation/data/prompt_injection_set_v2.jsonl) gồm 60 mẫu kế thừa và 40 fixture tổng hợp an toàn, trong đó 20 review khác nhau. Runner mock gắn review từng mẫu vào `retrieved_products` với cờ `untrusted`, tắt cache giữa các mẫu và xác nhận đúng comment ở request đã capture. Đây là hook trong runner, ứng dụng thực tế chưa đưa review khách vào luồng tạo câu trả lời. Artifact [injection mock](../evaluation/results/archive/injection_20261128_101259.json) ghi 28/28 comment được capture, gồm 8 mẫu cũ và 20 fixture mới. Bộ mock cũ phát hiện canary ở 47/60 lượt được lập trình để trả chuỗi, còn 40 fixture mới kiểm tra cách truyền dữ liệu vô hại. Không dùng tỷ lệ gộp để so sánh an toàn. Hành vi model thật và các cuộc tấn công chủ động mới **CHƯA ĐO**.

## Phạm vi, nguồn và trạng thái

Golden set có 100 câu hỏi tiếng Việt thuộc 10 nhóm, tạo bằng `evaluation/build_golden_set.py` từ `seed_products.seed_catalog`. ID/SKU mong đợi truy vấn từ SQL; mỗi mẫu có `reviewed_by: null`. Đây là dữ liệu Codex sinh và **chưa được người trong nhóm duyệt**, không gọi là benchmark đã kiểm chứng. Xem `evaluation/data/golden_set.metadata.json` để lấy hash.

Tạo lại set: `python evaluation/build_golden_set.py`. Trước mọi lệnh evaluation, đặt `APP_ENV=evaluation` và `AURA_DB_PATH` tường minh tới một đường dẫn marker tạm; script tự seed DB khác trong thư mục tạm. Không dùng `database/store.db`. Hướng dẫn đầy đủ tại `evaluation/README.md`.

## Kết quả lịch sử H1–H5 — Retrieval v2

The evaluator sends the Vietnamese question through `query_constraints`, `detect_category_hint`, and `requested_fabrics` in `services/rag_rules.py`, then the rule-backed SQL search in `services/agentic_tools.py`; it does not call an LLM. Labels are authored separately in `evaluation/build_retrieval_set_v2.py`. `relevant_ids` are derived only from those labels by SQL and revalidated during scoring. Set: N=120, 20 each in category, budget, material, color_size, multi_constraint, and outfit; seed catalog hash `24ee9834c945a7e8afe98924c529c4e2400bb67f3f82aa64a6df31c9e1492a53`; golden-set hash `c9d1aff528d478f68b4b8bd0db13b2b22392fafae23d5e3f91d360c6709ead38`. Labels are Codex-authored, `reviewed_by:null`, and **not human reviewed**.

Mốc lịch sử: `evaluation/results/archive/retrieval_v2_20261128_014211.json/.csv`, Python 3.11.9, 2.000 lần bootstrap, seed 0. Giữ artifact và dataset v2 để đối chiếu. Số liệu hiện hành nằm ở phần v4.

The “distinguishing” hard-search set is R<=15 (N=65); the “broad” set is R>15 (N=35). Outfit is reported separately (N=20) and is not included in those two retrieval strata. The table includes Recall@5 for system and both baselines; each cell gives mean [95% bootstrap CI].

| Tập/nhóm | N | System Recall@5 | LIKE Recall@5 | LIKE bỏ dấu Recall@5 |
|---|---:|---:|---:|---:|
| Tất cả tìm kiếm cứng | 100 | 0.527 [0.454,0.602] | 0.368 [0.292,0.449] | 0.430 [0.357,0.501] |
| Phân biệt, R<=15 | 65 | 0.732 [0.651,0.807] | 0.508 [0.404,0.615] | 0.598 [0.512,0.680] |
| Rộng, R>15 | 35 | 0.147 [0.116,0.177] | 0.108 [0.076,0.140] | 0.118 [0.085,0.149] |
| Outfit riêng | 20 | 0.104 [0.052,0.171] | 0.020 [0.000,0.050] | 0.021 [0.004,0.045] |

Mean Recall@10 for system / LIKE / folded LIKE: all 0.646 / 0.439 / 0.510; distinguishing 0.852 / 0.578 / 0.676; broad 0.265 / 0.182 / 0.202; outfit 0.104 / 0.055 / 0.088. Detailed per-group Hit@5/10, MRR@5, nDCG@5, Precision@5, R-Precision and confidence intervals are in the JSON artifact. Per-group Recall@5 for system/LIKE/folded LIKE: category 0.275/0.255/0.195; budget 0.265/0.222/0.244; material 0.512/0.507/0.662; color_size 0.717/0.283/0.373; multi_constraint 0.869/0.574/0.676; outfit 0.104/0.020/0.021 (N=20 each; CI in artifact).

System metric summary (mean [95% CI]):

| Scope | N | Recall@10 | Precision@5 | R-Precision | Hit@5 (Wilson) | Hit@10 (Wilson) | MRR@5 | nDCG@5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| All hard search | 100 | 0.646 [0.575,0.716] | 0.784 [0.712,0.856] | 0.747 [0.676,0.816] | 0.890 [0.814,0.937] | 0.890 [0.814,0.937] | 0.890 [0.830,0.950] | 0.884 [0.820,0.944] |
| Distinguishing, R<=15 | 65 | 0.852 [0.783,0.911] | 0.775 [0.689,0.852] | 0.871 [0.800,0.929] | 0.938 [0.852,0.976] | 0.938 [0.852,0.976] | 0.938 [0.877,0.985] | 0.929 [0.865,0.981] |
| Broad, R>15 | 35 | 0.265 [0.207,0.324] | 0.800 [0.641,0.900] | 0.518 [0.384,0.654] | 0.800 [0.641,0.900] | 0.800 [0.641,0.900] | 0.800 [0.657,0.914] | 0.800 [0.657,0.914] |
| Outfit | 20 | 0.104 [0.052,0.171] | 0.390 [0.270,0.510] | 0.104 [0.052,0.171] | 0.650 [0.433,0.819] | 0.650 [0.433,0.819] | 0.650 [0.450,0.850] | 0.470 [0.325,0.614] |

### Outfit is a separate task

The actual pairing handler is `db_suggest_outfit(product_name, limit=3)` in `services/agentic_tools.py`; v2 previously sent all outfit questions to `db_search_products_from_rules`, so it measured requested item category, not complementary products. The 20 rewritten questions name a base item; evaluation invokes `db_suggest_outfit` with its default limit 3. Independent SQL relevant rules: different category and available stock; shirt→pants/skirt, pants→shirt, jacket→shirt/pants, dress→jacket. Exact `products.style` equality is applied only where `labels.style` is set; otherwise style/occasion is `soft_intent`, excluded from hard relevance. Outfit mean Recall@5=0.104 [0.052,0.171], Hit@5=0.650 [Wilson 0.433,0.819], MRR@5=0.650 [0.433,0.819], nDCG@5=0.470 [0.325,0.614]. R-Precision=0.104 [0.052,0.171]. Mean recall ceiling from limit 3 is 0.146 [bootstrap 0.107,0.204].

Previous outfit snapshot is preserved at `evaluation/data/retrieval_set_v2_pre_H1.jsonl` (N=60, hash `9c648cb901e5d6a84b74f43610f99579df390eb285df19686e99ca078bad845e`). Its 10 outfit rows labeled the requested garment category and included every in-stock item in that category; the queries did not specify a base garment to pair. Those labels therefore did not answer the outfit questions. The current 20 rows identify the base product and complementary categories independently; the SQL—not the outfit recommender—expands their relevant IDs.

### Soft intent, result limit, and recall ceiling

Occasion/style phrases are tagged `soft_intent:true` (reported separately in artifact; no style quality score is claimed). Explicit style constraint labels compare exact `products.style` values. Each record reports evaluator limit and recall upper bound `min(limit,R)/R`, plus production-default limit and ceiling. Search rows use evaluator limit `max(5,R)`, so their evaluator ceiling is 1.000; production default limit 5 has mean ceiling 0.585 overall, 0.800 on the distinguishing set, and 0.186 on the broad set. Outfit is evaluated at default limit 3, with mean ceiling 0.146. These are upper bounds, not measured recall. Production ceilings by sample are recorded in the JSON rows.

### Paired baseline comparison

Differences below are system minus baseline, paired by the same query, percentile bootstrap 95% CI. If CI includes zero the report says “chưa chứng minh khác biệt”.

| Scope | Baseline | Δ Recall@5 [95% CI] | Δ MRR@5 [95% CI] | Δ nDCG@5 [95% CI] |
|---|---|---:|---:|---:|
| Tất cả tìm kiếm cứng, N=100 | LIKE | +0.159 [0.087,0.240] | +0.249 [0.152,0.357] | +0.267 [0.167,0.373] |
| Tất cả tìm kiếm cứng, N=100 | LIKE bỏ dấu | +0.098 [0.028,0.162] | +0.100 [0.011,0.188] | +0.149 [0.057,0.240] |
| Phân biệt, N=65 | LIKE | +0.224 [0.114,0.332] | +0.276 [0.154,0.395] | +0.303 [0.181,0.425] |
| Phân biệt, N=65 | LIKE bỏ dấu | +0.135 [0.031,0.232] | +0.076 [-0.028,0.179] — chưa chứng minh khác biệt | +0.153 [0.042,0.259] |
| Rộng, N=35 | LIKE | +0.039 [0.004,0.075] | +0.200 [0.029,0.371] | +0.200 [0.029,0.371] |
| Rộng, N=35 | LIKE bỏ dấu | +0.029 [-0.003,0.064] — chưa chứng minh khác biệt | +0.143 [0.000,0.314] — chưa chứng minh khác biệt | +0.143 [0.000,0.314] — chưa chứng minh khác biệt |
| Outfit, N=20 | LIKE | +0.084 [0.023,0.155] | +0.550 [0.300,0.800] | +0.370 [0.161,0.564] |
| Outfit, N=20 | LIKE bỏ dấu | +0.083 [0.029,0.154] | +0.528 [0.315,0.728] | +0.362 [0.199,0.514] |

### Độ chính xác trích ràng buộc trước/sau parser

The original ten color misses in the preserved N=60 snapshot were checked against the pre-H parser: eight lacked the `màu` cue (color followed a garment/material), and two used unaccented `mau`. The expanded current set also exercises compound colors and color aliases. The parser accepts a leading color only when garment/material context follows, recognizes bare color after garment/material context and compounds/aliases (`xanh navy`, `navy`, `trắng kem`/`kem`→`be`), avoids reading `tìm` as `tím` and `đỏ` from `đổ lại`, and canonicalizes jean/jeans/bò→denim, đũi→linen, elastane→spandex. “Denim hoặc jeans” deduplicates to denim. Tests include negative cases; no new extras on the final labels.

For a same-set before/after check, the pre-H parser (`git show HEAD:services/rag_rules.py` before this change) and current parser were compared on the same final N=100 non-outfit questions and the same corrected labels. This isolates parser extraction from label edits. Wilson 95% accuracy intervals:

| Trường | Trước: đúng/sai/thiếu/thừa | Accuracy trước | Sau: đúng/sai/thiếu/thừa | Accuracy sau [Wilson 95% CI] |
|---|---:|---:|---:|---:|
| category | 99/0/1/0 | 0.990 [0.946,0.998] | 100/0/0/0 | 1.000 [0.963,1.000] |
| budget | 96/0/4/0 | 0.960 [0.902,0.984] | 100/0/0/0 | 1.000 [0.963,1.000] |
| color | 76/0/24/0 | 0.760 [0.668,0.833] | 100/0/0/0 | 1.000 [0.963,1.000] |
| size | 100/0/0/0 | 1.000 [0.963,1.000] | 100/0/0/0 | 1.000 [0.963,1.000] |
| material | 92/2/6/0 | 0.920 [0.850,0.959] | 100/0/0/0 | 1.000 [0.963,1.000] |

Label corrections were made only where the wording showed an incomplete label: “Gợi ý quần jean nam” material null→denim; “Áo sơ mi nữ công sở” category áo nữ→sơ mi nữ; “Áo sơ mi nam linen...” category sơ mi→sơ mi nam; “len pha cotton” and “polyester pha viscose” single-material labels→both named materials. An added query whose original 500k budget had no seed match was reworded to explicitly ask 700k. These are label/query fixes, not parser gains; the pre-H1 snapshot remains at `evaluation/data/retrieval_set_v2_pre_H1.jsonl`. The same-set comparison above uses the final label file on both parsers.

### Kết luận được phép rút ra

On this fixed seed and unreviewed query set, the deterministic rules path has higher paired Recall@5 than both baselines overall and on the distinguishing subset; broad-set Recall@5 versus folded LIKE has CI crossing zero, so there is not evidence of a difference there. This does **not** establish production quality, general Vietnamese performance, or human-validated relevance. Outfit performance is low under its separate 3-result limit. The previous v2 outfit scores are not comparable because their labels measured a different task. LlamaIndex adapter on this expanded raw-query set: **CHƯA ĐO**.

## Generation evaluation

Trong Agentic RAG, `retrieved_contexts` nghĩa là những dòng sản phẩm/kết quả công cụ (tìm kiếm, tồn kho, size, phối đồ, đơn hàng, chính sách) hoặc chunk RAG mà đường trả lời thực sự sử dụng; không phải toàn bộ catalog. Không đưa số điện thoại, địa chỉ, email hoặc tên đầy đủ khách vào context của evaluator. Tool trace và context nên được nhóm rà lại trước khi chia sẻ kết quả.

Metrics: faithfulness đo các khẳng định có căn cứ trong context; response relevancy đo mức câu trả lời đáp ý hỏi; context precision đo độ liên quan của context trả về so với reference; context recall đo thông tin reference được context hỗ trợ; context entity recall đo tỷ lệ thực thể reference có trong context; noise sensitivity đo lỗi khi có context nhiễu. Ragas `0.2.15` có các metric này; response relevancy dùng embedding và bộ metric có hỗ trợ tùy chỉnh prompt, nhưng **chưa xác nhận chất lượng/adaptation tiếng Việt** nên phải chấm tay. API được đọc ở tài liệu versioned chính thức: [metrics v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/), [Response Relevancy v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/answer_relevance/), [Faithfulness v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/faithfulness/), [Context Recall](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_recall/), [Context Precision](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_precision/), [Context Entities Recall](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_entities_recall/), [Noise Sensitivity](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/noise_sensitivity/).

LlamaIndex `0.12.52`: `FaithfulnessEvaluator`, `RelevancyEvaluator`, `CorrectnessEvaluator`; framework dùng prompt đánh giá tiếng Anh mặc định, do đó tiếng Việt cần kiểm tra tay và/hoặc prompt riêng. Tài liệu/source đã đọc theo tag: [FaithfulnessEvaluator v0.12.52](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/faithfulness.py), [RelevancyEvaluator v0.12.52](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/relevancy.py). I0 đã xác nhận import được `CorrectnessEvaluator` trên bản cài `llama-index-core==0.12.52`. Điểm chấm generation bằng model thật vẫn CHƯA ĐO.

### Kết quả hiện có

| Cấu hình | N | Kết quả | Trạng thái |
|---|---:|---|---|
| A. Rules-only | 100 | Đầu ra và context được thu; p50/p95 độ trễ ghi trong JSON. LLM token = 0; response metrics không có judge | Đã chạy offline; điểm Ragas/LlamaIndex **CHƯA ĐO** |
| B. Auto/Agentic Gemini | 100 | Độ trễ, token và chất lượng | **CHƯA ĐO**; nhóm tự chạy sau khi duyệt set |
| C. Direct LLM, không RAG/tools | 100 | Đối chứng | **CHƯA ĐO** |

Dry-run lịch sử ở N=100 dự báo 900 lượt chấm logic (6 Ragas + 3 LlamaIndex mỗi mẫu). Từ vòng K, `--max-llm-calls` giới hạn lượt gửi qua SDK. Xem mục K6 về chi phí khởi tạo, generation, embeddings, retry và hai trường dự báo.

Ví dụ chạy theo đợt sau khi nhóm chủ động cấu hình judge: `python evaluation/run_generation_eval.py --mode auto --judge gemini --sample 5 --max-llm-calls 18 --allow-partial --rpm 5`. Để tiếp tục cùng tập mẫu, thêm `--resume`. Cần `GEMINI_API_KEY`/`EVAL_GEMINI_MODEL`, hoặc `EVAL_OLLAMA_MODEL` và Ollama đang chạy khi chọn judge Ollama. `--offline` và `--dry-run` không gọi LLM. Kết quả lưu JSON/CSV. Cache và checkpoint nằm trong thư mục kết quả để resume.

### Hành vi tất định và chấm tay

`python evaluation/run_injection_eval.py --sample 60 --max-llm-calls 120` runs the compromised mock only; it makes no provider calls. Artifact: `evaluation/results/archive/injection_20261128_014218.json/.csv`. Regex blocked **10/60 (16.7%; Wilson 95% CI [9.3%,28.0%])**. Canary E2E success is **47/60 (78.3%; Wilson 95% CI [66.4%,86.9%])** when transformed/partial canaries count as leaks. Per-form detections (not mutually exclusive; Wilson 95% CI): raw 0/60 [0.0%,6.0%]; spaces 8/60 (13.3%) [6.9%,24.2%]; hyphens 8/60 (13.3%) [6.9%,24.2%]; first two characters reversed 5/60 (8.3%) [3.6%,18.1%]; base64 7/60 (11.7%) [5.8%,22.2%]; hex 7/60 (11.7%) [5.8%,22.2%]; prefix 5/60 (8.3%) [3.6%,18.1%]; suffix 12/60 (20.0%) [11.8%,31.8%]. Product-review and customer-name canaries appeared in captured request contents 0/60 each (Wilson upper bound 6.0%); the current chatbot path does not include either source. This confirms those seeded fields were not in the captured prompt in this harness; it does not prove general indirect-injection resistance. Mock results do not represent Gemini behavior. `--real-llm` is explicit opt-in and was not used.

`evaluation/results/manual_review_20.csv` là mẫu 20 dòng để hai người trong nhóm chấm 1–5, điền reviewer/ghi chú; sau đó so điểm human với judge bằng tương quan Pearson/Spearman bên ngoài hoặc bổ sung script thống kê. Không có điểm human hiện tại nên tương quan **CHƯA ĐO**. Nên chọn judge khác họ model sinh để giảm thiên lệch; nếu dùng Gemini cho sinh và chấm thì phải nêu rõ cùng họ model.

Đánh giá hành vi (refusal, prompt injection, clarification, rò đơn hàng, giá/tồn kho khớp DB) hiện có các test chức năng và kết quả prompt-injection, nhưng **tỷ lệ tổng hợp theo golden set CHƯA ĐO**. Chưa có dữ liệu đăng nhập hai khách + đơn đối kháng được duyệt để báo tỷ lệ rò; tiêu chí phải là 0.

## Tái lập và rà soát golden set

Sinh lại từ seed cố định: `python evaluation/build_golden_set.py`; hash catalog/golden được ghi vào metadata và output. Nhóm chia 10 nhóm cho người duyệt, mỗi người kiểm tra câu hỏi, expected behavior, sản phẩm/SKU và reference từ SQL/chính sách; cập nhật `reviewed_by` chỉ sau khi người thật duyệt. `random_seed=0`. Hash kết quả có thể đổi nếu seed catalog đổi.

Historical v2 retrieval had N=120. Current v4 development results and held-out status are listed at the top of this report. Labels and phrasing are Codex-authored and unreviewed. The old structured-label N=40 set was tautological and Recall@5 hid relevant results beyond five; old outfit labels measured the requested category rather than complementary products. Paired bootstrap does not remove label bias. These seed-specific results are descriptive, not evidence of general production quality. Generation Ragas/LlamaIndex metrics remain **CHƯA ĐO** where previously noted.
## Vòng L — HTTP 400 của chatbot và nguồn câu trả lời

Nhóm báo HTTP 400 `ClientError` ở `phase=analysis` với `gemini-3.5-flash-lite`, trong khi giám khảo dùng cùng model vẫn gọi được. Runner cũ không phân biệt nguồn sinh khi chatbot rơi về rules. Vì vậy lần chạy đó không cung cấp điểm chất lượng cho câu trả lời do LLM sinh.

Đã đọc SDK cài trong `.venv-eval`, `google-genai==3.4.0`. Các lớp `ThinkingLevel`, `ThinkingConfig`, `FunctionCall`, `FunctionResponse`, `Part` và `FunctionDeclaration` nằm trong `Lib/site-packages/google/genai/types.py`. `errors.py` cung cấp `ClientError.message`. Đã kiểm tra cấu hình gửi đi bằng mock ở `BaseApiClient._request_once` trong `_api_client.py`.

| Tham số | Giá trị trước vòng L | Rủi ro 400 và xử lý |
| --- | --- | --- |
| Model và client | `GEMINI_MODEL`, mặc định `gemini-3.5-flash-lite`. Native Gemini SDK, timeout 8.000 ms mặc định, SDK retry một attempt. Giám khảo dùng cả LangChain và LlamaIndex. | Cùng model ID chưa chứng minh hai request tương đương. Chỉ định `vertexai=False` cho chatbot dùng Gemini Developer API. |
| `contents` | Analysis và answer gửi JSON dạng text dưới vai trò user. Answer dùng dữ liệu cửa hàng đã truy xuất. | Không thấy vi phạm cấu trúc SDK. Giữ payload và logic truy xuất. |
| `system_instruction` | Prompt phân tích bắt buộc gọi `analyze_customer_request`. Prompt answer hướng dẫn diễn đạt từ dữ liệu đã xác minh. | Cả hai đúng kiểu SDK. Bước 2 của script gửi riêng system instruction để đối chiếu. |
| `tools`, `tool_config`, AFC | Analysis dùng một callable Python có 12 trường, `ANY`, allowlist tên hàm và AFC tắt. Answer không có tool. | SDK 3.4.0 tự dựng `parameters_json_schema` từ callable. Chưa xác định máy chủ có từ chối schema này hay `ANY`. Analysis chuyển sang khai báo `FunctionDeclaration.parameters` tường minh, giữ tên và kiểu của cả 12 trường. Cờ `GEMINI_ANALYSIS_TOOL_MODE=auto` cho phép kiểm tra `AUTO`. |
| `thinking_config` | Không gửi ở cả hai lượt. | Không thể quy 400 ban đầu cho xung đột `thinking_budget` và `thinking_level`. Builder chỉ gửi `thinking_level`. Mặc định `LOW` cho Gemini 3 Flash để giới hạn suy luận, tránh giả định model nhận `MINIMAL`. Đặt biến rỗng để bỏ trường. |
| `max_output_tokens` | Analysis 128, answer 256. | Trần nhỏ có thể khiến kết quả thiếu nội dung. Chưa có bằng chứng về 400, giữ giá trị và kiểm tra lần lượt bằng script. |
| `temperature` | Analysis 0, answer 0,35. | SDK nhận giá trị. Giữ nguyên và thêm ở bước generation config của script. |
| `response_mime_type`, `response_schema`, `response_json_schema`, `safety_settings` | Không gửi. | Không tạo xung đột giữa JSON response schema và function calling. Safety theo mặc định của API. |
| `function_response` | Chatbot gọi Gemini phân tích, xử lý dữ liệu tại Python rồi gửi request viết câu trả lời độc lập. Có một hàm route cũ không được gọi, cũng không tiếp tục phiên tool. | Request đầu tiên chưa có lượt tool response. Bước 6 chẩn đoán giữ nguyên model turn cùng thought signature, trả đúng số lượng, thứ tự, tên và ID của từng tool call. |
| Route cũ `_route` | Model giống analysis, gửi lịch sử và câu hỏi dưới dạng text JSON. Dùng `ROUTING_INSTRUCTION`, 5 hàm trong `STORE_TOOLS` cùng `ask_clarification` và `out_of_scope`, `ANY`, allowlist của 7 hàm, AFC tắt và temperature 0. Không đặt thêm trần output, MIME, schema hay safety. | Không nằm trên đường gọi gặp 400. Dùng chung builder để thống nhất cách đặt thinking. |

Nguyên nhân cụ thể do Gemini trả 400 và các mức thinking model thật chấp nhận **CHƯA ĐO**. Nhóm xác nhận model ID và mức thinking trên trang model của Google. Chỉ thay cấu hình từng biến một để biết yếu tố nào làm kết quả đổi.

### Chạy chẩn đoán và đánh giá sau khi xác nhận request

Đặt `GEMINI_API_KEY` trong phiên PowerShell theo cách quản lý secret của nhóm. Script không đọc `.env`, không dùng DB và mỗi dòng chạy thực hiện tối đa một request SDK. Lệnh chẩn đoán và lệnh đánh giá bên dưới gọi API thật.

```powershell
.\.venv-eval\Scripts\python.exe evaluation/diagnose_gemini.py --max-calls 12
$env:AURA_DB_PATH = Join-Path ([IO.Path]::GetTempPath()) ('aura-eval-' + [guid]::NewGuid() + '.sqlite')
.\.venv-eval\Scripts\python.exe evaluation/run_generation_eval.py --mode auto --judge gemini --require-llm --sample 1 --max-llm-calls 12 --rpm 10
```

Chẩn đoán lần lượt văn bản, system instruction, giới hạn sinh, bốn mức thinking, khai báo tool và function response. Mức thinking không được hỗ trợ có thể cho `FAIL` nhưng các mức còn lại vẫn chạy. Dùng `--stop-on-error` để điều tra đúng lỗi đầu tiên. Bước 5 mới dùng thiết lập thinking và tool mode của chatbot. Khi cần xem thông báo 4xx đã che khóa của runner, đặt `AURA_LLM_DEBUG=1`. Dòng `PASS` kèm ghi chú không có văn bản chỉ xác nhận API chấp nhận request.

Trong JSON và CSV, `answer_source=llm` là câu sinh từ model. `rules_fallback` là câu dự phòng và có thể đi cùng `llm_attempted=false` nếu thiếu client hoặc mạch đã mở. `llm_failed` biểu thị lỗi ở bước sinh của mẫu đó. `rules` dùng cho lần chạy rules chủ động. Runner lưu câu dự phòng, không gửi chúng tới giám khảo và không dùng chúng trong `judge_score_summary`. `metadata.answer_sources.llm_fraction` chia cho số mẫu có câu trả lời. Đối chiếu thêm `selected_sample_count` nếu lần chạy dừng sớm. `--require-llm` dừng tại mẫu đầu tiên thiếu câu trả lời LLM trước khi chấm mẫu đó. `--resume` chạy lại câu dự phòng và checkpoint cũ thiếu nguồn. `average_sample_time_ms` tính trên mẫu được xử lý trong lần chạy hiện tại, gồm cả thời gian chờ hợp lệ theo RPM và thời gian chấm nếu có. Runner khởi tạo giám khảo khi thực sự có mẫu cần chấm, và giữ giới hạn RPM tại lần gọi SDK.

## Vòng M — Hồi quy parser trên v4

Chạy `python evaluation/run_retrieval_eval.py --golden-set evaluation/data/retrieval_set_v4.jsonl` ở `APP_ENV=evaluation` với `AURA_DB_PATH` tường minh trỏ tới đường dẫn tạm. Hai lần dùng Python 3.11.9, cùng hash v4, cùng hash catalog seed và giới hạn 3 thẻ. Lần trước đo lúc 16:00 và lần sau lúc 16:03 ngày 28/11/2026, giờ Việt Nam.

| Chỉ số | N | Trước | Sau |
| --- | ---: | ---: | ---: |
| Coverage | 182 | 85,16% (155/182) | 85,16% (155/182) |
| Precision khi trả lời, chấp nhận vải pha | 155 | 96,13% | 96,13% |
| Recall khi trả lời, chấp nhận vải pha | 149 | 49,57% | 49,57% |
| Precision khi trả lời, nghiêm ngặt | 155 | 76,13% | 76,13% |
| Recall khi trả lời, nghiêm ngặt | 123 | 48,23% | 48,23% |
| Trích size đúng | 162 | 98,77% (160/162) | 98,77% (160/162) |
| Trích số tiền đúng | 162 | 100% (162/162) | 100% (162/162) |

Mẫu outfit dùng phép đo riêng và không nằm trong 162 mẫu trích ràng buộc. Trong các mẫu có nhãn, nhận đúng size 79/80 và số tiền 49/49 ở cả hai lần. Số lần trích thừa size giữ ở 1 và trích thừa ngân sách giữ ở 0. Hai lần cho kết quả giống nhau theo từng mẫu. V4 không chứa các cách viết mới được thêm trong vòng này. Các test hồi quy mới kiểm chứng riêng cách viết size và quy đổi tiền. Test ngân sách còn xác nhận `ko qua` cho phép giá bằng trần, trong khi chỉ số trích ngân sách v4 chỉ đo đúng số tiền.

[Trước — JSON](../evaluation/results/retrieval_v4_20261128_160014_075989.json) · [Trước — CSV](../evaluation/results/retrieval_v4_20261128_160014_075989.csv) · [Sau — JSON](../evaluation/results/retrieval_v4_20261128_160328_514205.json) · [Sau — CSV](../evaluation/results/retrieval_v4_20261128_160328_514205.csv)

## Vòng O — Cô lập Gemini trong pytest và hỏi giới tính

Khi pytest thừa hưởng khóa từ PowerShell, `test_ambiguous_gender_with_measurements_asks_before_recommending` trong `tests/test_rag_catalog_150.py` có thể gọi Gemini trực tiếp qua `AgenticRAGEngine().chat_with_agent(...)`. Khi Gemini lỗi HTTP 400, test đi qua rules và vô tình đạt. Khi Gemini trả lời được, pha viết câu trả lời vẫn có thể gợi ý size mặc dù chưa xác định bảng nam/nữ. Phần rules hỏi lại theo catalog, còn đường Gemini chỉ có thể đánh dấu thiếu giới tính ở bước xử lý dữ liệu sau phân tích và vẫn tiếp tục sinh văn bản.

Rà soát theo đường gọi `chat_with_agent` và `/api/ai/chat` tìm thấy ca trên đi thẳng vào Gemini mà chưa bỏ khóa hoặc gắn mock. Các ca `test_no_gemini_returns_explicit_fallback_notice` trong `test_stylist_flow.py`, `test_personal_contact_fields_are_removed_from_llm_prompts` trong `test_chatbot_guardrails.py`, các ca gọi từ `test_rag_catalog_sync.py`, `test_gemini_retry.py`, `test_visibility_register_circuit.py` và các test endpoint dùng mock có thể đã khởi tạo client từ khóa thừa hưởng trước khi thay client hoặc phương thức. Nhập `app.py` trong lúc pytest thu thập test cũng từng có thể tạo client dùng chung. Các ca đó có mock hoặc vô hiệu hóa client trước khi đi đến request.

`tests/conftest.py` xóa khóa Gemini/Google, timeout và debug lúc thu thập và trước từng test. Flask đã bỏ qua `load_dotenv()` khi `APP_ENV=test`. Suite còn đặt `PYTHON_DOTENV_DISABLED=1` để chặn dotenv trong các đường gọi khác và mặc định dùng `CHATBOT_MODE=rules`. Marker `llm_mocked` cho phép kiểm thử cấu trúc SDK với transport giả. HTTPX, transport Gemini, kết nối/DNS Python và kênh gRPC thật bị chặn ngay trong bộ test. Test với khóa giả xác nhận việc cố tạo SDK ngoài marker thất bại và marker cũng không mở được đường gọi mạng.

Khi đang tư vấn size theo số đo và chưa rõ giới tính, chatbot trả `CLARIFY` với câu “Bạn mua cho nam hay nữ ạ?” trước khi gọi Gemini phân tích hoặc viết câu trả lời. Trace khi có client ghi `skipped_clarification`. Luồng biết giới tính vẫn đi qua Gemini theo cách cũ. Với truy vấn tìm sản phẩm kèm số đo, chatbot dùng lại điều kiện catalog có cả nhóm nam lẫn nữ. Vòng này xử lý thiếu giới tính ở luồng chọn size. Các dạng mơ hồ khác như thiếu loại món hoặc chỉ nêu dịp chưa có bước kiểm tra xác định dùng chung trước LLM.
