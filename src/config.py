"""Centralized configuration for LangGraph + CrewAI + Chroma + Langfuse."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env", override=False)

# Safety default: ALWAYS disable CrewAI telemetry before importing crewai
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("OTEL_SDK_DISABLED", "true")
os.environ.setdefault("ANONYMIZED_TELEMETRY", "false")


@dataclass(frozen=True)
class AppConfig:
    app_env: str = os.environ.get("APP_ENV", "development")
    # Models (cheap model for router/simple tasks, main model for crew, fallback)
    model_cheap: str = os.environ.get("MODEL_CHEAP", "gemini-2.0-flash")
    model_main: str = os.environ.get("MODEL_MAIN", "gemini-2.5-flash")
    model_fallback: str = os.environ.get("MODEL_FALLBACK", "gpt-4o-mini")
    # Resilience & cost controls
    request_timeout_sec: int = int(os.environ.get("LLM_TIMEOUT_SECONDS", "30"))
    max_retries: int = 2
    recursion_limit: int = int(os.environ.get("LANGGRAPH_RECURSION_LIMIT", "20"))
    # Memory & RAG paths
    checkpoint_db_path: Path = Path(
        os.environ.get("LANGGRAPH_CHECKPOINT_DB", str(ROOT_DIR / "data" / "langgraph_checkpoints.db"))
    )
    chroma_persist_dir: Path = Path(
        os.environ.get("CHROMA_PERSIST_DIR", str(ROOT_DIR / "data" / "chroma_store"))
    )
    log_jsonl_path: Path = Path(
        os.environ.get("LANGGRAPH_TRACE_LOG", str(ROOT_DIR / "logs" / "langgraph_traces.jsonl"))
    )
    # Chunking parameters (500-800 tokens ~= 2000-3200 chars, ~4 chars/token)
    rag_chunk_size_chars: int = int(os.environ.get("RAG_CHUNK_SIZE_CHARS", "2400"))
    rag_chunk_overlap_chars: int = int(os.environ.get("RAG_CHUNK_OVERLAP_CHARS", "300"))
    rag_top_k: int = int(os.environ.get("RAG_TOP_K", "4"))
    # Summarization threshold (messages count)
    summary_trigger_messages: int = int(os.environ.get("SUMMARY_TRIGGER_MESSAGES", "8"))
    # Telemetry & privacy
    crewai_disable_telemetry: bool = os.environ.get("CREWAI_DISABLE_TELEMETRY", "true").lower() == "true"
    langfuse_public_key: str = os.environ.get("LANGFUSE_PUBLIC_KEY", "")
    langfuse_secret_key: str = os.environ.get("LANGFUSE_SECRET_KEY", "")
    langfuse_host: str = os.environ.get("LANGFUSE_HOST", "https://cloud.langfuse.com")
    # External data policy: do NOT send PII/customer data to cloud without explicit consent
    allow_external_customer_data: bool = os.environ.get("ALLOW_EXTERNAL_CUSTOMER_DATA", "false").lower() == "true"

    def has_cloud_llm_key(self) -> bool:
        return any(
            bool(os.environ.get(k))
            for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY")
        )

    def has_langfuse(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)


CONFIG = AppConfig()
