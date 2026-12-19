# DEPLOYMENT GUIDE

1. Cài Python 3.12+ và dependencies: `pip install -r requirements.txt`
2. Sao chép `.env.example` sang `.env` (chỉ thêm key nếu muốn kích hoạt provider live trên Hub; không commit `.env`).
3. Khởi động Hub Bridge hiện có trên máy (nếu dùng đa AI qua `127.0.0.1:3456`).
4. Khởi động Studio: `python3 -m apps.api.app` -> truy cập `http://127.0.0.1:8000`.
