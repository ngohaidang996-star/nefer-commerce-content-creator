# KNOWN LIMITATIONS – NEFER AI CONTENT STUDIO

1. **External AI Provider API Keys (`liveProvidersCount = 0`):**
   - AI Collaboration Hub (`127.0.0.1:3456`) hoạt động bình thường nhưng hiện chưa cấu hình API key ngoài (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`), nên phần cộng tác Hub chạy ở chế độ `demo_sandbox` và nội dung chính do NEFER Deterministic + Rule/Template Core sinh ra.
2. **Visual Image Generation (`brief_only` mode):**
   - Khi chưa có API tạo ảnh ngoài (`GEMINI_API_KEY` / `OPENAI_API_KEY`), Visual Designer tạo creative brief, image prompt và khung wireframe PNG minh họa (gắn nhãn rõ `BRIEF_ONLY`), chưa tạo ảnh chụp sản phẩm thực tế bằng generative model.
3. **Knowledge Retrieval Method:**
   - `retrieve_knowledge_for_agent()` hiện dùng lọc trạng thái `verified`/`applied` kết hợp khớp từ khóa (keyword overlap) và `relevance_score` trên SQLite, chưa dùng vector embedding semantic search.
4. **Dữ liệu sàn mô phỏng:**
   - Catalog sản phẩm (`O1`, `O2`, `O3`, `O7`, `O9`) là dữ liệu mô phỏng nội bộ (`simulated_data`), chưa nối trực tiếp vào database đơn hàng thời gian thực của 9 agent còn lại trong Nefer Director.
5. **Local `Pillow` version vs CI:**
   - CI sử dụng `Pillow>=13.0.0` (sạch CVE theo `pip-audit`); môi trường Python hệ thống trên máy dev đang cài `Pillow 12.2.0` (tương thích API, khuyến nghị chạy trong `.venv` nếu muốn đồng bộ `13.0.0`).
