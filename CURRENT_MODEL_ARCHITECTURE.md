# CURRENT MODEL ARCHITECTURE

## 1. Thực trạng gọi Model trong hệ thống
- **Trạng thái API Keys trên máy:** `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `OPENROUTER_API_KEY` đều chưa cấu hình (`False`).
- **Local Model Servers:** Ollama (`127.0.0.1:11434`) và LM Studio (`127.0.0.1:1234`) không hoạt động.
- **AI Collaboration Hub (`127.0.0.1:3456`):** Kết nối thành công qua `HubBridgeClient`, nhưng `liveProvidersCount = 0` nên chỉ trả kết quả `demo_sandbox`.
- **Local Authenticated CLI (`agy`):** `/Users/dangngo/.local/bin/agy` đã xác thực sẵn và hỗ trợ thực thi headless có cấu trúc (`agy -p --output-format json --json-schema ...`) với token usage và structured output thực tế (`tested OK`).

## 2. Khoảng trống kiến trúc Model
Trước khi nâng cấp, Content Creator Agent chưa có **Model Provider Layer** thống nhất hỗ trợ:
1. Gọi LLM thực sự cho **Input Understanding**, **Constraint Extraction**, **Reasoning / Conflict Analysis**, **Content Generation** và **Validation Retry**.
2. Multi-provider adapters (`agy_cli`, `gemini`, `openai_compatible` [OpenAI/DeepSeek/xAI/OpenRouter], `anthropic`, `ollama`) với timeout, retry, fallback, token/cost tracking, structured JSON schema validation và strict secret redaction.
3. Chế độ trung thực khi model thực không khả dụng (`model_unavailable` hoặc explicit fallback có nhãn rõ ràng, không giả làm LLM).
