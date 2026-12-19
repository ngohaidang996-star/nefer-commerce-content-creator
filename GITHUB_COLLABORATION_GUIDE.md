# GITHUB COLLABORATION GUIDE – NEFER COMMERCE CONTENT CREATOR

**Repository:** `nefer-commerce-content-creator`  
**Main Owner / Final Integration Approver:** Ngo Hai Dang (`ngohaidang996-star`)

---

## 1. Quyền quản lý & Vai trò

- **Main Owner (`ngohaidang996-star`):** Toàn quyền quản lý Repository, kiểm soát nhánh `main`, duyệt Pull Request (`CODEOWNERS`), cấu hình CI/CD và quyết định merge cuối cùng.
- **Thành viên cộng tác:** Chỉ được mời sau khi có danh sách và sự đồng ý của Main Owner. Không push trực tiếp vào `main`.

---

## 2. Chiến lược nhánh (Git Branch Strategy)

| Nhánh | Mục đích | Quy tắc bảo vệ |
| :--- | :--- | :--- |
| `main` | Phiên bản chính thức, ổn định | Chỉ nhận merge qua PR đã qua CI và được Main Owner phê duyệt. Cấm push trực tiếp, cấm force push, cấm xóa nhánh. |
| `develop` | Nhánh tích hợp tính năng đã duyệt sơ bộ | Nhận PR từ các nhánh `feature/*`, `fix/*`, `docs/*`. |
| `feature/*` | Phát triển tính năng mới | Ví dụ: `feature/content-copywriter`, `feature/visual-designer`, `feature/video-scriptwriter`, `feature/brand-guardian`. |
| `fix/*` | Sửa lỗi | Ví dụ: `fix/product-claim-validation`. |
| `docs/*` | Cập nhật tài liệu | Ví dụ: `docs/agent-architecture`. |

---

## 3. Quy trình cộng tác bắt buộc (11 bước)

1. Main Owner tạo Repository chính `nefer-commerce-content-creator`.
2. Main Owner gửi lời mời thành viên theo danh sách đã duyệt.
3. Thành viên clone Repository: `git clone https://github.com/ngohaidang996-star/nefer-commerce-content-creator.git`.
4. Thành viên tạo nhánh mới từ `develop`: `git checkout -b feature/<ten-tinh-nang>`.
5. Triển khai chức năng đúng phạm vi được giao (không sửa cấu hình Hub/Skills hệ thống, không chứa API key).
6. Commit theo chuẩn rõ ràng (ví dụ Conventional Commits: `feat(copywriter): add A/B hypothesis generator`).
7. Push nhánh cá nhân: `git push -u origin feature/<ten-tinh-nang>`.
8. Tạo Pull Request về nhánh đích (`develop` hoặc `main` theo hướng dẫn), điền đầy đủ `.github/PULL_REQUEST_TEMPLATE.md`.
9. Chờ GitHub Actions CI chạy tự động (syntax, lint, unit/integration tests, secret scan, dependency audit, build check).
10. Main Owner kiểm tra kiến trúc, code, bằng chứng test. Nếu chưa đạt, thành viên sửa và push bổ sung.
11. Chỉ khi CI xanh và Main Owner **Approve**, PR mới được merge. **Không tự động merge.**

---

## 4. Kiểm soát chất lượng tự động (GitHub Actions & CODEOWNERS)

- **CODEOWNERS:** Mọi thay đổi tại `agents/`, `sub_agents/`, `shared/schemas/`, `shared/prompts/`, `integrations/`, `services/compliance/`, `.github/` đều tự động yêu cầu review từ `@ngohaidang996-star`.
- **CI Workflows (`.github/workflows/ci.yml`):**
  - Kiểm tra cú pháp & lint Python (`compileall`, `flake8`/`ruff` nếu cấu hình).
  - Chạy toàn bộ `unit`, `integration`, `evaluation` (`CC1`–`CC6` + ca mở rộng) và `regression` tests.
  - Quét lộ secret / API Key trong mã nguồn.
  - Kiểm tra an toàn dependencies (`pip-audit` / `safety` hoặc kiểm tra manifest).
  - Kiểm tra khởi chạy API & build frontend.
