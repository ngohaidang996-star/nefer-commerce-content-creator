# API DOCUMENTATION

Base URL mặc định: `http://127.0.0.1:8000`

| Method | Endpoint | Mô tả |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Kiểm tra trạng thái API, `antigravity-hub-bridge` và `global-ai-intelligence`. |
| `GET` | `/api/catalog` | Lấy danh mục mô phỏng (`O1`, `O2`, `O3`, `O7`, `O9`), ngành hàng, nền tảng & Demo presets. |
| `GET` / `POST` | `/api/brands` | Liệt kê hoặc tạo/cập nhật Brand DNA Memory. |
| `GET` | `/api/skills` | Kiểm kê danh sách skills hiện có trên máy và domain mapping. |
| `GET` | `/api/hub/status` | Kiểm tra chi tiết health, providers và 10 agents của Hub Bridge. |
| `POST` | `/api/products/validate` | Kiểm tra dữ liệu sản phẩm và tính tổng tiền tất định `item_vnd + shipping_vnd`. |
| `POST` | `/api/products/upload` | Upload file `.json`, `.csv`, `.docx` để chuẩn hóa thành bản ghi sản phẩm. |
| `POST` | `/api/content/generate` | Chạy `NEFER CONTENT INTELLIGENCE` + trả kèm Single-Prompt baseline để đối chiếu. |
| `POST` | `/api/content/compare-brands` | Chạy cùng sản phẩm với 2 Brand DNA khác nhau (DEMO 2). |
| `GET` | `/api/history` | Lấy lịch sử các phiên chạy trong session hiện tại. |
| `POST` | `/api/export/{docx,pdf,csv,json}` | Xuất kết quả sang file DOCX, PDF, CSV hoặc JSON. |
