"""All LangGraph nodes: Router, Memory Summarizer, Direct, Retrieve, Cited, Crew, Quality, HITL Approval."""

from __future__ import annotations

import re
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.types import interrupt

from agents.content_creator.agent import run_content_creator
from services.constraints.extractor import extract_user_constraints
from src.config import CONFIG
from src.crew.pipeline import run_complex_crew
from src.rag.chroma_store import RAG_STORE
from src.state import AgentState, RouterDecision
from src.tools import check_draft_quality


def _append_node(state: AgentState, name: str) -> list[str]:
    return [*list(state.get("nodes_executed") or []), name]


def _extract_latest_user_text(state: AgentState) -> str:
    if state.get("user_request"):
        return str(state["user_request"])
    for msg in reversed(state.get("messages") or []):
        role = getattr(msg, "type", None) or (msg.get("role") if isinstance(msg, dict) else None)
        if role in ("human", "user"):
            return str(getattr(msg, "content", None) or (msg.get("content") if isinstance(msg, dict) else ""))
    return ""


def _detect_side_effect_action(req_text: str) -> dict[str, Any] | None:
    low = req_text.lower()
    for verb, action_type in [
        ("gửi", "send_external"),
        ("xóa", "delete_record"),
        ("xuất bản", "publish_content"),
        ("đăng bài", "publish_content"),
        ("ghi đè", "overwrite_data"),
        ("cập nhật db", "write_database"),
        ("send", "send_external"),
        ("delete", "delete_record"),
        ("publish", "publish_content"),
    ]:
        if verb in low:
            return {"action_type": action_type, "trigger": verb, "request_excerpt": req_text[:180]}
    return None


def summarize_memory_node(state: AgentState) -> dict[str, Any]:
    """Summarize older messages when conversation grows past configured threshold."""
    msgs = list(state.get("messages") or [])
    if len(msgs) <= CONFIG.summary_trigger_messages:
        return {"nodes_executed": _append_node(state, "summarize_memory")}

    older = msgs[:-4]
    snippets = []
    for m in older:
        content = str(getattr(m, "content", None) or (m.get("content") if isinstance(m, dict) else ""))
        if content:
            snippets.append(content.strip()[:120])
    new_summary = " | ".join(snippets[-6:])
    return {
        "summary": new_summary,
        "nodes_executed": _append_node(state, "summarize_memory"),
    }


def router_node(state: AgentState) -> dict[str, Any]:
    """Structured Router deciding intent: simple | retrieve | complex | clarify."""
    req = _extract_latest_user_text(state).strip()
    low = req.lower()
    product_data = state.get("product_data") or {}
    pending = _detect_side_effect_action(req)

    # Check if we lack both product data and document query
    has_product = bool(product_data.get("product_title") or product_data.get("offer_id"))
    is_doc_query = any(k in low for k in (
        "tài liệu", "chính sách", "quy tắc", "hướng dẫn", "sổ tay", "kiến trúc",
        "theo báo cáo", "nguồn", "doc", "handbook", "business rule", "data contract",
    ))
    is_complex = any(k in low for k in (
        "chiến dịch", "campaign", "đa nền tảng", "multi-platform", "video", "kịch bản",
        "storyboard", "ảnh vuông", "visual", "hai thương hiệu", "so sánh thương hiệu",
        "2 thương hiệu", "tiktok", "shopee", "lazada", "toàn diện",
    ))
    is_ambiguous = (len(req) < 8) or (not has_product and not is_doc_query and not pending)

    if is_ambiguous:
        decision = RouterDecision(
            intent="clarify",
            reason="Thiếu thông tin sản phẩm hoặc yêu cầu chưa đủ rõ để thực thi an toàn.",
            needs_action=bool(pending),
            confidence=0.9,
        )
    elif is_doc_query:
        decision = RouterDecision(
            intent="retrieve",
            reason="Cần truy xuất tài liệu từ Chroma RAG và trả lời có trích nguồn.",
            needs_action=bool(pending),
            confidence=0.9,
        )
    elif is_complex:
        decision = RouterDecision(
            intent="complex",
            reason="Tác vụ phức tạp đa định dạng/đa kênh, chuyển qua CrewAI 3 vai tuần tự.",
            needs_action=bool(pending),
            confidence=0.92,
        )
    else:
        decision = RouterDecision(
            intent="simple",
            reason="Tác vụ đơn giản trên dữ liệu sản phẩm hiện tại, xử lý trực tiếp bằng nhánh nhẹ.",
            needs_action=bool(pending),
            confidence=0.88,
        )

    return {
        "intent": decision.intent,
        "router_reason": decision.reason,
        "pending_action": pending,
        "user_request": req,
        "nodes_executed": _append_node(state, "router"),
    }


def clarify_node(state: AgentState) -> dict[str, Any]:
    msg = (
        "Mình chưa đủ dữ liệu để xử lý an toàn. Bạn vui lòng bổ sung: "
        "(1) Tên/mã sản phẩm (ví dụ O1/O7), "
        "(2) Mục tiêu nội dung hoặc câu hỏi về tài liệu."
    )
    return {
        "draft": {"status": "needs_data", "output": {"listing_title": None, "ad_A": msg}},
        "quality_passed": True,
        "messages": [AIMessage(content=msg)],
        "nodes_executed": _append_node(state, "clarify"),
    }


def _enforce_single_sentence_if_requested(text: str, req_text: str) -> str:
    """Ensure crisp single-sentence formatting when user explicitly demands exactly 1 sentence."""
    constraints = extract_user_constraints(req_text)
    if not constraints.single_sentence or not text:
        return text
    cleaned = re.sub(r"\s*[.!?]+\s*", ", ", text.strip().rstrip(".!?"))
    cleaned = re.sub(r",\s*,+", ", ", cleaned).strip(" ,")
    return (cleaned + ".") if cleaned else text


def direct_answer_node(state: AgentState) -> dict[str, Any]:
    """Fast branch for simple requests using existing NEFER engine."""
    req = _extract_latest_user_text(state)
    data = dict(state.get("product_data") or {})
    feedback = list(state.get("review_feedback") or [])
    effective_req = f"{req} | Sửa lỗi: {'; '.join(feedback)}" if feedback else req

    res = run_content_creator({
        "case_id": f"LG-SIMPLE-{state.get('thread_id') or 'default'}",
        "request": effective_req,
        "data": data,
    })

    # Respect explicit single-sentence constraint strictly (fixes baseline easy_05!)
    out = res.get("output") or {}
    if out.get("ad_A"):
        out["ad_A"] = _enforce_single_sentence_if_requested(str(out["ad_A"]), req)
    if out.get("ad_B"):
        out["ad_B"] = _enforce_single_sentence_if_requested(str(out["ad_B"]), req)

    me = (res.get("trace") or {}).get("model_execution") or {}
    tokens = int(state.get("total_tokens") or 0) + int(me.get("total_tokens") or 0)
    summary_text = str(out.get("ad_A") or out.get("listing_description") or res.get("decision") or "")
    return {
        "draft": res,
        "context": (res.get("trace") or {}).get("product_context") or state.get("context") or {},
        "total_tokens": tokens,
        "messages": [AIMessage(content=summary_text)],
        "nodes_executed": _append_node(state, "direct_answer"),
    }


def retrieve_node(state: AgentState) -> dict[str, Any]:
    """Chroma RAG retrieval returning top 4-5 sanitized chunks with citations."""
    req = _extract_latest_user_text(state)
    docs = RAG_STORE.retrieve(req, top_k=CONFIG.rag_top_k)
    return {
        "citations": docs,
        "context": {**(state.get("context") or {}), "rag_hits": len(docs)},
        "nodes_executed": _append_node(state, "retrieve"),
    }


def cited_answer_node(state: AgentState) -> dict[str, Any]:
    """Answer strictly from retrieved RAG snippets with citations; admit when not found."""
    docs = list(state.get("citations") or [])
    if not docs:
        msg = "Tôi không biết vì không tìm thấy tài liệu phù hợp trong kho RAG."
        return {
            "draft": {"status": "needs_data", "output": {"ad_A": msg}, "citations": []},
            "messages": [AIMessage(content=msg)],
            "nodes_executed": _append_node(state, "cited_answer"),
        }

    lines = ["Thông tin tìm thấy từ tài liệu (chỉ dùng dữ liệu đã truy xuất):"]
    for d in docs:
        tag = f"[{d.get('source')}#chunk-{d.get('chunk_index')}]"
        snippet = str(d.get("snippet") or "")[:360]
        lines.append(f"- {snippet} {tag}")
    answer = "\n".join(lines)
    return {
        "draft": {
            "status": "draft",
            "decision": "Trả lời có trích nguồn từ Chroma RAG",
            "output": {"listing_title": "Kết quả tra cứu tài liệu", "ad_A": answer, "listing_description": answer},
            "citations": docs,
        },
        "messages": [AIMessage(content=answer)],
        "nodes_executed": _append_node(state, "cited_answer"),
    }


def crew_node(state: AgentState) -> dict[str, Any]:
    """Complex branch delegated to CrewAI 3 sequential agents (memory=False, Pydantic output)."""
    req = _extract_latest_user_text(state)
    data = dict(state.get("product_data") or {})
    feedback = list(state.get("review_feedback") or [])
    crew_out = run_complex_crew(
        user_request=req,
        product_data=data,
        review_feedback=feedback,
    )
    raw = crew_out.raw_result or {}
    me = (raw.get("trace") or {}).get("model_execution") or {}
    tokens = int(state.get("total_tokens") or 0) + int(me.get("total_tokens") or 0)
    summary_msg = f"[CrewAI:{crew_out.execution_mode}] {crew_out.draft.ad_A or crew_out.draft.listing_title}"
    return {
        "draft": {
            **raw,
            "crew_schema": crew_out.model_dump(exclude={"raw_result"}),
        },
        "context": (raw.get("trace") or {}).get("product_context") or state.get("context") or {},
        "total_tokens": tokens,
        "messages": [AIMessage(content=summary_msg)],
        "nodes_executed": _append_node(state, "crew"),
    }


def quality_check_node(state: AgentState) -> dict[str, Any]:
    """Validate draft strictly; increment retry_count on failure (max 2 retries)."""
    intent = state.get("intent") or "simple"
    if intent in ("retrieve", "clarify"):
        return {
            "quality_passed": True,
            "review_feedback": [],
            "nodes_executed": _append_node(state, "quality_check"),
        }

    draft = state.get("draft") or {}
    out = draft.get("output") or {}
    data = dict(state.get("product_data") or {})
    req = _extract_latest_user_text(state)
    if draft.get("status") == "needs_data" and not data.get("product_title"):
        return {
            "quality_passed": True,
            "review_feedback": [],
            "nodes_executed": _append_node(state, "quality_check"),
        }

    violations = check_draft_quality(
        draft_output=out,
        raw_payload={"request": req, "data": data},
        data=data,
        request_text=req,
    )
    if not violations:
        return {
            "quality_passed": True,
            "review_feedback": [],
            "nodes_executed": _append_node(state, "quality_check"),
        }

    fb = [f"{v['code']}: {v['message']}" for v in violations]
    next_retry = int(state.get("retry_count") or 0) + 1
    return {
        "quality_passed": False,
        "review_feedback": fb,
        "retry_count": next_retry,
        "errors": [*list(state.get("errors") or []), *fb],
        "nodes_executed": _append_node(state, "quality_check"),
    }


def report_failure_node(state: AgentState) -> dict[str, Any]:
    fb = list(state.get("review_feedback") or [])
    msg = "Đã thử lại tối đa 2 lần nhưng bản nháp vẫn chưa đạt ở các điểm sau: " + "; ".join(fb)
    return {
        "draft": {
            **(state.get("draft") or {}),
            "status": "validation_failed",
            "decision": msg,
        },
        "messages": [AIMessage(content=msg)],
        "nodes_executed": _append_node(state, "report_failure"),
    }


def approval_gate_node(state: AgentState) -> dict[str, Any]:
    """Human-in-the-loop gate using LangGraph interrupt(). ZERO side effects before approval."""
    pending = state.get("pending_action") or {}
    decision = interrupt({
        "type": "human_approval_required",
        "action": pending,
        "message": f"Yêu cầu duyệt hành động '{pending.get('action_type')}' trước khi thực thi.",
    })
    approved = bool(decision)
    return {
        "approved": approved,
        "nodes_executed": _append_node(state, "approval_gate"),
    }


def execute_action_node(state: AgentState) -> dict[str, Any]:
    """Only runs when approved=True after interrupt resume."""
    pending = state.get("pending_action") or {}
    res = {
        "executed": True,
        "action_type": pending.get("action_type"),
        "note": "Đã được người dùng phê duyệt và ghi nhận thực thi an toàn (không gửi dữ liệu khách hàng ra ngoài).",
    }
    return {
        "action_result": res,
        "messages": [AIMessage(content=res["note"])],
        "nodes_executed": _append_node(state, "execute_action"),
    }


def cancel_action_node(state: AgentState) -> dict[str, Any]:
    """Runs when user rejects approval — ZERO data modified."""
    res = {
        "executed": False,
        "cancelled": True,
        "note": "Người dùng đã từ chối duyệt. Không có dữ liệu nào bị gửi, xóa hay ghi đè.",
    }
    return {
        "action_result": res,
        "messages": [AIMessage(content=res["note"])],
        "nodes_executed": _append_node(state, "cancel_action"),
    }
