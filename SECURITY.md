# Security Policy

## Nguyên tắc bảo mật bắt buộc
1. **Zero Hardcoded Secrets:** Tuyệt đối không commit API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`), token Bridge, hoặc thông tin đăng nhập vào repository.
2. **Environment Variables:** Sử dụng `.env` (đã nằm trong `.gitignore`) và cấu hình mẫu tại `.env.example`.
3. **Localhost Bridge Boundary:** Kết nối AI Collaboration Hub chỉ thực hiện qua `127.0.0.1` / `localhost` với token nội bộ và cơ chế lọc secret.
4. **Data Privacy & Grounding:** Không gửi dữ liệu khách hàng thật hoặc thông tin riêng tư ra ngoài; tách biệt rõ dữ liệu mô phỏng và dữ liệu xác thực.

## Báo cáo lỗ hổng bảo mật
Nếu phát hiện lỗ hổng bảo mật hoặc lộ thông tin nhạy cảm, **không mở Issue công khai**. Vui lòng báo trực tiếp cho Main Owner (`ngohaidang996-star` / `ngohaidang996@gmail.com`) để xử lý và thu hồi thông tin ngay lập tức.
