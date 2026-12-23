"""Main LangGraph StateGraph orchestration with SqliteSaver, retry routing, and HITL interrupt."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from src.config import CONFIG
from src.nodes.handlers import (
    approval_gate_node,
    cancel_action_node,
    cited_answer_node,
    clarify_node,
    crew_node,
    direct_answer_node,
    execute_action_node,
    quality_check_node,
    report_failure_node,
    retrieve_node,
    router_node,
    summarize_memory_node,
)
from src.observability import log_graph_trace
from src.state import AgentState


def _route_after_router(state: AgentState) -> str:
    intent = state.get("intent") or "clarify"
    if intent == "simple":
        return "direct_answer"
    if intent == "retrieve":
        return "retrieve"
    if intent == "complex":
        return "crew"
    return "clarify"


def _route_after_quality(state: AgentState) -> str:
    if state.get("quality_passed"):
        if state.get("pending_action"):
            return "approval_gate"
        return END

    retry_count = int(state.get("retry_count") or 0)
    if retry_count <= CONFIG.max_retries:
        intent = state.get("intent") or "simple"
        if intent == "complex":
            return "crew"
        if intent == "retrieve":
            return "retrieve"
        return "direct_answer"
    return "report_failure"


def _route_after_approval(state: AgentState) -> str:
    return "execute_action" if state.get("approved") else "cancel_action"


def build_graph(db_path: Path | str | None = None) -> tuple[Any, sqlite3.Connection]:
    """Build and compile the LangGraph StateGraph backed by SqliteSaver."""
    target_db = Path(db_path or CONFIG.checkpoint_db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target_db), check_same_thread=False)
    checkpointer = SqliteSaver(conn)

    workflow = StateGraph(AgentState)
    workflow.add_node("summarize_memory", summarize_memory_node)
    workflow.add_node("router", router_node)
    workflow.add_node("clarify", clarify_node)
    workflow.add_node("direct_answer", direct_answer_node)
    workflow.add_node("retrieve", retrieve_node)
    workflow.add_node("cited_answer", cited_answer_node)
    workflow.add_node("crew", crew_node)
    workflow.add_node("quality_check", quality_check_node)
    workflow.add_node("report_failure", report_failure_node)
    workflow.add_node("approval_gate", approval_gate_node)
    workflow.add_node("execute_action", execute_action_node)
    workflow.add_node("cancel_action", cancel_action_node)

    workflow.add_edge(START, "summarize_memory")
    workflow.add_edge("summarize_memory", "router")
    workflow.add_conditional_edges(
        "router",
        _route_after_router,
        {
            "direct_answer": "direct_answer",
            "retrieve": "retrieve",
            "crew": "crew",
            "clarify": "clarify",
        },
    )
    workflow.add_edge("clarify", END)
    workflow.add_edge("direct_answer", "quality_check")
    workflow.add_edge("retrieve", "cited_answer")
    workflow.add_edge("cited_answer", "quality_check")
    workflow.add_edge("crew", "quality_check")
    workflow.add_conditional_edges(
        "quality_check",
        _route_after_quality,
        {
            "direct_answer": "direct_answer",
            "retrieve": "retrieve",
            "crew": "crew",
            "report_failure": "report_failure",
            "approval_gate": "approval_gate",
            END: END,
        },
    )
    workflow.add_edge("report_failure", END)
    workflow.add_conditional_edges(
        "approval_gate",
        _route_after_approval,
        {
            "execute_action": "execute_action",
            "cancel_action": "cancel_action",
        },
    )
    workflow.add_edge("execute_action", END)
    workflow.add_edge("cancel_action", END)

    compiled = workflow.compile(checkpointer=checkpointer)
    return compiled, conn


def run_langgraph_turn(
    *,
    graph: Any,
    thread_id: str,
    user_request: str,
    product_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run one turn on a persistent thread_id with recursion_limit and trace logging."""
    t0 = time.perf_counter()
    cfg = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": CONFIG.recursion_limit,
    }

    # Inherit previous product_data from thread memory if caller omits it (multi-turn memory!)
    effective_data = dict(product_data) if product_data else {}
    if not effective_data:
        try:
            snap = graph.get_state(cfg)
            prev_vals = getattr(snap, "values", {}) or {}
            if prev_vals.get("product_data"):
                effective_data = dict(prev_vals["product_data"])
        except Exception:
            pass

    inp: dict[str, Any] = {
        "messages": [HumanMessage(content=user_request)],
        "user_request": user_request,
        "thread_id": thread_id,
        "product_data": effective_data,
        "retry_count": 0,
        "review_feedback": [],
        "errors": [],
        "nodes_executed": [],
        "total_tokens": 0,
        "pending_action": None,
        "approved": None,
        "action_result": None,
    }
    res = graph.invoke(inp, config=cfg)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    res["elapsed_ms"] = elapsed_ms

    log_graph_trace({
        "thread_id": thread_id,
        "intent": res.get("intent"),
        "router_reason": res.get("router_reason"),
        "nodes_executed": res.get("nodes_executed"),
        "elapsed_ms": elapsed_ms,
        "total_tokens": res.get("total_tokens") or 0,
        "errors": res.get("errors") or [],
        "interrupted": "__interrupt__" in res,
    })
    return res


def resume_langgraph_approval(
    *,
    graph: Any,
    thread_id: str,
    approved: bool,
) -> dict[str, Any]:
    """Resume an interrupted graph safely via Command(resume=approved)."""
    t0 = time.perf_counter()
    cfg = {
        "configurable": {"thread_id": thread_id},
        "recursion_limit": CONFIG.recursion_limit,
    }
    res = graph.invoke(Command(resume=bool(approved)), config=cfg)
    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    res["elapsed_ms"] = elapsed_ms
    log_graph_trace({
        "thread_id": thread_id,
        "intent": "approval_resume",
        "approved": bool(approved),
        "nodes_executed": res.get("nodes_executed"),
        "elapsed_ms": elapsed_ms,
        "total_tokens": res.get("total_tokens") or 0,
        "errors": res.get("errors") or [],
    })
    return res
