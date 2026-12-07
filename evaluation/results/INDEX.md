# Chỉ mục kết quả đánh giá

| Mục báo cáo | Artifact chính | Phạm vi |
|---|---|---|
| J1 · Held-out | `heldout/heldout_*.json` và `.csv` | CHƯA ĐO. Chờ file do nhóm cung cấp. Thư mục kết quả riêng được Git bỏ qua. |
| J2 · Ba lớp retrieval | [JSON](retrieval_v4_20261128_104007_840467.json) · [CSV](retrieval_v4_20261128_104007_840467.csv) | 182 mẫu phát triển, gồm 40 câu mới. |
| M3 · Parser trước/sau | [Trước JSON](retrieval_v4_20261128_160014_075989.json) · [CSV](retrieval_v4_20261128_160014_075989.csv) · [Sau JSON](retrieval_v4_20261128_160328_514205.json) · [CSV](retrieval_v4_20261128_160328_514205.csv) | Cùng 182 mẫu v4 và catalog seed. |
| J3 · Injection mock | [JSON](injection_20261128_104052.json) · [CSV](injection_20261128_104052.csv) | 130 lượt mock, phân nhóm trước khi diễn giải. |
| Generation rules offline | [JSON](generation_20261127_205837.json) · [CSV](generation_20261127_205837.csv) | Lần gần nhất đủ 100 mẫu. Điểm giám khảo CHƯA ĐO. |
| Mô hình chi phí | [JSON](cost_20261127_193457.json) · [CSV](cost_20261127_193457.csv) | Ước tính lịch sử theo đầu vào của lần chạy. |
| Biểu mẫu chấm tay | [CSV](manual_review_20.csv) | Chờ người trong nhóm chấm. |

`archive/` giữ nguyên tên và nội dung của các file đã chuyển. Các mốc lịch sử H/I gồm `retrieval_v2_20261128_014211`, `retrieval_v3_20261128_101048`, `injection_20261128_014218` và `injection_20261128_101259`. Git bỏ qua thư mục này. Các đường dẫn cũ của file từng được theo dõi sẽ hiện `D` trong working tree vì file đã chuyển vào archive. Checkpoint hiện dùng nằm ngoài archive để lệnh resume tiếp tục hoạt động.

Chi tiết phương pháp và giới hạn nằm trong [EVALUATION.md](../../docs/EVALUATION.md).
