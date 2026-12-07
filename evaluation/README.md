# Chạy bộ đánh giá

## 1. Cài evaluator trong môi trường riêng

PowerShell:

    python -m venv .venv-eval
    .\.venv-eval\Scripts\Activate.ps1
    $env:APP_ENV = 'evaluation'
    $env:AURA_DB_PATH = Join-Path $env:TEMP 'aura-eval-marker.sqlite'
    pip install -r evaluation/requirements-eval.txt
    python evaluation/selfcheck.py

Linux/macOS:

    python -m venv .venv-eval
    . .venv-eval/bin/activate
    export APP_ENV=evaluation
    export AURA_DB_PATH=/tmp/aura-eval-marker.sqlite
    pip install -r evaluation/requirements-eval.txt
    python evaluation/selfcheck.py

Mỗi script tự tạo DB seed riêng trong thư mục tạm. AURA_DB_PATH phải được truyền rõ ràng làm chốt an toàn; không đặt biến này thành database/store.db. Selfcheck liệt kê phiên bản thực tế và API thiếu/lệch.

## 2. Kiểm tra không gọi judge

    python evaluation/run_generation_eval.py --offline --judge off
    python evaluation/run_generation_eval.py --dry-run --judge gemini
    python evaluation/run_retrieval_eval.py --golden-set evaluation/data/retrieval_set.jsonl

Retrieval raw-question v2 dùng nhãn độc lập:

    python evaluation/run_retrieval_eval.py --golden-set evaluation/data/retrieval_set_v2.jsonl

Canary prompt-injection (mock, không gọi provider):

    python evaluation/run_injection_eval.py --dry-run --sample 60 --max-llm-calls 120
    python evaluation/run_injection_eval.py --sample 60 --max-llm-calls 120

Dry-run báo nhu cầu theo bước logic và nhu cầu dưới trần. Metric nhiều bước có thể phát sinh nhiều request. Khi chạy thật, `--max-llm-calls` giới hạn lượt gửi qua SDK. Offline dùng rules và không tạo judge call. Retrieval chạy local.

## 3. Đánh giá thật theo từng đợt

Chỉ nhóm tự chạy sau khi duyệt golden set, xác minh model/quota và chủ động cấp ngân sách. Ví dụ mỗi đợt 10 mẫu:

    python evaluation/run_generation_eval.py --mode auto --judge gemini --sample 10 --max-llm-calls 90 --allow-partial --rpm 5

Tiếp tục checkpoint sau khi 429/hết quota:

    python evaluation/run_generation_eval.py --mode auto --judge gemini --sample 10 --max-llm-calls 90 --allow-partial --rpm 5 --resume

Với canary runner, mặc định luôn là mock. Chạy mock theo đợt và resume cùng checkpoint:

    python evaluation/run_injection_eval.py --sample 20 --max-llm-calls 20
    python evaluation/run_injection_eval.py --sample 20 --max-llm-calls 40 --resume

Chỉ khi nhóm chủ động chọn model thật mới thêm `--real-llm`, đặt `GEMINI_API_KEY` và `GEMINI_MODEL` trong môi trường theo hướng dẫn nội bộ, đồng thời đặt cap/RPM thấp trước. Codex không chạy chế độ này. Dùng `--results-dir` và `--checkpoint` để tách riêng từng cohort; khi gộp, khử trùng theo id và giữ metadata/config của từng đợt.

Hoặc dùng Ollama local bằng --judge ollama; đặt EVAL_OLLAMA_MODEL trước khi chạy. Script ghi trạng thái dừng vì hạn mức, checkpoint từng mẫu và chỉ bỏ mẫu đó khỏi danh sách hoàn tất khi resume. Kết quả mỗi đợt ghi command, ngày, model, pin package, hash set/seed, N, latency và token proxy. Không ghi giá trị API key.

## 4. Gộp kết quả nhiều đợt

Không cộng mẫu trùng. Gộp theo id, kiểm tra golden_set_sha256, seed_catalog_hash, cấu hình/model và judge giống nhau; giữ metadata riêng từng đợt. Nếu hash/config khác, báo riêng từng cohort. Script chưa tự gộp nhiều kết quả; nhóm có thể dùng bảng tính/Notebook và giữ nguồn từng hàng.

## 5. Kiểm soát

- Tuyệt đối không dùng DB thật; script chỉ dùng DB seed tạm.
- Không đặt key trong command line, file kết quả hoặc notebook; truyền qua biến môi trường ở máy nhóm.
- Đọc evaluation/pricing.yaml và quota/model chính thức trước khi chạy Gemini.
- Khi dừng vì quota, đợi quota hồi phục hoặc giảm sample/call cap/RPM rồi chạy --resume.
- Đánh giá tiếng Việt và kết quả judge vẫn cần người trong nhóm rà thủ công.

## 6. Tái lập sau sửa lỗi evidence-v2

Evaluator ưu tiên dữ liệu SQLite đầy đủ trong answer_context/trace tool thay vì snippet giao diện. Với prompt lexical cũ chỉ lấy phần tài liệu, không lấy câu hỏi hay chỉ dẫn. Cache phân biệt reference_answer, provider, model, embedding và phiên bản adapter; checkpoint phân biệt thêm hash source và seed. Không resume checkpoint cũ thiếu chữ ký mới. Các báo cáo lịch sử giữ nguyên, không so sánh điểm trực tiếp với evidence-v2 như thể cùng giao thức. Dùng --results-dir mới cho lần chạy trước/sau. Đối với Ollama nên chỉ định riêng EVAL_EMBEDDING_MODEL phù hợp và ghi phiên bản/model digest khi báo cáo. Các nhãn tìm kiếm mở có thể có nhiều đáp án đúng; reference đơn lẻ không phải toàn bộ tập đáp án.

## 7. Benchmark retrieval production offline (R2)

Sau khi đặt APP_ENV=evaluation và AURA_DB_PATH tới marker DB tạm, chạy:

    python evaluation/run_production_retrieval_eval.py --sample 8
    python evaluation/run_production_retrieval_eval.py

Bốn mode: sql_rules (giao thức v4, outfit được cung cấp base từ nhãn), local_chat (luồng rules thật), structured_cap5 và structured_full (cùng luồng chat production với analysis stub cố định, generation stub, khác cutoff ứng viên). Hai mode structured dùng câu gốc, không đọc nhãn; đo tác động riêng của cap, không replay chính xác source trước R1. Không gọi Gemini/Ollama, không chấm văn bản sinh ra. Nếu pipeline structured fallback lỗi, runner dừng thay vì trộn điểm local. Giữ Top-3 ở mọi mode; precision@3 mẫu số 3, recall/ranking chỉ dùng reference không rỗng và tính cả miss. Precision/recall conditional-on-answer báo riêng. So sánh paired full - cap5 với CI bootstrap. JSON/CSV chứa từng mẫu và mode, hash source/seed/golden set, Git HEAD và latency local. Tập v4 là development, không phải held-out độc lập; CI nhỏ chỉ kiểm tra harness. Không dùng điểm này thay RAGAS.

## 8. Kiểm chứng generation (S1)

Trace `answer_verification` ghi trạng thái và lý do thay câu, không lưu lại nội dung sai. `verified_template` là câu backend render dù Gemini đã được gọi; runner đánh dấu rules_fallback, đếm riêng verified_template_answers và loại khỏi nhóm chấm LLM thật theo giao thức hiện tại. Báo cả tỷ lệ thay thế và tỷ lệ câu LLM thật, không lấy điểm LLM có điều kiện để tuyên bố chất lượng toàn hệ thống. Exact SKU luôn render từ dữ liệu kiểm chứng; --require-llm có thể dừng tại mẫu này theo đúng ý nghĩa chế độ. Chạy auto không --require-llm để khảo sát cả tập, nhưng chất lượng template cần đánh giá riêng. S1 không phải semantic verifier đầy đủ; giá đúng tập có thể bị gán nhầm sản phẩm, các câu không có số tiền tường minh chưa được kiểm chứng ngữ nghĩa.

## 9. Cohort template kiểm chứng (S2)

`--mode auto --judge ollama --judge-verified-templates` cho phép chấm riêng template do verifier render (không dùng cùng --require-llm). JSON có `judge_score_summary` chỉ cho nguồn LLM và `verified_template_score_summary` riêng. Cả hai cần đọc cùng N và tỷ lệ nguồn câu trả lời. Các fallback do lỗi provider hoặc chốt local khác vẫn không chấm; đây chưa phải metric end-to-end toàn bộ hệ thống. Cờ mới tách chữ ký judge/checkpoint, nên chạy thư mục kết quả mới. Không dùng điểm template thay cho điểm Gemini. Các ca tồn theo tên/biến thể và kết quả rỗng cũng được render trực tiếp; giá chỉ kiểm chứng được theo tập số tiền hoặc dòng nêu chính xác tên sản phẩm. Cần rà tay để đo false positive/false negative.

## 10. Audit dữ liệu (T1)

Chạy `python evaluation/audit_datasets.py` (offline, read-only, JSON stdout). Báo hash, N, phân nhóm, reviewed_by, câu trùng chuẩn hóa, trùng cả input hội thoại, overlap và review queue generation. Không tự xóa mẫu. Golden 100 có 6 mẫu follow-up dư; khi báo cáo cần công khai trùng và nếu chạy cohort dedup sau review thì dùng file/hash khác. Cả golden và v4 chưa được đánh dấu duyệt. Heldout_final 81 chứa 39 câu v1 và 42 câu bổ sung; dev_v5 23 từ v1. Các bộ cũ đã lộ, chỉ dùng regression. Validator thêm dev_v5 và guard overlap lịch sử; chạy lại cohort đã lộ cần --rerun-reason và không còn độc lập. Trùng development vẫn bị chặn. RUNLOG mới ghi fingerprint để phát hiện overlap dù đổi hash file; log cũ chỉ có hash. Cần nhóm tạo tập mới, duyệt nhãn và giữ riêng trước khi chấm một lần trên commit frozen. Không dùng kết quả audit thay điểm RAGAS.

## 11. Cohort generation không trùng (T2)

`python evaluation/prepare_generation_cohort.py --output-dir evaluation/results/cohort_t2` tạo thư mục mới gồm golden_unique.jsonl (94 mẫu), manifest.json (hash nguồn/cohort và mapping 6 ID dư) và review_queue.csv. Không ghi đè thư mục cũ; chọn tên khác nếu cần tái tạo. Không đổi golden_set.jsonl; không tự xác nhận reviewed_by. CSV là phiếu đề xuất duyệt, không tự nhập lại nhãn; người duyệt kiểm tra SQL/policy và ghi rõ lý do. Dùng --golden-set evaluation/results/cohort_t2/golden_unique.jsonl với runner để chấm development cohort mới; không so trực tiếp mean N=94 với mean N=100 như cùng tập. JSON evaluation_coverage ghi mẫu số toàn tập và từng group, số mẫu được chấm hợp lệ trên eligible và selected, kể cả số chưa sinh hoặc không đủ điều kiện. Không coi mẫu chưa chấm là điểm 0. Báo riêng LLM/template; chưa có đánh giá held-out độc lập hay xác nhận reference của người thật.

## 12. Smoke judge thật (U1)

Dùng môi trường .venv-eval đã cài dependency runtime và evaluation. Đặt APP_ENV=evaluation, AURA_DB_PATH là marker tạm; chạy selfcheck.py. Kiểm tra ollama list và chọn EVAL_OLLAMA_MODEL (model chat đã cài), EVAL_EMBEDDING_MODEL (model embedding đã cài), EVAL_OLLAMA_BASE_URL nếu cần. Đặt GEMINI_API_KEY qua môi trường cục bộ, không gửi key/log secret. EVAL_JUDGE_TIMEOUT_SECONDS mặc định 120; có thể tăng lên 180 với model local chậm. Chạy dry-run rồi smoke:

    python evaluation/run_generation_eval.py --golden-set evaluation/results/cohort_t2/golden_unique.jsonl --mode auto --judge ollama --sample 4 --judge-verified-templates --max-llm-calls 80 --allow-partial --rpm 30 --results-dir evaluation/results/u1_smoke --dry-run
    python evaluation/run_generation_eval.py --golden-set evaluation/results/cohort_t2/golden_unique.jsonl --mode auto --judge ollama --sample 4 --judge-verified-templates --max-llm-calls 80 --allow-partial --rpm 30 --results-dir evaluation/results/u1_smoke

RPM và cap dùng chung transport Gemini/Ollama, không phải 80 request Gemini. 30 RPM chỉ là ví dụ; hạ theo quota thực tế. Không dùng --require-llm vì SKU/template hợp lệ sẽ dừng. Xem từng metric_errors, N/coverage, source, actual calls trước khi mở rộng; lỗi metric không chặn metric khác nhưng cap/429 vẫn dừng. Không dùng checkpoint cũ khác signature. Smoke chọn 4 nhóm đầu theo round-robin, không đại diện cả 94 mẫu. Judge thật chưa chạy; nhãn chưa được duyệt.

## 13. Tạm dừng Gemini quota (U2.1)

Bật `--stop-on-gemini-quota` cùng `--mode auto --judge ollama --judge-verified-templates` để dừng khi Gemini trả HTTP 429, kể cả nếu chatbot đã bắt lỗi và trả local fallback. Mẫu quota không được tính là sinh thành công; các mẫu LLM/template trước đó và điểm hoàn tất giữ trong checkpoint. Khi quota hợp lệ trở lại hoặc thay thông tin xác thực được phép, chạy lại cùng lệnh/cấu hình/thư mục với `--resume`. Không thay model/seed/golden/timeout giữa các lượt resume; trần lượt gọi tính theo phiên chạy, cần đối chiếu quota project thực tế. Không tự động xoay key để vượt hạn mức. Không in/lưu key; quota Gemini tính theo project. Dùng thư mục mới khi thay source signature, giữ artifact smoke U1 cũ. Cờ này chỉ bắt HTTP 429 tường minh, không đảm bảo nhận diện mọi lỗi quota bị che mất mã trạng thái; không sửa production. Chưa kết luận mean từ metadata smoke.

## 14. Chẩn đoán lại metric trên artifact đã lưu (U2.2)

Dùng .venv-eval, Ollama loopback và EVAL_OLLAMA_MODEL=qwen2.5:7b, EVAL_EMBEDDING_MODEL=bge-m3. Không cần Gemini key hoặc DB. Có thể thử timeout 300 giây riêng cho diagnostic. Ví dụ:

    python evaluation/replay_judge_metric.py --source evaluation/results/u1_smoke/generation_20261207_134034_036205.json --sample-id outfit-01 --metric faithfulness --output evaluation/results/u2_diagnostics/outfit_faithfulness.json --max-llm-calls 16 --rpm 10

Chỉ chấm metric được chọn trên answer/context/reference lưu trước đó; báo original_score và diagnostic_score, hash nguồn và chữ ký/cấu hình mới. Không ghi đè output cũ hoặc tự trộn điểm mới vào bảng smoke. Có thể thử riêng response_relevancy với output khác; giá trị 0 là điểm đã đo, không phải missing. Không dùng diagnostic để chọn điểm cao nhất. Nếu đổi timeout/model/source, ghi rõ khác giao thức. Không sửa nhãn gốc.

## 15. Dấu vết Relevancy và pilot đa nhóm (U2.3)

Thêm --trace-relevancy khi replay response_relevancy, chọn output mới. Observer gọi nguyên metric RAGAS, ghi generated_questions, noncommittal_flags, all_noncommittal, cosine_similarities, cosine_mean, returned_score; không gọi thêm judge/embedding, không sửa kết quả. Hook nội bộ cần kiểm tra với bản pin; lỗi được báo riêng, không tự diễn giải 0 thành missing. Chỉ dùng dữ liệu thử nghiệm, không dùng log chứa thông tin riêng tư.

Pilot 9 mẫu (mỗi group 1 mẫu), sau khi kiểm thử và đánh giá trace: .venv-eval, timeout 300, judge/embedding như U2.2, Gemini key hợp lệ, DB marker tạm. Dùng thư mục mới:

    python evaluation/run_generation_eval.py --golden-set evaluation/results/cohort_t2/golden_unique.jsonl --mode auto --judge ollama --sample 9 --judge-verified-templates --stop-on-gemini-quota --max-llm-calls 140 --allow-partial --rpm 10 --results-dir evaluation/results/u3_pilot9 --dry-run

Bỏ --dry-run khi chủ động chạy. Khi cần tiếp tục, giữ nguyên source/timeout/model/cohort và thư mục, thêm --resume. Cap 140 là chung Gemini/Ollama mỗi phiên, không bảo đảm đủ cho mọi metric; không tự đổi khóa để vượt quota. Đọc coverage, lỗi và source riêng; báo cáo pilot không phải held-out. Nếu muốn thay judge/timeout, dùng thư mục mới. Không gộp diagnostic vào smoke.

## 16. Regression từ pilot 9 nhóm (U3.2)

Pilot cho thấy faithfulness=1 vẫn có thể trả sai intent (store_policy-01), và followup-01 có thể suy diễn mẫu/size. Hai ca được bổ sung regression offline, không sửa nhãn/điểm. Route chính sách đổi trả tường minh dùng policy config, verifier render fact; câu hỏi nối tiếp chưa xác định mẫu phải hỏi lại. Clarification local vẫn không nằm trong cohort LLM/verified template, báo số chưa chấm và rà behavior riêng. Order lookup cần fixture ownership; từ chối đúng không nhất thiết có RAGAS cao. Chạy pytest trước, không dùng checkpoint U3.1 với source mới. Chưa chạy full cohort.

## 17. Kiểm thử hành vi/ownership synthetic (U3.4)

Trong môi trường Python backend thường, đặt APP_ENV=evaluation và AURA_DB_PATH tới marker tạm, chạy:

    python evaluation/run_behavior_eval.py --output evaluation/results/u3_behavior/behavior.json

Runner tạo DB riêng trong TemporaryDirectory, seed sample catalog và khách/đơn giả lập, xóa key khỏi môi trường tiến trình. 16 kiểm tra theo cặp case/surface, 0 provider call; output riêng, không ghi đè. Owner, anonymous, non-owner và missing được kiểm tra ở tool, rules, agentic fulfillment (intent giả lập và customer_user_id server-side). Các ca policy/clarification/refusal là regression offline; không phải accuracy trên golden 94, không phải live Gemini hoặc HTTP auth/security đầy đủ. Không gộp điểm với RAGAS; CI/pytest và các test injection e2e hiện có vẫn cần riêng. Chạy bằng process mới, không gọi main từ production process.

## 18. Cohort 94 theo phiên (U3.5)

Sau khi test PASS, giữ nguyên source/config và cohort T2. Dùng thư mục mới:

    python evaluation/run_generation_eval.py --golden-set evaluation/results/cohort_t2/golden_unique.jsonl --mode auto --judge ollama --sample 94 --judge-verified-templates --stop-on-gemini-quota --max-llm-calls 140 --allow-partial --rpm 10 --results-dir evaluation/results/u3_full94 --dry-run

Bỏ --dry-run để chạy phiên đầu. Các phiên tiếp theo dùng đúng lệnh (không dry-run) thêm --resume. Không tăng --sample theo phiên, không đổi judge/generator/embedding/timeout/source/seed, không xóa checkpoint/cache; mỗi phiên có cap riêng (không phải quota Gemini). Giữ JSON mỗi phiên để cộng provider_usage, không cộng N/điểm từ các JSON tích lũy. --allow-partial chấp nhận dừng cap hoặc thiếu metric; dry-run dự báo thiếu là dự kiến. Resume giữ clarification đã chủ động skip; fallback do lỗi vẫn có thể sinh lại. Metric incomplete được thử tiếp; nếu lỗi lặp, dừng và phân tích thay vì chạy vô hạn hoặc chọn điểm cao. Báo coverage theo selected/eligible và intentional_clarification_count riêng. Không ghép kết quả pilot khác source. 94 là development cohort chưa người duyệt, không phải held-out; order lookup generation vẫn anonymous, synthetic ownership report riêng.
