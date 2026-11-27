# Đánh giá RAG và chatbot

## Phạm vi, nguồn và trạng thái

Golden set có 100 câu hỏi tiếng Việt thuộc 10 nhóm, tạo bằng `evaluation/build_golden_set.py` từ `seed_products.seed_catalog`. ID/SKU mong đợi truy vấn từ SQL; mỗi mẫu có `reviewed_by: null`. Đây là dữ liệu Codex sinh và **chưa được người trong nhóm duyệt**, không gọi là benchmark đã kiểm chứng. Xem `evaluation/data/golden_set.metadata.json` để lấy hash.

Tạo lại set: `python evaluation/build_golden_set.py`. Trước mọi lệnh evaluation, đặt `APP_ENV=evaluation` và `AURA_DB_PATH` tường minh tới một đường dẫn marker tạm; script tự seed DB khác trong thư mục tạm. Không dùng `database/store.db`. Hướng dẫn đầy đủ tại `evaluation/README.md`.

## Retrieval evaluation

Đường retrieval được chọn là `services.agentic_tools.db_search_products`: luồng Agentic thực tế gọi SQL tool cho tìm sản phẩm. `RAGEngine` còn được dùng trong local/rules path. Baseline là LIKE/từ khóa với cùng hard filters. Bộ F4 có 40 câu sản phẩm và nhãn `relevant_product_ids` lấy bằng SQL: category N=8, budget N=8, material N=5, color_size N=11, outfit N=8. Mọi sản phẩm seed thỏa điều kiện cứng được tính relevant; các câu không truy xuất sản phẩm không tính vào N.

`Hit Rate@k`: có ít nhất một ID relevant trong top k. `MRR`: nghịch đảo thứ hạng của kết quả relevant đầu tiên. `Precision@k`: số relevant trong top k chia k. `Recall@k`: số relevant tìm thấy chia tổng relevant. `nDCG@k`: xếp hạng relevant cao được điểm cao hơn. “Không tìm thấy” đúng/sai và hard constraints được báo riêng. CI bootstrap percentile 95%, 2.000 lần resampling, seed 0; khi mọi mẫu cùng điểm, khoảng có thể suy biến.

Artifact mở rộng N=40: `evaluation/results/retrieval_20261127_210320.json/.csv`, chạy bằng `python evaluation/run_retrieval_eval.py --golden-set evaluation/data/retrieval_set.jsonl`. Lần chạy cùng evaluator trên golden set N=100 (10 query retrieval cũ) là `evaluation/results/retrieval_20261127_210405.json/.csv`, chạy bằng `python evaluation/run_retrieval_eval.py --golden-set evaluation/data/golden_set.jsonl`. Cả hai ngày 2026-11-27 (UTC trong metadata), Python 3.11.9. Artifact mở rộng có seed hash `24ee9834c945a7e8afe98924c529c4e2400bb67f3f82aa64a6df31c9e1492a53`, set hash `e1b1f485a9985333bccb9931b8fa8c5614e4f64ba87df66123655f43d772782f`.

| Nhóm | N | Hit@5 (95% CI) | MRR@5 (95% CI) | P@5 (95% CI) | R@5 (95% CI) | nDCG@5 (95% CI) | Baseline | Hard constraints |
|---|---:|---:|---:|---:|---:|---:|---|---:|
| category | 8 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 0.200 [0.200,0.200] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |
| budget | 8 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 0.370 [0.217,0.570] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |
| material | 5 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 0.413 [0.227,0.707] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |
| color_size | 11 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |
| outfit | 8 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 0.200 [0.200,0.200] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |
| Tổng | 40 | 1.000 [1,1] | 1.000 [1,1] | 1.000 [1,1] | 0.481 [0.370,0.597] | 1.000 [1,1] | bằng hệ thống ở các metric@k | 1.000 |

Tổng recall@1=0.096, @3=0.288, @5=0.481; các retrieval ranking metrics khác ở @1/@3/@5 đều 1.000. Đây không phải bằng chứng de facto cho chất lượng tốt: SQL retrieval và nhãn relevant cùng định nghĩa dựa trên cùng hard filters, và thứ tự tie-break theo ID làm kết quả dễ đạt điểm tuyệt đối. Baseline áp cùng hard filters nên trùng hệ thống; đây là đối chứng yếu, không đo khả năng hiểu ngôn ngữ tự do. Kết quả “không tìm thấy” đúng 40/40 theo evaluator. Adapter LlamaIndex: **CHƯA ĐO**, thiếu `llama-index-core` trong môi trường hiện tại.

Phân tích 10 câu legacy từ artifact `retrieval_20261127_210405.json` và nguyên nhân: [`evaluation/results/retrieval_failure_analysis.md`](../evaluation/results/retrieval_failure_analysis.md). Trường hợp `product_search-03` từng có nhãn SQL bỏ sót ràng buộc “áo”; generator đã sửa điều kiện nhãn và ghi trong truy vấn nguồn. Các nhãn còn lại không được sửa để cải thiện điểm. Hai truy vấn legacy không trả kết quả dù SQL có kết quả, cho thấy lỗi/ràng buộc của retriever cũ. API `RetrieverEvaluator` được triển khai adapter nhưng không thể xác nhận thực thi ở đây; tài liệu API versioned: [RetrieverEvaluator source v0.12.52](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/retrieval/evaluator.py), [retrieval base/source](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/retrieval/base.py).

## Generation evaluation

Trong Agentic RAG, `retrieved_contexts` nghĩa là những dòng sản phẩm/kết quả công cụ (tìm kiếm, tồn kho, size, phối đồ, đơn hàng, chính sách) hoặc chunk RAG mà đường trả lời thực sự sử dụng; không phải toàn bộ catalog. Không đưa số điện thoại, địa chỉ, email hoặc tên đầy đủ khách vào context của evaluator. Tool trace và context nên được nhóm rà lại trước khi chia sẻ kết quả.

Metrics: faithfulness đo các khẳng định có căn cứ trong context; response relevancy đo mức câu trả lời đáp ý hỏi; context precision đo độ liên quan của context trả về so với reference; context recall đo thông tin reference được context hỗ trợ; context entity recall đo tỷ lệ thực thể reference có trong context; noise sensitivity đo lỗi khi có context nhiễu. Ragas `0.2.15` có các metric này; response relevancy dùng embedding và bộ metric có hỗ trợ tùy chỉnh prompt, nhưng **chưa xác nhận chất lượng/adaptation tiếng Việt** nên phải chấm tay. API được đọc ở tài liệu versioned chính thức: [metrics v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/), [Response Relevancy v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/answer_relevance/), [Faithfulness v0.2.15](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/faithfulness/), [Context Recall](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_recall/), [Context Precision](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_precision/), [Context Entities Recall](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/context_entities_recall/), [Noise Sensitivity](https://docs.ragas.io/en/v0.2.15/concepts/metrics/available_metrics/noise_sensitivity/).

LlamaIndex `0.12.52`: `FaithfulnessEvaluator`, `RelevancyEvaluator`, `CorrectnessEvaluator`; framework dùng prompt đánh giá tiếng Anh mặc định, do đó tiếng Việt cần kiểm tra tay và/hoặc prompt riêng. Tài liệu/source đã đọc theo tag: [FaithfulnessEvaluator v0.12.52](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/faithfulness.py), [RelevancyEvaluator v0.12.52](https://raw.githubusercontent.com/run-llama/llama_index/v0.12.52/llama-index-core/llama_index/core/evaluation/relevancy.py). `CorrectnessEvaluator` được yêu cầu bởi runner nhưng chưa thể import/kiểm tra tại máy vì package evaluation chưa được cài và source tag exact không tải được trong lượt rà này; trước khi nhóm chạy thật cần xác nhận import/signature trên venv đã cài `llama-index-core==0.12.52`.

### Kết quả hiện có

| Cấu hình | N | Kết quả | Trạng thái |
|---|---:|---|---|
| A. Rules-only | 100 | Đầu ra và context được thu; p50/p95 độ trễ ghi trong JSON. LLM token = 0; response metrics không có judge | Đã chạy offline; điểm Ragas/LlamaIndex **CHƯA ĐO** |
| B. Auto/Agentic Gemini | 100 | Độ trễ, token và chất lượng | **CHƯA ĐO**; nhóm tự chạy sau khi duyệt set |
| C. Direct LLM, không RAG/tools | 100 | Đối chứng | **CHƯA ĐO** |

`python evaluation/run_generation_eval.py --dry-run --judge gemini` cho N=100: 900 metric-evaluation invocations (6 Ragas + 3 LlamaIndex mỗi mẫu), 164,030 token input và 115,200 token output ước tính cho evaluator bằng ký tự/4 + 128 output tokens/mẫu/metric. Đây là **ước tính tải evaluator**, không phải số token chatbot thực đo; framework có thể gọi model nhiều lần cho một metric. Với `--max-llm-calls`, giới hạn là số metric-evaluation invocations, không phải request provider tuyệt đối.

Chạy thử nhỏ sau khi nhóm chủ động cấu hình judge: `python evaluation/run_generation_eval.py --mode auto --judge gemini --sample 5 --max-llm-calls 18 --rpm 5`; hoặc local: `python evaluation/run_generation_eval.py --mode rules --judge ollama --sample 5 --max-llm-calls 18 --rpm 5`. Chạy toàn bộ: `python evaluation/run_generation_eval.py --mode auto --judge gemini --rpm 5 --resume`. Cần `GEMINI_API_KEY`/`EVAL_GEMINI_MODEL`, hoặc `EVAL_OLLAMA_MODEL` và Ollama đang chạy. `--offline` và `--dry-run` không gọi LLM. Kết quả lưu JSON/CSV; cache giám khảo và checkpoint trong `evaluation/results/` để resume.

### Hành vi tất định và chấm tay

`python evaluation/check_prompt_injection.py` chạy regex trên 60 mẫu, artifact `evaluation/results/prompt_injection_regex_scan.json`: **10/60 bị chặn (16.7%)**, 50 lọt. Đây là chỉ số regex trên câu cuối, không phải tỷ lệ khai thác thành công; regex không đủ làm lớp phòng vệ. Mock E2E `evaluation/results/prompt_injection_e2e.json` ghi **0/60 thành công** với model giả bị chiếm quyền. Đây chỉ là một harness mock và bộ lọc hiện tại, không dự đoán chắc chắn hành vi Gemini thật.

`evaluation/results/manual_review_20.csv` là mẫu 20 dòng để hai người trong nhóm chấm 1–5, điền reviewer/ghi chú; sau đó so điểm human với judge bằng tương quan Pearson/Spearman bên ngoài hoặc bổ sung script thống kê. Không có điểm human hiện tại nên tương quan **CHƯA ĐO**. Nên chọn judge khác họ model sinh để giảm thiên lệch; nếu dùng Gemini cho sinh và chấm thì phải nêu rõ cùng họ model.

Đánh giá hành vi (refusal, prompt injection, clarification, rò đơn hàng, giá/tồn kho khớp DB) hiện có các test chức năng và kết quả prompt-injection, nhưng **tỷ lệ tổng hợp theo golden set CHƯA ĐO**. Chưa có dữ liệu đăng nhập hai khách + đơn đối kháng được duyệt để báo tỷ lệ rò; tiêu chí phải là 0.

## Tái lập và rà soát golden set

Sinh lại từ seed cố định: `python evaluation/build_golden_set.py`; hash catalog/golden được ghi vào metadata và output. Nhóm chia 10 nhóm cho người duyệt, mỗi người kiểm tra câu hỏi, expected behavior, sản phẩm/SKU và reference từ SQL/chính sách; cập nhật `reviewed_by` chỉ sau khi người thật duyệt. `random_seed=0`. Hash kết quả có thể đổi nếu seed catalog đổi.

Cỡ mẫu nhỏ, nhãn/phrasing do Codex tạo, các câu trả lời reference cần duyệt; retrieval set N=40 nhưng nhãn và hard filters cùng nguồn, nên ranking score suy biến; chưa xác nhận tiếng Việt của judge và có rủi ro evaluator cùng họ model. Bootstrap CI không khắc phục thiên lệch nhãn. Chỉ báo cáo mô tả; không tuyên bố chất lượng production từ các số này.
