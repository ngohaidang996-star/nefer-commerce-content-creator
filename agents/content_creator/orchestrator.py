"""Main Orchestrator for NEFER CONTENT INTELLIGENCE (LLM-Centered + Deterministic Guardrails)."""

from __future__ import annotations

import re
import time
from typing import Any

from agents.content_creator.schemas import normalize_input_payload
from agents.content_creator.state import AgentExecutionState
from integrations.ai_collaboration_hub.client import HubBridgeClient
from integrations.antigravity_hub_bridge.router import build_routing_plan
from integrations.global_ai_intelligence.connector import get_intelligence_summary
from integrations.mcp.director_contract import build_risk_compliance_handoff
from services.brand_management.brand_dna import BRAND_STORE
from services.constraints.extractor import extract_user_constraints
from services.content_optimization.platform_adapter import SUPPORTED_PLATFORMS
from services.intelligence.learning_engine import retrieve_knowledge_for_agent
from services.llm.brain import NeferAIBrain
from services.llm.provider import ModelProvider
from services.market_research.research_engine import analyze_market_context
from services.product_data.catalog import validate_product_data
from services.reconciliation.reconciler import reconcile_product_context
from shared.schemas.contracts import (
    ContentCreatorResponse,
    default_output_payload,
    utc_now_iso,
)
from skills.registry import select_skills_for_task
from sub_agents.brand_guardian.agent import run_brand_guardian
from sub_agents.copywriter.agent import run_copywriter
from sub_agents.product_description.agent import run_product_description
from sub_agents.video_scriptwriter.agent import run_video_scriptwriter
from sub_agents.visual_designer.agent import run_visual_designer


def _detect_intents(norm: dict[str, Any]) -> dict[str, Any]:
    req_low = norm["request"].lower()
    brief_low = str(norm["data"].get("brief") or "").lower()
    combined = f"{req_low} {brief_low}"

    is_campaign = any(k in combined for k in ("chiến dịch", "campaign", "toàn diện", "complete"))
    needs_visual = (
        norm["include_visual"]
        or is_campaign
        or any(k in combined for k in ("ảnh", "hình", "visual", "banner", "poster", "creative brief"))
    )
    needs_video = (
        norm["include_video"]
        or is_campaign
        or any(k in combined for k in ("video", "kịch bản", "storyboard", "phân cảnh", "reels", "shorts"))
    )
    needs_research = is_campaign or any(k in combined for k in ("nghiên cứu", "xu hướng", "thị trường", "trend"))

    duration = norm["video_duration_sec"]
    m = re.search(r"\b(15|30|60)\s*(?:giây|s|sec)\b", combined)
    if m:
        duration = int(m.group(1))

    detected_platforms = list(norm["platforms"])
    if not detected_platforms:
        for pf in SUPPORTED_PLATFORMS:
            if pf.lower() in combined:
                detected_platforms.append(pf)
        if "sàn" in combined or "thương mại điện tử" in combined:
            for mp in ("Shopee", "Lazada"):
                if mp not in detected_platforms:
                    detected_platforms.append(mp)
    if not detected_platforms:
        detected_platforms = ["TikTok", "Facebook", "Instagram", "Shopee"]

    return {
        "needs_visual": needs_visual,
        "needs_video": needs_video,
        "needs_research": needs_research,
        "is_campaign": is_campaign or norm["include_campaign_plan"],
        "video_duration_sec": duration,
        "platforms": detected_platforms,
    }


def orchestrate_content_creator(
    raw_payload: dict[str, Any],
    *,
    model_provider: ModelProvider | None = None,
) -> dict[str, Any]:
    """Execute the LLM-centered pipeline:
    Request -> Constraint Extraction -> Data/KB/Git Reconciliation -> Business Rules ->
    LLM Reasoning & Generation -> Output Validation (Retry) -> 5 Sub-Agents -> Final Handoff.
    """
    norm = normalize_input_payload(raw_payload)
    case_id = norm["case_id"]
    data = norm["data"]
    state = AgentExecutionState(case_id=case_id, session_id=norm["session_id"])

    if not norm["request"]:
        out = default_output_payload()
        return ContentCreatorResponse(
            case_id=case_id,
            status="needs_data",
            decision="Thiếu yêu cầu tiếp thị (request). Vui lòng bổ sung mục tiêu nội dung.",
            evidence=[],
            handoff_to="Marketing",
            output=out,
            trace={"missing_fields": ["request"], "elapsed_ms": state.elapsed_ms()},
        ).to_dict()

    # 1. Input Understanding & Constraint Extraction
    constraints = extract_user_constraints(norm["request"], locale=norm["locale"])
    if constraints.conflicts:
        out = default_output_payload()
        out["validation_errors"] = [{"code": "CONFLICTING_CONSTRAINTS", "message": c} for c in constraints.conflicts]
        return ContentCreatorResponse(
            case_id=case_id,
            status="invalid_constraints",
            decision="Yêu cầu người dùng chứa ràng buộc mâu thuẫn: " + "; ".join(constraints.conflicts),
            evidence=[],
            handoff_to="Marketing",
            output=out,
            trace={"user_constraints": constraints.to_dict(), "elapsed_ms": state.elapsed_ms()},
        ).to_dict()

    # 2. Required product data check
    validation = validate_product_data(data)
    if not validation["ok"]:
        out = default_output_payload()
        return ContentCreatorResponse(
            case_id=case_id,
            status="needs_data",
            decision="Thiếu dữ liệu sản phẩm bắt buộc: " + ", ".join(validation["missing_fields"]),
            evidence=[],
            handoff_to="Marketing",
            output=out,
            trace={
                "missing_fields": validation["missing_fields"],
                "warnings": validation["warnings"],
                "user_constraints": constraints.to_dict(),
                "elapsed_ms": state.elapsed_ms(),
            },
        ).to_dict()

    offer = validation["offer"]
    offer_index = int(validation["offer_index"])
    pricing = validation["pricing"]
    state.warnings.extend(validation["warnings"])

    intents = _detect_intents(norm)
    brand_dna = BRAND_STORE.get_brand(norm["brand_id"])
    if data.get("brand_voice") and not raw_payload.get("brand_id"):
        brand_dna["tone_of_voice"] = str(data["brand_voice"])

    audience = str(data.get("audience") or brand_dna.get("target_audience") or "Khách hàng mục tiêu")
    brief = str(data.get("brief") or norm["request"])
    skills_selected = select_skills_for_task(
        needs_research=intents["needs_research"],
        needs_visual=intents["needs_visual"],
        needs_video=intents["needs_video"],
        has_platforms=bool(intents["platforms"]),
    )
    state.skills_used = skills_selected

    # 3. Knowledge & Git Retrieval + Reconciliation into Unified ProductContext
    kb_override = raw_payload.get("knowledge_override")
    kb_items = (
        list(kb_override)
        if isinstance(kb_override, list)
        else retrieve_knowledge_for_agent(
            "Content Creator Agent",
            f"{(offer or {}).get('category', '')} {data.get('product_title', '')} {norm['request']}",
            limit=4,
        )
    )
    git_records = raw_payload.get("git_records") or data.get("git_records") or []

    context = reconcile_product_context(
        raw_payload=raw_payload,
        data=data,
        brand_dna=brand_dna,
        kb_items=kb_items,
        git_records=git_records,
    )
    effective_stock = int(context.stock_information.selected_variant_available or 0)
    if context.stock_information.stock_status == "variant_unresolved":
        out = default_output_payload()
        return ContentCreatorResponse(
            case_id=case_id,
            status="needs_data",
            decision=f"Không xác định được biến thể tồn kho hợp lệ ({context.stock_information.selected_variant_id or 'chưa chọn biến thể'}).",
            evidence=[],
            handoff_to="Marketing",
            output=out,
            trace={
                "product_context": context.to_dict(),
                "user_constraints": constraints.to_dict(),
                "elapsed_ms": state.elapsed_ms(),
            },
        ).to_dict()

    # Sync pricing dict from reconciled context
    pricing_reconciled = {
        "valid": True,
        "item_vnd": context.pricing_information.item_vnd,
        "shipping_vnd": context.pricing_information.shipping_vnd,
        "computed_delivered_vnd": context.pricing_information.delivered_vnd,
        "consistent": context.pricing_information.price_consistent,
        "destination": context.shipping_information.destination,
    }

    # Market & Creative Intelligence context
    market_context = analyze_market_context(
        category=context.category,
        audience=audience,
        platform=intents["platforms"],
        verified_sources=data.get("verified_sources"),
        brand_dna=brand_dna,
    )
    if intents["needs_research"]:
        state.record_step(
            name="Market Research Service",
            status="completed",
            summary=f"Phân tích bối cảnh ngành {context.category} & lọc trend theo Brand DNA.",
            duration_ms=1.0,
            evidence=["ProductContext.category", "audience"],
        )

    # Optional AI Collaboration Hub coordination
    routing_plan = build_routing_plan(
        needs_visual=intents["needs_visual"],
        needs_video=intents["needs_video"],
        needs_research=intents["needs_research"],
    )
    hub_exec: dict[str, Any] = {"mode": "skipped", "hub_online": not routing_plan["hub_offline"]}
    if norm["use_hub"]:
        hub_client = HubBridgeClient()
        hub_exec = hub_client.submit_collaboration_task(
            session_id=norm["session_id"],
            user_request=f"[{case_id}] {norm['request']} (Offer {context.source_metadata.get('offer_id')} - {context.product_name})",
            project_context=f"Nefer Commerce | Category: {context.category} | ContextHash: {context.context_hash}",
            required_skills=[s["skill"] for s in skills_selected],
            expected_output="Structured e-commerce content + claim provenance",
            constraints="No fabricated origin/ranking/discounts; stop buy-now CTA if variant stock == 0.",
        )
    state.hub_collaboration = {
        "routing_plan": routing_plan,
        "execution": hub_exec,
        "global_ai_intelligence": get_intelligence_summary(),
    }

    # 4. LLM Reasoning, Generation & Validation Retry Loop
    brain = NeferAIBrain()
    brain_res = brain.generate(
        context=context,
        constraints=constraints,
        needs_visual=intents["needs_visual"],
        needs_video=intents["needs_video"],
        video_duration_sec=intents["video_duration_sec"],
        use_llm=norm["use_llm"] or (model_provider is not None),
        require_llm=norm["require_llm"],
        custom_provider=model_provider,
    )

    if brain_res["status"] in ("model_unavailable", "validation_failed", "invalid_constraints"):
        out = default_output_payload()
        out["validation_errors"] = brain_res["validation_errors"]
        return ContentCreatorResponse(
            case_id=case_id,
            status=brain_res["status"],
            decision="; ".join(e.get("message", "") for e in brain_res["validation_errors"]),
            evidence=[],
            handoff_to="Risk & Compliance",
            output=out,
            trace={
                "timestamp": utc_now_iso(),
                "elapsed_ms": state.elapsed_ms(),
                "product_context": context.to_dict(),
                "user_constraints": constraints.to_dict(),
                "model_execution": brain_res["model_trace"],
            },
        ).to_dict()

    llm_output = brain_res["output"]
    used_real_llm = bool(brain_res["model_trace"].get("is_real_llm"))

    # 5. Sub-agent 1: Product Description (all sub-agents share unified ProductContext!)
    t0 = time.perf_counter()
    pd_res = run_product_description(
        case_id=case_id,
        context=context,
        constraints=constraints,
        llm_output=llm_output if used_real_llm else None,
        offer_index=offer_index,
    )
    state.record_step(
        name="Product Description",
        status="completed",
        summary=f"Xác minh {context.source_metadata.get('offer_id')} ({context.stock_information.selected_variant_id}), biến thể {pd_res['attributes_summary']}.",
        duration_ms=(time.perf_counter() - t0) * 1000,
        evidence=pd_res["evidence"],
    )

    # 6. Sub-agent 2: Copywriter
    t0 = time.perf_counter()
    cw_res = run_copywriter(
        case_id=case_id,
        context=context,
        constraints=constraints,
        product_desc_res=pd_res,
        llm_output=llm_output,
        audience=audience,
        brief=brief,
        platforms=intents["platforms"],
        campaign_objective=norm["campaign_objective"],
        locale=norm["locale"],
        include_campaign_plan=intents["is_campaign"],
    )
    state.record_step(
        name="Copywriter",
        status="completed",
        summary=f"Sinh A/B ads ({'LLM' if used_real_llm else 'fallback'}) + {len(cw_res['platform_versions'])} nền tảng.",
        duration_ms=(time.perf_counter() - t0) * 1000,
        evidence=cw_res["evidence"],
    )

    draft_output = default_output_payload()
    draft_output["listing_title"] = pd_res["listing_title"]
    draft_output["listing_description"] = pd_res["listing_description"]
    draft_output["ad_A"] = cw_res["ad_A"]
    draft_output["ad_B"] = cw_res["ad_B"]
    draft_output["ab_rationale"] = cw_res["ab_rationale"]
    draft_output["platform_versions"] = cw_res["platform_versions"]
    draft_output["campaign_plan"] = cw_res["campaign_plan"]
    draft_output["reasoning_summary"] = llm_output.get("reasoning_summary")

    # 7. Sub-agent 3: Visual Designer (conditional)
    if intents["needs_visual"]:
        t0 = time.perf_counter()
        vd_res = run_visual_designer(
            case_id=case_id,
            context=context,
            constraints=constraints,
            attributes_summary=pd_res["attributes_summary"],
            llm_output=llm_output if used_real_llm else None,
            aspect_ratio=norm["visual_aspect_ratio"],
        )
        draft_output["visual_brief"] = vd_res["visual_brief"]
        draft_output["image_prompt"] = vd_res["image_prompt"]
        draft_output["generated_asset"] = vd_res["generated_asset"]
        state.record_step(
            name="Visual Designer",
            status="completed",
            summary=f"Tạo visual brief ({vd_res['visual_brief']['asset_status']}) + image prompt.",
            duration_ms=(time.perf_counter() - t0) * 1000,
            evidence=vd_res["evidence"],
        )

    # 8. Sub-agent 4: Video Scriptwriter (conditional)
    if intents["needs_video"]:
        t0 = time.perf_counter()
        vs_res = run_video_scriptwriter(
            case_id=case_id,
            context=context,
            constraints=constraints,
            attributes_summary=pd_res["attributes_summary"],
            audience=audience,
            llm_output=llm_output if used_real_llm else None,
            duration_sec=intents["video_duration_sec"],
        )
        draft_output["video_storyboard"] = vs_res["storyboard"]
        draft_output["storyboard"] = vs_res["storyboard"]
        state.record_step(
            name="Video Scriptwriter",
            status="completed",
            summary=f"Tạo storyboard {vs_res['storyboard']['total_duration_sec']}s ({len(vs_res['storyboard']['scenes'])} cảnh).",
            duration_ms=(time.perf_counter() - t0) * 1000,
            evidence=vs_res["evidence"],
        )

    # 9. Sub-agent 5: Brand Guardian + OutputValidator
    t0 = time.perf_counter()
    bg_res = run_brand_guardian(
        case_id=case_id,
        user_request=norm["request"],
        context=context,
        constraints=constraints,
        offer=offer,
        offer_index=offer_index,
        pricing=pricing_reconciled,
        effective_stock=effective_stock,
        draft_output=draft_output,
        requested_platforms=intents["platforms"],
        used_real_llm=used_real_llm,
    )
    state.record_step(
        name="Brand Guardian",
        status="completed",
        summary=(
            f"Rà soát hoàn tất: {len(bg_res['output']['claims_and_sources'])} tuyên bố có nguồn, "
            f"{len(bg_res['output']['blocked_claims'])} bị chặn, {len(bg_res['output']['constraint_violations'])} vi phạm constraint."
        ),
        duration_ms=(time.perf_counter() - t0) * 1000,
        evidence=["claims_and_sources", "blocked_claims", "constraint_violations", "quality_assessment"],
    )

    handoff_target = "Order Manager" if context.stock_information.stock_status == "out_of_stock" else "Risk & Compliance"
    evidence_list = [
        f"offers[{offer_index}].id={context.source_metadata.get('offer_id')}",
        "product_title",
        "ProductContext.attributes",
        "ProductContext.stock_information",
    ]
    if pricing_reconciled.get("computed_delivered_vnd") is not None:
        evidence_list.append("ProductContext.pricing_information.delivered_vnd")
    if context.verified_claims.get("verified_origin"):
        evidence_list.append("verified_origin")

    response_obj = ContentCreatorResponse(
        case_id=case_id,
        agent="Content Creator Agent",
        status=bg_res["status"],
        decision=bg_res["decision"],
        evidence=evidence_list,
        handoff_to=handoff_target,
        output=bg_res["output"],
        trace={
            "timestamp": utc_now_iso(),
            "elapsed_ms": state.elapsed_ms(),
            "context_hash": context.context_hash,
            "product_context": context.to_dict(),
            "user_constraints": constraints.to_dict(),
            "model_execution": brain_res["model_trace"],
            "offer_resolved": {
                "offer_id": context.source_metadata.get("offer_id"),
                "seller": context.source_metadata.get("seller"),
                "category": context.category,
                "sku": context.product_id,
                "pricing": pricing_reconciled,
                "effective_stock": effective_stock,
            },
            "brand_dna_used": {
                "brand_id": brand_dna.get("brand_id"),
                "name": brand_dna.get("name"),
                "tone_of_voice": brand_dna.get("tone_of_voice"),
            },
            "sub_agents_called": state.sub_agent_steps,
            "skills_used": state.skills_used,
            "knowledge_retrieved": [k.to_dict() for k in context.knowledge_records],
            "market_context": market_context,
            "hub_collaboration": state.hub_collaboration,
            "warnings": state.warnings,
            "data_provenance": {
                "classification": context.source_metadata.get("data_source_type"),
                "verified_sources_count": len(data.get("verified_sources") or []),
                "note": "Mọi dữ liệu mô phỏng và trạng thái model được gắn nhãn minh bạch.",
            },
        },
    ).to_dict()

    response_obj["risk_compliance_handoff"] = build_risk_compliance_handoff(response_obj)
    return response_obj


def reaudit_content_draft(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """Re-run Brand Guardian on user-edited listing/ad drafts against unified ProductContext."""
    norm = normalize_input_payload(raw_payload)
    data = norm["data"]
    validation = validate_product_data(data)
    if not validation["ok"]:
        return {
            "ok": False,
            "error": "Thiếu dữ liệu sản phẩm để đối chiếu: " + ", ".join(validation["missing_fields"]),
        }

    brand_dna = BRAND_STORE.get_brand(norm["brand_id"])
    constraints = extract_user_constraints(norm["request"] or "Kiểm tra lại bản chỉnh sửa", locale=norm["locale"])
    context = reconcile_product_context(raw_payload=raw_payload, data=data, brand_dna=brand_dna)
    edited_output = dict(raw_payload.get("edited_output") or {})
    pricing_reconciled = {
        "valid": True,
        "item_vnd": context.pricing_information.item_vnd,
        "shipping_vnd": context.pricing_information.shipping_vnd,
        "computed_delivered_vnd": context.pricing_information.delivered_vnd,
        "consistent": context.pricing_information.price_consistent,
        "destination": context.shipping_information.destination,
    }

    bg_res = run_brand_guardian(
        case_id=norm["case_id"],
        user_request=norm["request"] or "Kiểm tra lại bản chỉnh sửa",
        context=context,
        constraints=constraints,
        offer=validation["offer"],
        offer_index=int(validation["offer_index"]),
        pricing=pricing_reconciled,
        effective_stock=int(context.stock_information.selected_variant_available or 0),
        draft_output=edited_output,
        requested_platforms=norm["platforms"] or ["Facebook", "Shopee"],
        used_real_llm=False,
    )
    return {
        "ok": True,
        "status": bg_res["status"],
        "decision": bg_res["decision"],
        "output": bg_res["output"],
    }
