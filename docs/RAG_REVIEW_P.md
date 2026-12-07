# Rà soát RAG — evidence-v2

Mốc: 1d1d589. Báo cáo generation 20261128_162918_137893: 5/5 câu Gemini thật; faithfulness 0.25 (N=5), relevancy 0.9060 (N=3), context recall 0.3333 (N=3), LlamaIndex correctness 5 (N=3, thang 1–5). Hai lỗi judge: TimeoutError, OutputParserException. Không gộp các lần chạy trùng mẫu.

- SKU DEMO-AO-NAM-01-S bị báo không tìm thấy dù catalog seed có 13 chiếc. Ưu tiên lookup chính xác từ câu hỏi trước intent dự đoán; giữ ràng buộc size/màu và không trả thẻ thay thế.
- Câu phối đồ với Áo Sơ Mi Nam Oxford Đen có found=false vì phần tail có thể chứa chính tên mẫu gốc. Loại tên mẫu gốc khỏi yêu cầu món phối tại tool chung.
- RAGAS trước đây có thể chỉ thấy snippet đã cắt dù Gemini nhận verified_search đầy đủ. Dùng đúng dữ liệu kiểm chứng, loại câu hỏi/chỉ dẫn khỏi evidence legacy; bổ sung trace SKU/policy local. Không thay ground truth.
- Tách cache theo reference và cấu hình judge/embedding; checkpoint theo source/seed. Giữ nguyên artifact cũ. Không tính NaN, infinity hoặc boolean vào mean.
- Câu tìm áo cotton công sở có nhiều đáp án đúng nhưng golden reference chỉ nêu một SKU nam; không dùng riêng context recall với reference này để kết luận chất lượng chung.

Chưa chạy lại judge thật hoặc benchmark sau sửa. Cần chạy pytest, smoke và đánh giá lại cùng catalog; không dùng held-out cũ để khẳng định tính độc lập nếu đã tuning theo nó. Không thay đổi nhãn hay kết quả lịch sử.
