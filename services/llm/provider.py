"""Model Provider Layer supporting real Foundation Models, structured output, retry, fallback, and telemetry."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Protocol


class ModelProviderError(RuntimeError):
    """Raised when a model provider fails or returns invalid structured output."""


@dataclass
class ModelResponse:
    provider: str
    model: str
    structured_output: dict[str, Any]
    raw_text: str
    latency_ms: float
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    is_real_llm: bool = True
    attempt: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)


class ModelProvider(Protocol):
    name: str
    model: str

    def is_available(self) -> bool:
        ...

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 45.0,
    ) -> ModelResponse:
        ...


def _extract_json_object(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            parsed = json.loads(cleaned[start:end + 1])
            if isinstance(parsed, dict):
                return parsed
    raise ModelProviderError("Model output is not a valid JSON object.")


class AgyCliProvider:
    """Optional local Foundation Model invocation via authenticated `agy` CLI (`--output-format json`).

    Opt-in via NEFER_ENABLE_AGY_CLI=1 because nested print calls carry ~27k system context overhead.
    """

    name = "agy_cli"

    def __init__(self, model: str = "default") -> None:
        self.model = model
        self.cli_path = shutil.which("agy")

    def is_available(self) -> bool:
        return bool(self.cli_path) and os.environ.get("NEFER_ENABLE_AGY_CLI") == "1"

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 45.0,
    ) -> ModelResponse:
        if not self.cli_path:
            raise ModelProviderError("agy CLI is not installed.")
        t0 = time.perf_counter()
        combined_prompt = (
            f"{system_prompt}\n\n"
            "IMPORTANT: Respond ONLY with valid JSON matching the schema. Do NOT invoke tools or modify files.\n\n"
            f"{user_prompt}"
        )
        cmd = [
            self.cli_path,
            "-p",
            combined_prompt,
            "--disable-slash-commands",
            "--output-format",
            "json",
            "--json-schema",
            json.dumps(json_schema, ensure_ascii=False),
            "--print-timeout",
            f"{int(timeout_s)}s",
        ]
        try:
            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=timeout_s + 5,
            )
        except subprocess.TimeoutExpired as exc:
            raise ModelProviderError(f"agy CLI timed out after {timeout_s}s") from exc

        if proc.returncode != 0:
            raise ModelProviderError(f"agy CLI exited with {proc.returncode}: {proc.stderr[:240]}")

        try:
            envelope = json.loads(proc.stdout.strip())
        except json.JSONDecodeError as exc:
            raise ModelProviderError(f"agy CLI returned non-JSON envelope: {proc.stdout[:240]}") from exc

        if envelope.get("status") != "SUCCESS":
            raise ModelProviderError(f"agy CLI status={envelope.get('status')}")

        structured = envelope.get("structured_output")
        if not isinstance(structured, dict):
            structured = _extract_json_object(str(envelope.get("response") or ""))

        usage = envelope.get("usage") or {}
        return ModelResponse(
            provider=self.name,
            model=self.model,
            structured_output=structured,
            raw_text=str(envelope.get("response") or json.dumps(structured, ensure_ascii=False)),
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            input_tokens=int(usage.get("input_tokens") or 0),
            output_tokens=int(usage.get("output_tokens") or 0),
            total_tokens=int(usage.get("total_tokens") or 0),
            cost_usd=0.0,
            is_real_llm=True,
            metadata={"conversation_id": envelope.get("conversation_id")},
        )


class GeminiApiProvider:
    """Google Gemini REST API adapter (uses GEMINI_API_KEY or GOOGLE_API_KEY from env)."""

    name = "gemini"

    def __init__(self, model: str = "gemini-2.5-flash") -> None:
        self.model = model

    def _api_key(self) -> str:
        return os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""

    def is_available(self) -> bool:
        return bool(self._api_key())

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 30.0,
    ) -> ModelResponse:
        key = self._api_key()
        if not key:
            raise ModelProviderError("GEMINI_API_KEY is not configured.")
        t0 = time.perf_counter()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={key}"
        body = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": json_schema,
                "temperature": 0.2,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ModelProviderError(f"Gemini API error: {exc}") from exc

        text = data["candidates"][0]["content"]["parts"][0]["text"]
        structured = _extract_json_object(text)
        usage = data.get("usageMetadata") or {}
        in_tok = int(usage.get("promptTokenCount") or 0)
        out_tok = int(usage.get("candidatesTokenCount") or 0)
        return ModelResponse(
            provider=self.name,
            model=self.model,
            structured_output=structured,
            raw_text=text,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=in_tok + out_tok,
            is_real_llm=True,
        )


class OpenAICompatibleProvider:
    """OpenAI / DeepSeek / xAI / OpenRouter / vLLM REST adapter."""

    def __init__(self, *, name: str, base_url: str, env_var: str, model: str) -> None:
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.env_var = env_var
        self.model = model

    def is_available(self) -> bool:
        return bool(os.environ.get(self.env_var))

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 30.0,
    ) -> ModelResponse:
        key = os.environ.get(self.env_var, "")
        if not key:
            raise ModelProviderError(f"{self.env_var} is not configured.")
        t0 = time.perf_counter()
        body = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt + "\nReturn JSON strictly matching schema:\n" + json.dumps(json_schema)},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ModelProviderError(f"{self.name} API error: {exc}") from exc

        text = data["choices"][0]["message"]["content"]
        structured = _extract_json_object(text)
        usage = data.get("usage") or {}
        return ModelResponse(
            provider=self.name,
            model=self.model,
            structured_output=structured,
            raw_text=text,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
            total_tokens=int(usage.get("total_tokens") or 0),
            is_real_llm=True,
        )


class AnthropicProvider:
    """Anthropic Claude Messages API adapter (uses ANTHROPIC_API_KEY from env)."""

    name = "anthropic"

    def __init__(self, model: str = "claude-sonnet-4-20250514") -> None:
        self.model = model

    def is_available(self) -> bool:
        return bool(os.environ.get("ANTHROPIC_API_KEY"))

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 30.0,
    ) -> ModelResponse:
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            raise ModelProviderError("ANTHROPIC_API_KEY is not configured.")
        t0 = time.perf_counter()
        body = {
            "model": self.model,
            "max_tokens": 1200,
            "system": system_prompt + "\nReturn JSON strictly matching schema:\n" + json.dumps(json_schema),
            "messages": [{"role": "user", "content": user_prompt}],
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ModelProviderError(f"Anthropic API error: {exc}") from exc

        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        structured = _extract_json_object(text)
        usage = data.get("usage") or {}
        in_tok = int(usage.get("input_tokens") or 0)
        out_tok = int(usage.get("output_tokens") or 0)
        return ModelResponse(
            provider=self.name,
            model=self.model,
            structured_output=structured,
            raw_text=text,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            input_tokens=in_tok,
            output_tokens=out_tok,
            total_tokens=in_tok + out_tok,
            is_real_llm=True,
        )


class OllamaProvider:
    """Local Ollama REST adapter (http://127.0.0.1:11434/api/chat)."""

    name = "ollama"

    def __init__(self, model: str | None = None, base_url: str | None = None) -> None:
        self.model = model or os.environ.get("OLLAMA_MODEL", "qwen2.5:7b")
        self.base_url = (base_url or os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")).rstrip("/")

    def is_available(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.base_url}/api/tags", timeout=1.5) as r:
                data = json.loads(r.read().decode("utf-8"))
                return bool(data.get("models"))
        except Exception:
            return False

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 45.0,
    ) -> ModelResponse:
        t0 = time.perf_counter()
        body = {
            "model": self.model,
            "stream": False,
            "format": json_schema,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        req = urllib.request.Request(
            f"{self.base_url}/api/chat",
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ModelProviderError(f"Ollama API error: {exc}") from exc

        text = (data.get("message") or {}).get("content", "")
        structured = _extract_json_object(text)
        return ModelResponse(
            provider=self.name,
            model=self.model,
            structured_output=structured,
            raw_text=text,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            input_tokens=int(data.get("prompt_eval_count") or 0),
            output_tokens=int(data.get("eval_count") or 0),
            total_tokens=int(data.get("prompt_eval_count") or 0) + int(data.get("eval_count") or 0),
            is_real_llm=True,
        )


class ModelRouter:
    """Orchestrates configured real model providers with fallback & retry."""

    def __init__(self, providers: list[ModelProvider] | None = None) -> None:
        self.providers = providers if providers is not None else [
            GeminiApiProvider(),
            AnthropicProvider(),
            OpenAICompatibleProvider(name="openai", base_url="https://api.openai.com/v1", env_var="OPENAI_API_KEY", model="gpt-4o-mini"),
            OpenAICompatibleProvider(name="deepseek", base_url="https://api.deepseek.com/v1", env_var="DEEPSEEK_API_KEY", model="deepseek-chat"),
            OpenAICompatibleProvider(name="xai", base_url="https://api.x.ai/v1", env_var="XAI_API_KEY", model="grok-3"),
            OllamaProvider(),
            AgyCliProvider(),
        ]

    def available_providers(self) -> list[ModelProvider]:
        return [p for p in self.providers if p.is_available()]

    def invoke_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        json_schema: dict[str, Any],
        timeout_s: float = 45.0,
        max_provider_retries: int = 1,
    ) -> ModelResponse:
        avail = self.available_providers()
        if not avail:
            raise ModelProviderError(
                "No live LLM provider is configured or reachable (checked Gemini, OpenAI, DeepSeek, xAI, Ollama, agy CLI)."
            )

        errors: list[str] = []
        for provider in avail:
            for attempt in range(1, max_provider_retries + 2):
                try:
                    resp = provider.generate_structured(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        json_schema=json_schema,
                        timeout_s=timeout_s,
                    )
                    resp.attempt = attempt
                    return resp
                except ModelProviderError as exc:
                    errors.append(f"{provider.name}(attempt={attempt}): {exc}")
        raise ModelProviderError("All available model providers failed: " + " | ".join(errors))
