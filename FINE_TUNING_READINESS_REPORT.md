# FINE-TUNING READINESS REPORT

**Module đánh giá:** [services/llm/dataset_builder.py](file:///Users/dangngo/Documents/g8%20agent/services/llm/dataset_builder.py) (`GET /api/intelligence/finetuning-readiness`)

## 1. Phân biệt rõ các tầng năng lực
- **Foundation Model:** Bộ máy suy luận ngôn ngữ gốc (Gemini / Claude / OpenAI / DeepSeek / Ollama).
- **Prompt Engineering & Constraint Extraction:** Định hướng vai trò và ràng buộc từng tác vụ.
- **RAG & Knowledge Base:** Truy xuất dữ liệu sản phẩm, Git và tri thức thị trường theo từng ca — **không phải fine-tuning**.
- **Fine-Tuning:** Huấn luyện lại trọng số trên tập dữ liệu đã duyệt để ổn định giọng thương hiệu và định dạng.

## 2. Đánh giá khả thi hiện tại (4 Giai đoạn)
1. **Giai đoạn 1 (Foundation Model):** Đã xây dựng `ModelRouter` đầy đủ; hiện đang chờ cấu hình API key cloud hoặc Ollama cục bộ để chạy live inference ổn định.
2. **Giai đoạn 2 (RAG & Domain Knowledge):** Đã hoạt động với SQLite Knowledge Base 10 danh mục + Git sync + `DataReconciler`.
3. **Giai đoạn 3 (Dataset Construction):** Đã triển khai `evaluate_fine_tuning_readiness()` tự động gom mẫu từ `execution_traces` (lọc trùng SHA-256, tách mẫu đạt điểm >= 90 / feedback >= 4 và mẫu ranh giới/lỗi, chia `80/10/10`).
4. **Giai đoạn 4 (Kết luận Fine-tuning):** **Chưa thực hiện fine-tuning và chưa cần fine-tune ở thời điểm hiện tại**, vì số lượng mẫu chất lượng cao đã duyệt còn dưới ngưỡng tối thiểu (`200` mẫu đa dạng) và các yêu cầu nghiệp vụ hiện tại được giải quyết chính xác hơn thông qua Foundation Model + RAG + Deterministic Business Rules.
