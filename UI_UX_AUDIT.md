# UI/UX AUDIT – NEFER AI CONTENT STUDIO (HIỆN TRẠNG TRƯỚC REDESIGN)

**Ngày kiểm tra:** 2026-12-20  
**Phạm vi kiểm tra:** [apps/web/index.html](file:///Users/dangngo/Documents/g8%20agent/apps/web/index.html), [apps/web/styles.css](file:///Users/dangngo/Documents/g8%20agent/apps/web/styles.css), [apps/web/app.js](file:///Users/dangngo/Documents/g8%20agent/apps/web/app.js), [apps/api/app.py](file:///Users/dangngo/Documents/g8%20agent/apps/api/app.py).

---

## 1. Đánh giá tổng quan 12 tiêu chí

| Tiêu chí | Điểm hiện tại | Đánh giá chi tiết | Mức độ |
| :--- | :---: | :--- | :--- |
| **1. Visual design** | 6.5/10 | Bố cục đơn giản, sạch sẽ nhưng vẫn mang cảm giác form quản trị cơ bản, chưa đạt độ tinh tế của nền tảng AI SaaS thương mại (thiếu theme tokens đa tầng, thiếu Light/Dark mode, thiếu hệ thống icon chuẩn). | High |
| **2. Information architecture** | 6.0/10 | 8 tab hiện tại tập trung vào luồng viết nội dung nhưng tách rời *Product Workspace*, *Campaign Studio*, *AI Content Studio* gây chuyển tab qua lại nhiều lần; chưa có các khu vực chuyên biệt: *AI Intelligence Center*, *Skills Library* (đầy đủ UI quản lý/đánh giá), *Knowledge Center*, *Workflow & Automation* và *Settings & Integrations*. | Critical |
| **3. User experience** | 6.5/10 | Chưa có hướng dẫn bước (stepper 1→10) xuyên suốt trong AI Content Studio; không có loading skeleton hay trạng thái đang thực thi rõ ràng khi gọi API; lịch sử mất khi khởi động lại server vì lưu trong RAM (`run_history = []`). | Critical |
| **4. Navigation** | 6.5/10 | Sidebar cố định ở desktop nhưng trên mobile (`<980px`) chuyển thành khối dọc chiếm toàn bộ đầu màn hình, chưa có drawer/collapsible menu hay phím tắt điều hướng. | High |
| **5. Typography** | 7.0/10 | Dùng font hệ thống dễ đọc nhưng chưa có typography scale chuẩn hóa (display, h1–h4, body, caption, tabular-nums cho KPI/metrics, mono cho JSON/trace). | Medium |
| **6. Color system** | 6.5/10 | Chỉ có Light theme cơ bản với biến CSS rải rác; chưa có semantic tokens đầy đủ cho Dark Mode, surface elevation (`surface-1/2/3`), border hierarchy và focus ring. | High |
| **7. Spacing & alignment** | 7.0/10 | Khoảng cách thẻ ổn nhưng ở viewport vừa (`~1100px`) bảng dễ chật hoặc tràn nút hành động topbar. | Medium |
| **8. Component consistency** | 6.0/10 | Chưa có thư viện component dùng chung (modal/drawer, tabs nội bộ, empty state chuẩn, skeleton loader, accessible form controls, filter bar); nhiều HTML render bằng string nội tuyến trong `app.js`. | High |
| **9. Responsive behavior** | 6.0/10 | Media query chỉ có 1 breakpoint `980px`; chưa tối ưu riêng cho tablet (`768px–1024px`) và mobile (`<640px`), bảng dữ liệu chưa có wrapper cuộn ngang an toàn. | High |
| **10. Accessibility (WCAG 2.2 AA)** | 5.5/10 | Thiếu `aria-current`, `aria-label`, `role="tablist"`/`tabpanel`, skip-to-content link, keyboard focus ring rõ ràng (`:focus-visible`), và một số badge trạng thái tương phản thấp ở nền nhạt. | High |
| **11. Loading performance** | 8.0/10 | Static bundle nhẹ, không phụ thuộc bundler nặng; tuy nhiên `app.js` một file lớn (~580 dòng) gây khó bảo trì khi mở rộng sang 8+ khu vực SaaS. | Medium |
| **12. Functional completeness** | 6.0/10 | Các tính năng lõi `CC1`–`CC6`, Brand DNA, Export DOCX/PDF/CSV/JSON, Hub Bridge đã chạy tốt, nhưng **thiếu hoàn toàn** giao diện và backend cho: AI Intelligence Center, Knowledge Base, Continuous Learning Pipeline, Research Scheduler, AI Recommendation Engine, Skills Library tương tác, Observability/Cost/Token logs, Settings & Integrations. | Critical |

---

## 2. Phân loại vấn đề cần xử lý

### Critical
1. **Thiếu 5 phân hệ SaaS cốt lõi trong UI & Backend:** *AI Intelligence Center*, *Skills Library (đầy đủ UI)*, *Knowledge Center*, *Workflow & Automation*, *Settings & Integrations*.
2. **Mất dữ liệu phiên khi restart server:** `run_history` chỉ nằm trong biến list bộ nhớ của `create_app()`. Cần SQLite persistence cho lịch sử chạy, traces, knowledge, recommendations và scheduler runs.
3. **Luồng Content Studio bị phân mảnh:** Người dùng phải nhảy qua lại giữa Product Workspace, Campaign Studio và Content Studio thay vì có workflow liền mạch + thanh tiến trình rõ ràng.

### High
1. **Thiếu Light / Dark Mode & Design System tokens chuẩn hóa.**
2. **Chưa có trang chi tiết từng Agent trong Agent Organization** (vai trò, model, skills, tools, trạng thái, hiệu suất, chi phí, prompt version).
3. **Responsive mobile/tablet chưa có mobile drawer navigation & table scroll container.**
4. **Thiếu Loading Skeleton, Empty State chuẩn, Error Feedback và Accessibility (`focus-visible`, ARIA).**

### Medium & Low
1. Tách `app.js` thành kiến trúc modular hoặc tách rõ Design System + State + Views.
2. Bổ sung `tabular-nums` cho mọi KPI, thời gian, chi phí, điểm số.
