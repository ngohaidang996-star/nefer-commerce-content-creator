# Hướng dẫn đóng góp (Contributing Guide)

Cảm ơn bạn đã tham gia phát triển **NEFER AI CONTENT STUDIO** (`nefer-commerce-content-creator`).

## 1. Quyền quản lý & Nguyên tắc cốt lõi
- **Main Owner & Final Approver:** `@ngohaidang996-star`.
- Không push trực tiếp vào nhánh `main`.
- Không tự ý merge Pull Request.
- Không lưu API key, token, thông tin đăng nhập hoặc dữ liệu khách hàng thật vào repository.
- Không xóa, ghi đè hoặc sao chép trùng lặp AI Collaboration Hub / Bridge / Skills hệ thống.

## 2. Quy trình làm việc theo nhánh
1. Clone repository về máy:
   ```bash
   git clone https://github.com/ngohaidang996-star/nefer-commerce-content-creator.git
   cd nefer-commerce-content-creator
   ```
2. Tạo nhánh mới từ `develop`:
   ```bash
   git checkout develop
   git pull origin develop
   git checkout -b feature/<ten-chuc-nang>
   ```
   Quy ước đặt tên nhánh:
   - `feature/*`: phát triển tính năng (vd: `feature/content-copywriter`, `feature/brand-guardian`)
   - `fix/*`: sửa lỗi (vd: `fix/product-claim-validation`)
   - `docs/*`: cập nhật tài liệu (vd: `docs/agent-architecture`)
3. Phát triển và chạy test đầy đủ trước khi commit:
   ```bash
   python3 -m unittest discover -s tests -p "test_*.py" -v
   ```
4. Commit theo chuẩn rõ ràng và push lên nhánh của bạn:
   ```bash
   git push -u origin feature/<ten-chuc-nang>
   ```
5. Tạo Pull Request vào nhánh đích (`develop` hoặc `main` theo phân công), điền đầy đủ `.github/PULL_REQUEST_TEMPLATE.md`.
6. Chờ CI pass và Main Owner review/approve.

## 3. Tiêu chuẩn Code & Kiểm thử
- Mọi thay đổi logic nghiệp vụ phải kèm unit/integration test tương ứng.
- Bảo đảm 0 tuyên bố bịa đặt, 0 sai giá/phí giao, 0 lời mời mua khi hết hàng (`stock == 0`).
- Mọi PR sửa đổi `agents/`, `sub_agents/`, `shared/schemas/`, `integrations/`, `services/compliance/` đều bắt buộc review từ `CODEOWNERS` (`@ngohaidang996-star`).
