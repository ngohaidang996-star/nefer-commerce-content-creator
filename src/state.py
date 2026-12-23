"""LangGraph shared State definition using TypedDict + add_messages."""

from __future__ import annotations

from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field

IntentType = Literal["simple", "retrieve", "complex", "clarify", "action"]


class RouterDecision(BaseModel):
    """Structured output returned by the Router node."""

    intent: IntentType = Field(..., description="Nhánh xử lý phù hợp.")
    reason: str = Field(..., min_length=1, max_length=240, description="Lý do ngắn gọn chọn nhánh.")
    needs_action: bool = Field(default=False, description="Có hành động gửi/xóa/ghi dữ liệu cần xin duyệt không.")
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class AgentState(TypedDict, total=False):
    messages: Annotated[list[Any], add_messages]
    intent: str
    router_reason: str
    context: dict[str, Any]
    summary: str
    draft: dict[str, Any]
    review_feedback: list[str]
    retry_count: int
    pending_action: dict[str, Any] | None
    approved: bool | None
    errors: list[str]
    nodes_executed: list[str]
    total_tokens: int
    elapsed_ms: float
    product_data: dict[str, Any]
    user_request: str
    thread_id: str
    citations: list[dict[str, Any]]
    action_result: dict[str, Any] | None
    quality_passed: bool
