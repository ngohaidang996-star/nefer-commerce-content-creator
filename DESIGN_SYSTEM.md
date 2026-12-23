# DESIGN SYSTEM – NEFER AI CONTENT STUDIO

**Phong cách:** Premium AI SaaS + Modern Creative Intelligence Platform + Enterprise Dashboard (lấy chuẩn mực độ tinh gọn từ Linear, phân cấp dữ liệu từ Stripe, tính trực quan sáng tạo từ Figma và trích dẫn nguồn rõ ràng từ Perplexity).

---

## 1. Color Tokens (Light Mode & Dark Mode)

| Token | Light Mode | Dark Mode | Mục đích |
| :--- | :--- | :--- | :--- |
| `--bg-canvas` | `#F7F8FA` | `#0B0E14` | Nền tổng thể không gian làm việc |
| `--bg-surface` | `#FFFFFF` | `#121722` | Nền card, panel chính |
| `--bg-surface-subtle` | `#F1F4F9` | `#181F2E` | Nền khu vực phụ, input readonly, code chip |
| `--bg-sidebar` | `#0F141F` | `#080B10` | Thanh điều hướng trái |
| `--text-primary` | `#0F172A` | `#F1F5F9` | Tiêu đề, nội dung chính |
| `--text-secondary` | `#475569` | `#94A3B8` | Nhãn phụ, mô tả |
| `--text-muted` | `#64748B` | `#64748B` | Metadata, timestamp |
| `--border-subtle` | `#E2E8F0` | `#232C3F` | Đường viền card, bảng, divider |
| `--border-strong` | `#CBD5E1` | `#334155` | Viền input, focus fallback |
| `--brand-primary` | `#2563EB` | `#3B82F6` | Hành động chính, active nav, focus ring |
| `--brand-primary-soft` | `#EFF6FF` | `rgba(59,130,246,0.14)` | Nền badge thông tin, highlight |
| `--accent-indigo` | `#4F46E5` | `#6366F1` | Điểm nhấn AI Intelligence / Pipeline |
| `--status-ok` | `#059669` / `#ECFDF5` | `#34D399` / `rgba(16,185,129,0.14)` | Verified, Pass, Online |
| `--status-warn` | `#D97706` / `#FFFBEB` | `#FBBF24` / `rgba(245,158,11,0.14)` | Demo Sandbox, Needs Data, Pending |
| `--status-danger` | `#DC2626` / `#FEF2F2` | `#F87171` / `rgba(239,68,68,0.14)` | Blocked, Stock=0, Error |

---

## 2. Typography Scale & Spacing

- **Font Sans:** `-apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif`
- **Font Mono:** `ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, monospace`
- **Scale:**
  - `display`: `24px / 700 / -0.02em`
  - `h1` (Page Title): `20px / 650 / -0.015em`
  - `h2` (Panel Title): `15.5px / 600`
  - `h3` (Section): `14px / 600`
  - `body`: `13.5px / 400 / 1.55`
  - `caption`: `12px / 500`
  - `metric`: `26px / 700` với `font-variant-numeric: tabular-nums`
- **Spacing Scale (4px base):** `4, 8, 12, 16, 20, 24, 32px`
- **Radius:** `sm: 6px`, `md: 8px`, `lg: 12px`, `xl: 14px`, `pill: 999px`
- **Shadows:** `shadow-xs: 0 1px 2px rgba(15,23,42,0.04)`, `shadow-sm: 0 4px 12px rgba(15,23,42,0.06)`, `shadow-modal: 0 20px 40px rgba(2,6,23,0.22)`

---

## 3. Thư viện UI Components dùng chung

Mọi màn hình sử dụng chung các helper render từ `apps/web/components.js`:
- `NeferUI.icon(name)` (hệ thống SVG icon sắc nét 16–20px, đồng nhất stroke `1.75`)
- `NeferUI.badge(text, variant)` (`ok`, `warn`, `danger`, `info`, `neutral`)
- `NeferUI.emptyState(title, desc, actionLabel, onClick)`
- `NeferUI.skeletonCards(count)` (loading skeleton thực khi fetch API)
- `NeferUI.dataTable(columns, rows)` (bảng có `table-scroll` tránh overflow ngang)
- `NeferUI.modal(title, bodyHtml)` / Drawer chi tiết Agent, Skill, Knowledge & Trace
- `NeferUI.toast(message, type)` & Focus-visible accessibility ring (`2px solid var(--brand-primary)`).
