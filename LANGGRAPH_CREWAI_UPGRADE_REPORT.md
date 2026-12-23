# Báo cáo nâng cấp LangGraph + CrewAI + Chroma RAG + HITL

- **Nhánh Git:** `feature/langgraph-crewai-upgrade` (tách từ `feature/content-creator-studio` tại commit `5d174ff`)
- **Môi trường:** Python `3.12.5` (`.venv`), Apple Silicon macOS
- **Dependencies đã ghim (`requirements.txt`):** `Flask==3.1.3`, `python-docx==1.2.0`, `pillow==13.0.0`, `langgraph==1.3.5`, `langgraph-checkpoint-sqlite==3.2.0`, `langchain-core==1.9.5`, `pydantic==2.14.4`, `python-dotenv==1.2.4`, `crewai==0.203.2`, `chromadb==1.1.1`, `langfuse==5.3.0`

## Bảng so sánh Trước và Sau (cùng máy, chế độ offline fallback)

| Chỉ số | Trước nâng cấp (`langgraph_baseline.json`) | Sau nâng cấp (`langgraph_upgraded.json`) |
|---|---:|---:|
| Tỷ lệ đạt bộ 15 test (5 dễ, 5 phức tạp, 3 thiếu/lỗi, 2 injection) | **12/15 (80.0%)** | **15/15 core + 3/3 mở rộng (18/18 = 100.0%)** |
| Thời gian chạy | `313.72 ms` (15 test) | `304.0 ms` (18 test) |
| Tổng token | `0` (chưa cấu hình API key cloud LLM) | `0` (chưa cấu hình API key cloud LLM) |
| Bộ nhớ đa lượt (`SqliteSaver` + `thread_id`) | Không (`complex_05` FAIL) | Có (`complex_05` PASS) |
| Ràng buộc "đúng một câu" (`easy_05`) | FAIL (2 câu / tách nhầm dấu `.` trong `320.000đ`) | PASS (đã sửa regex `_sentence_count` + `single_sentence`) |
| Vector RAG có nguồn + lọc injection | Không | Có (Chroma local, embedding hashing offline) |
| CrewAI 3 vai tuần tự (Pydantic, `memory=False`) | Không | Có (chỉ kích hoạt cho nhánh `complex`) |
| HITL `interrupt()` + `Command(resume=...)` | Không | Có (từ chối → không thay đổi dữ liệu) |
| Toàn bộ regression test cũ (`integration` + `evaluation` + `regression` + `unit`) | `36/36 PASS` | `36/36 PASS` (tổng cộng **54/54 PASS**) |

## Ghi chú trung thực về chi phí / LLM live
- Hiện tại các API key cloud (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) và Langfuse (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`) chưa được cấu hình trong `.env`.
- Do đó, CrewAI chạy nhánh `offline_structured_fallback` (vẫn qua đủ 3 vai tuần tự và xuất đúng `CrewOutputSchema`) và token cloud bằng `0`. Khi bạn điền API key vào `.env`, hệ thống tự chuyển sang `crewai_live` và gửi trace lên Langfuse.
- Lưu ý Apple Silicon: `crewai==1.15.54` lỗi biên dịch C++ (`google-re2`), nên đã ghim bản wheel ổn định `crewai==0.203.2`. Chroma dùng hàm embedding hashing cục bộ (`EMBED_DIM=128`) để tránh lỗi `tokenizers==1.0.0` thiếu `enable_truncation` và giữ 100% dữ liệu offline.
