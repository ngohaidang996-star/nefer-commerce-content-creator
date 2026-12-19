## 1. Thông tin chung
- **Tên chức năng:** 
- **Thành viên phụ trách:** @
- **Nhánh nguồn -> Nhánh đích:** `feature/...` -> `develop` (hoặc `main`)

## 2. Mục tiêu
<!-- Mô tả ngắn gọn vấn đề cần giải quyết và giá trị mang lại -->

## 3. Những file đã thay đổi
- 

## 4. Cách triển khai
<!-- Tóm tắt kiến trúc, luồng xử lý, quy tắc nghiệp vụ đã áp dụng -->

## 5. Cách kiểm thử
<!-- Lệnh chạy test hoặc các bước kiểm tra thủ công -->
```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

## 6. Kết quả kiểm thử
<!-- Dán kết quả chạy test thực tế (CC1-CC6, unit, integration) -->

## 7. Ảnh hoặc video demo (nếu có giao diện)
<!-- Kéo thả ảnh chụp màn hình / link video demo -->

## 8. Những thành phần bị ảnh hưởng
- [ ] Agent Core / Orchestrator
- [ ] Sub-agents
- [ ] Shared Data Contract / Schema
- [ ] AI Collaboration Hub Integration
- [ ] Frontend Studio UI
- [ ] Tài liệu / CI

## 9. Dependencies mới
<!-- Liệt kê thư viện mới thêm vào requirements.txt / package.json, hoặc ghi "Không có" -->

## 10. Rủi ro và giới hạn
<!-- Nêu rõ các edge-case, giới hạn demo/live hoặc rủi ro có thể phát sinh -->

## 11. Cách rollback
<!-- Nêu rõ cách hoàn tác nhanh nếu PR gây lỗi sau khi merge -->

---
### Xác nhận bắt buộc trước khi gửi Review
- [ ] Không chứa API key, token hoặc dữ liệu nhạy cảm.
- [ ] Không xóa/ghi đè Skills hoặc tạo trùng Hub/Bridge.
- [ ] Toàn bộ test bắt buộc đều PASS sau lần sửa cuối cùng.
