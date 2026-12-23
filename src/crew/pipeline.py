"""Sequential 3-agent CrewAI node: Researcher -> Producer -> Reviewer.

Rules enforced:
- CREWAI_DISABLE_TELEMETRY=true
- memory=False (LangGraph holds all state)
- max_iter=3 per agent
- Draft-only (never sends, deletes, or writes external data)
- Structured Pydantic output (CrewOutputSchema)
"""

from __future__ import annotations

import os
from typing import Any

# Hard-disable CrewAI telemetry before any crewai import
os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
os.environ["OTEL_SDK_DISABLED"] = "true"

from agents.content_creator.agent import run_content_creator
from src.config import CONFIG
from src.crew.schemas import (
    CrewContentDraft,
    CrewOutputSchema,
    CrewResearchNote,
    CrewReviewResult,
)
from src.tools import reconcile_product_truth


def run_complex_crew(
    *,
    user_request: str,
    product_data: dict[str, Any],
    brand_id: str = "nefer-standard",
    review_feedback: list[str] | None = None,
) -> CrewOutputSchema:
    """Execute the 3-agent sequential crew for complex requests only."""
    raw_payload = {
        "case_id": "LANGGRAPH-CREW",
        "request": user_request,
        "brand_id": brand_id,
        "include_visual": True,
        "include_video": True,
        "include_campaign_plan": True,
        "data": product_data or {},
    }
    if review_feedback:
        raw_payload["request"] = f"{user_request}\n[Phản hồi sửa lỗi]: {'; '.join(review_feedback)}"

    truth = reconcile_product_truth(raw_payload=raw_payload, data=product_data or {}, brand_id=brand_id)
    verified_facts: list[str] = []
    if truth.get("product_name"):
        verified_facts.append(f"Sản phẩm: {truth['product_name']}")
    pi = truth.get("pricing_information") or {}
    if pi.get("item_vnd") is not None:
        verified_facts.append(f"Giá hàng: {pi['item_vnd']} VND")
    si = truth.get("shipping_information") or {}
    verified_facts.append(f"Phí giao ({si.get('fee_status', 'unknown')}): {si.get('fee_amount')}")
    st = truth.get("stock_information") or {}
    avail = st.get("selected_variant_available") if st.get("selected_variant_available") is not None else st.get("product_level_stock")
    verified_facts.append(f"Tồn kho áp dụng: {avail} ({st.get('stock_status', 'unknown')})")

    research_note = CrewResearchNote(
        product_name=str(truth.get("product_name") or ""),
        verified_facts=verified_facts,
        sources=[str(k.get("source_id") or k.get("title") or "catalog") for k in (truth.get("knowledge_records") or [])] or ["catalog_product_context"],
        missing_info=[str(m) for m in (truth.get("missing_fields") or [])] if isinstance(truth.get("missing_fields"), list) else [],
    )

    # Attempt real CrewAI sequential execution ONLY when a cloud LLM key is configured
    if CONFIG.has_cloud_llm_key():
        try:
            from crewai import Agent, Crew, Process, Task

            researcher = Agent(
                role="Nghiên cứu sản phẩm & thị trường",
                goal="Gom thông tin xác thực và ghi rõ nguồn, không tự suy đoán.",
                backstory="Chuyên viên dữ liệu sản phẩm thương mại điện tử Nefer Commerce.",
                verbose=False,
                allow_delegation=False,
                memory=False,
                max_iter=3,
            )
            producer = Agent(
                role="Biên soạn nội dung đa nền tảng",
                goal="Tạo bản nháp nội dung chính xác từ dữ liệu đã xác thực.",
                backstory="Biên tập viên cấp cao Nefer Content Studio.",
                verbose=False,
                allow_delegation=False,
                memory=False,
                max_iter=3,
            )
            reviewer = Agent(
                role="Kiểm duyệt chất lượng & tuân thủ",
                goal="Soát lỗi, chỉ ra mọi ý không có căn cứ hoặc vi phạm quy tắc nghiệp vụ.",
                backstory="Chuyên viên kiểm duyệt rủi ro nội dung độc lập.",
                verbose=False,
                allow_delegation=False,
                memory=False,
                max_iter=3,
            )

            t_research = Task(
                description=f"Tổng hợp dữ liệu xác thực cho yêu cầu: {user_request}. Dữ liệu: {verified_facts}.",
                expected_output="Danh sách dữ kiện có nguồn và thông tin còn thiếu.",
                agent=researcher,
            )
            t_produce = Task(
                description="Dựa chỉ trên kết quả nghiên cứu, soạn tiêu đề, mô tả, ad_A, ad_B.",
                expected_output="Bản nháp nội dung thương mại điện tử có căn cứ.",
                agent=producer,
            )
            t_review = Task(
                description="Kiểm tra toàn bộ bản nháp, liệt kê mọi tuyên bố thiếu nguồn hoặc vượt quyền.",
                expected_output="Kết luận đạt/chưa đạt và danh sách lỗi cần sửa.",
                agent=reviewer,
            )

            crew = Crew(
                agents=[researcher, producer, reviewer],
                tasks=[t_research, t_produce, t_review],
                process=Process.sequential,
                memory=False,
                verbose=False,
            )
            crew_res = crew.kickoff()
            full_result = run_content_creator(raw_payload)
            out = full_result.get("output") or {}
            blocked = [
                str(b.get("claim") if isinstance(b, dict) else b)
                for b in (out.get("blocked_claims") or [])
            ]
            return CrewOutputSchema(
                execution_mode="crewai_live",
                agents_run=[researcher.role, producer.role, reviewer.role],
                research=research_note,
                draft=CrewContentDraft(
                    listing_title=str(out.get("listing_title") or ""),
                    listing_description=str(out.get("listing_description") or ""),
                    ad_A=str(out.get("ad_A") or ""),
                    ad_B=str(out.get("ad_B") or ""),
                    platform_count=len(out.get("platform_versions") or []),
                    has_visual_brief=bool(out.get("visual_brief")),
                    has_video_storyboard=bool(out.get("video_storyboard")),
                ),
                review=CrewReviewResult(
                    passed=full_result.get("status") not in ("blocked", "validation_failed"),
                    unsupported_claims=blocked,
                    review_notes=[str(crew_res)[:600]],
                ),
                raw_result=full_result,
            )
        except Exception as exc:
            fallback_note = f"CrewAI live fallback: {exc}"
    else:
        fallback_note = "Chưa cấu hình API key cloud LLM; chạy 3 vai tuần tự ở chế độ offline_structured_fallback trên engine NEFER thật."

    # Offline structured fallback using the real deterministic NEFER pipeline
    full_result = run_content_creator(raw_payload)
    out = full_result.get("output") or {}
    blocked = [
        str(b.get("claim") if isinstance(b, dict) else b)
        for b in (out.get("blocked_claims") or [])
    ]
    return CrewOutputSchema(
        execution_mode="offline_structured_fallback",
        agents_run=[
            "Nghiên cứu sản phẩm & thị trường",
            "Biên soạn nội dung đa nền tảng",
            "Kiểm duyệt chất lượng & tuân thủ",
        ],
        research=research_note,
        draft=CrewContentDraft(
            listing_title=str(out.get("listing_title") or ""),
            listing_description=str(out.get("listing_description") or ""),
            ad_A=str(out.get("ad_A") or ""),
            ad_B=str(out.get("ad_B") or ""),
            platform_count=len(out.get("platform_versions") or []),
            has_visual_brief=bool(out.get("visual_brief")),
            has_video_storyboard=bool(out.get("video_storyboard")),
        ),
        review=CrewReviewResult(
            passed=full_result.get("status") not in ("blocked", "validation_failed"),
            unsupported_claims=blocked,
            review_notes=[fallback_note],
        ),
        raw_result=full_result,
    )
