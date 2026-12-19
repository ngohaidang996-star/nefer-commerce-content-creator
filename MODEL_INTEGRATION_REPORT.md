# MODEL INTEGRATION REPORT

**Module:** [services/llm/provider.py](file:///Users/dangngo/Documents/g8%20agent/services/llm/provider.py), [services/llm/brain.py](file:///Users/dangngo/Documents/g8%20agent/services/llm/brain.py)

---

## 1. Các Model Provider đã triển khai trong `ModelRouter`

| Provider Adapter | Giao thức & Biến môi trường | Structured Output | Trạng thái trên máy hiện tại |
| :--- | :--- | :--- | :--- |
| `GeminiApiProvider` | REST `generativelanguage.googleapis.com` (`GEMINI_API_KEY` / `GOOGLE_API_KEY`) | `responseSchema` + `application/json` | Chờ cấu hình API key |
| `AnthropicProvider` | REST `api.anthropic.com/v1/messages` (`ANTHROPIC_API_KEY`) | Schema prompt + JSON extraction | Chờ cấu hình API key |
| `OpenAICompatibleProvider` | REST `/chat/completions` (`OPENAI_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`) | `response_format: json_object` | Chờ cấu hình API key |
| `OllamaProvider` | Local REST `http://127.0.0.1:11434/api/chat` (`OLLAMA_MODEL`) | Native Ollama JSON schema `format` | Ollama chưa cài/chạy |
| `AgyCliProvider` | Local CLI `/Users/dangngo/.local/bin/agy --output-format json --json-schema` (opt-in `NEFER_ENABLE_AGY_CLI=1`) | Native `--json-schema` + usage tokens | Đã xác minh chạy thành công trên câu lệnh đơn (`5.47s`, `27,117` tokens ở `task-346`), nhưng bị timeout `25–45s` ở phiên lồng nhau với prompt phức tạp nên đặt chế độ opt-in |

## 2. Cơ chế đảm bảo trung thực
1. **Không giả mạo trạng thái LLM:** Mọi lần chạy ghi rõ `trace.model_execution.is_real_llm` (`true` vs `false`), `provider`, `model`, `latency_ms`, `total_tokens`, `context_hash` và từng `attempt` retry.
2. **Strict Mode (`require_llm=True`):** Trả `status = "model_unavailable"` nếu không có provider live nào khả dụng (đã kiểm chứng bằng `Test F7`).
3. **Fallback Mode (`require_llm=False` khi chưa có API key):** Chạy `constraint_aware_fallback_synthesis` gắn nhãn `provider: "deterministic_fallback_no_llm"`, vẫn tuân thủ 100% ProductContext, KB/Git reconciliation, Business Rules và UserConstraints.
4. **An toàn Secret:** Tuyệt đối không hardcode hay ghi API key vào logs/SQLite.
