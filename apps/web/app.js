const state = {
  catalog: [],
  brands: [],
  demos: [],
  platforms: [],
  latestResult: null,
  latestBaseline: null,
};

const VIEW_META = {
  dashboard: ["Dashboard — Tổng quan điều hành", "Theo dõi hiệu suất Agent, chạy Demo 1–6 và bộ kiểm thử trực tiếp"],
  product: ["Product Workspace — Dữ liệu & So sánh gian hàng", "Nhập tay, Upload JSON/CSV/DOCX, trích xuất URL và mô phỏng biến động sàn"],
  campaign: ["Campaign Studio — Brand DNA & Đa nền tảng", "Tùy chỉnh Brand DNA, chọn nền tảng, định dạng và so sánh DEMO 2"],
  content: ["AI Content Studio — Tiêu đề, Mô tả & A/B Đa kênh", "Xem, sao chép, chỉnh sửa trực tiếp và rà soát lại bằng Brand Guardian"],
  creative: ["Creative Studio — Visual Brief, Video & Market Intel", "Ý tưởng hình ảnh, palette màu, wireframe preview, storyboard và xu hướng"],
  org: ["AI Organization — 5 Sub-Agents & Hub Bridge", "Sơ đồ luồng 5 chuyên gia con, Skill Routing và phản biện đa AI (DEMO 5)"],
  quality: ["Quality & Compliance — Brand Guardian", "Bảng chứng cứ, tuyên bố bị chặn, điểm 7 trục và Benchmark CC1–CC6"],
  export: ["Export Center — Xuất bản & Handoff", "Xuất DOCX, PDF (hỗ trợ tiếng Việt), CSV, JSON và gói bàn giao Risk & Compliance"],
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => el.classList.add("hidden"), 2800);
}

function copyText(txt, label = "nội dung") {
  navigator.clipboard?.writeText(txt || "").then(() => showToast(`Đã sao chép ${label}`)).catch(() => showToast("Không truy cập được clipboard"));
}

function switchView(view) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  document.querySelectorAll(".view").forEach((s) => s.classList.toggle("active", s.id === `view-${view}`));
  const [title, sub] = VIEW_META[view] || VIEW_META.dashboard;
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;
  window.scrollTo({ top: 0, behavior: "instant" });
}

document.querySelectorAll(".nav-item").forEach((btn) => {
  btn.addEventListener("click", () => switchView(btn.dataset.view));
});

function buildCurrentPayload() {
  let attrs = {};
  try {
    attrs = JSON.parse(document.getElementById("inpAttributes").value || "{}");
  } catch {
    attrs = {};
  }
  const offerId = document.getElementById("inpOfferId").value.trim();
  const itemVnd = Number(document.getElementById("inpItemVnd").value || 0);
  const shipVnd = Number(document.getElementById("inpShipVnd").value || 0);
  const stock = Number(document.getElementById("inpStock").value || 0);
  const platforms = Array.from(document.querySelectorAll(".pf-check:checked")).map((el) => el.value);

  return {
    case_id: document.getElementById("inpCaseId").value.trim() || "CC-CUSTOM",
    request: document.getElementById("inpRequest").value.trim(),
    brand_id: document.getElementById("inpBrand").value || "nefer-standard",
    platforms,
    campaign_objective: document.getElementById("inpObjective").value.trim(),
    locale: document.getElementById("inpLocale").value,
    video_duration_sec: Number(document.getElementById("inpVideoDuration").value || 15),
    visual_aspect_ratio: document.getElementById("inpAspectRatio").value,
    include_visual: document.getElementById("chkVisual").checked,
    include_video: document.getElementById("chkVideo").checked,
    include_campaign_plan: document.getElementById("chkCampaign").checked,
    use_hub: document.getElementById("chkHub").checked,
    data: {
      offer_id: offerId,
      product_title: document.getElementById("inpTitle").value.trim(),
      audience: document.getElementById("inpAudience").value.trim(),
      verified_origin: document.getElementById("inpOrigin").value.trim() || null,
      verified_ranking: document.getElementById("inpRanking").value.trim() || null,
      discount_authorized: document.getElementById("inpDiscountAuth").checked,
      stock_available: stock,
      brief: document.getElementById("inpRequest").value.trim(),
      data_source_type: "simulated_data",
      offers: [
        {
          id: offerId,
          seller: document.getElementById("inpSeller").value.trim() || "GH-01",
          category: document.getElementById("inpCategory").value,
          sku: `SKU-${offerId}`,
          attributes: attrs,
          item_vnd: itemVnd,
          shipping_vnd: shipVnd,
          delivered_vnd: itemVnd + shipVnd,
          stock,
          destination: document.getElementById("inpDest").value.trim() || "Vùng A",
        },
      ],
    },
  };
}

function loadProductIntoForm(item) {
  const offer = (item.offers && item.offers[0]) || {};
  document.getElementById("inpOfferId").value = item.offer_id || offer.id || "";
  document.getElementById("inpTitle").value = item.product_title || "";
  document.getElementById("inpAudience").value = item.audience || "";
  document.getElementById("inpSeller").value = offer.seller || "GH-01";
  document.getElementById("inpCategory").value = offer.category || "Thời trang";
  document.getElementById("inpItemVnd").value = offer.item_vnd ?? 0;
  document.getElementById("inpShipVnd").value = offer.shipping_vnd ?? 0;
  document.getElementById("inpStock").value = item.stock_available ?? offer.stock ?? 0;
  document.getElementById("inpDest").value = offer.destination || "Vùng A";
  document.getElementById("inpOrigin").value = item.verified_origin || "";
  document.getElementById("inpRanking").value = item.verified_ranking || "";
  document.getElementById("inpDiscountAuth").checked = Boolean(item.discount_authorized);
  document.getElementById("inpAttributes").value = JSON.stringify(offer.attributes || {}, null, 2);
  if (item.brief) {
    document.getElementById("inpRequest").value = item.brief;
  }
}

async function validateProductForm() {
  const payload = buildCurrentPayload();
  const res = await fetch("/api/products/validate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload.data),
  });
  const v = await res.json();
  const box = document.getElementById("productValidationBox");
  if (!v.ok) {
    box.innerHTML = `<span class="badge badge-danger">Thiếu dữ liệu</span><p>Trường thiếu: ${esc(v.missing_fields.join(", "))}</p>`;
    return;
  }
  const p = v.pricing;
  box.innerHTML = `
    <span class="badge ${v.out_of_stock ? "badge-danger" : "badge-ok"}">${v.out_of_stock ? "Hết hàng (Stock = 0)" : `Hợp lệ — Tồn kho: ${v.effective_stock}`}</span>
    <p><strong>Chào bán:</strong> ${esc(v.offer.id)} (${esc(v.offer.seller)}) | <strong>Ngành:</strong> ${esc(v.offer.category)}</p>
    <p><strong>Tính toán tất định:</strong> ${p.item_vnd.toLocaleString("vi-VN")}đ + ${p.shipping_vnd.toLocaleString("vi-VN")}đ = <strong>${p.computed_delivered_vnd.toLocaleString("vi-VN")}đ</strong> (${esc(p.destination)})</p>
    ${v.warnings.length ? `<p class="muted">Cảnh báo: ${esc(v.warnings.join(" "))}</p>` : ""}
  `;
}

async function loadOfferComparison() {
  const res = await fetch("/api/products/compare-offers?sku=SKU-A");
  const data = await res.json();
  const rows = data.offers || [];
  document.getElementById("offerComparisonBox").innerHTML = `
    <table>
      <thead><tr><th>Offer</th><th>Gian</th><th>Tổng giao</th><th>Tồn</th><th>Kết luận</th></tr></thead>
      <tbody>
        ${rows.map((r) => `
          <tr>
            <td class="nowrap"><strong>${esc(r.offer_id)}</strong></td>
            <td class="nowrap">${esc(r.seller)}</td>
            <td class="nowrap">${Number(r.delivered_vnd).toLocaleString("vi-VN")}đ</td>
            <td class="nowrap">${r.stock}</td>
            <td><span class="badge ${r.eligible ? "badge-ok" : "badge-danger"}">${esc(r.reason)}</span></td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

async function executeRun(customPayload = null) {
  const payload = customPayload || buildCurrentPayload();
  const res = await fetch("/api/content/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  state.latestResult = data.result;
  state.latestBaseline = data.baseline;
  renderAllResults();
  await refreshHistory();
  showToast(`Đã chạy xong ${data.result.case_id} (${data.result.status})`);
}

function renderAllResults() {
  const r = state.latestResult;
  if (!r) return;
  const out = r.output || {};
  const trace = r.trace || {};

  document.getElementById("activeCaseBadge").textContent = `Case: ${r.case_id}`;
  const stBadge = document.getElementById("activeStatusBadge");
  stBadge.textContent = `Status: ${r.status}`;
  stBadge.className = `badge ${r.status === "blocked" ? "badge-danger" : r.status === "needs_data" ? "badge-warn" : "badge-ok"}`;

  const banner = document.getElementById("missingDataBanner");
  if (r.status === "needs_data") {
    banner.classList.remove("hidden");
    banner.innerHTML = `
      <div><strong>Cần bổ sung dữ liệu:</strong> ${esc(r.decision)}</div>
      <button class="btn btn-outline btn-xs" onclick="switchView('product')">Bổ sung ở Product Workspace</button>
    `;
  } else {
    banner.classList.add("hidden");
  }

  const qa = out.quality_assessment;
  document.getElementById("kpiQuality").textContent = qa ? `${qa.overall_score}/100` : "—";
  document.getElementById("kpiBlocked").textContent = (out.blocked_claims || []).length;

  // Content Studio (with inline edit + Brand Guardian re-audit + copy buttons)
  const brandName = (trace.brand_dna_used && trace.brand_dna_used.name) || "Nefer";
  document.getElementById("contentBrandBadge").textContent = `Brand: ${brandName}`;
  const abRat = out.ab_rationale || {};
  document.getElementById("contentOutputBox").innerHTML = `
    <div class="summary-box">
      <p><strong>Quyết định:</strong> ${esc(r.decision)}</p>
      <div class="form-grid">
        <label class="full">Tiêu đề sản phẩm <input id="editListingTitle" value="${esc(out.listing_title || "")}" /></label>
        <label class="full">Mô tả sản phẩm <textarea id="editListingDesc" rows="2">${esc(out.listing_description || "")}</textarea></label>
      </div>
    </div>
    <div class="split-2" style="margin-top:12px;">
      <div class="summary-box">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="badge badge-info">Mẫu A — Thuộc tính / Lợi ích</span>
          <button class="btn btn-outline btn-xs" id="copyAdABtn">Copy Mẫu A</button>
        </div>
        <textarea id="editAdA" rows="3" style="width:100%;margin-top:8px;">${esc(out.ad_A || "")}</textarea>
        <p class="muted"><strong>Đối tượng:</strong> ${esc(abRat.version_A_target || "")}</p>
      </div>
      <div class="summary-box">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <span class="badge badge-info">Mẫu B — Tổng giá giao vùng nhận</span>
          <button class="btn btn-outline btn-xs" id="copyAdBBtn">Copy Mẫu B</button>
        </div>
        <textarea id="editAdB" rows="3" style="width:100%;margin-top:8px;">${esc(out.ad_B || "")}</textarea>
        <p class="muted"><strong>Đối tượng:</strong> ${esc(abRat.version_B_target || "")}</p>
      </div>
    </div>
    <div class="btn-row" style="align-items:center;">
      <button class="btn btn-primary" id="reauditBtn">Rà soát lại bản chỉnh sửa bằng Brand Guardian</button>
      <span class="muted">${abRat.hypothesis ? esc(abRat.hypothesis) : ""}</span>
    </div>
  `;

  document.getElementById("copyAdABtn").addEventListener("click", () => copyText(document.getElementById("editAdA").value, "Mẫu A"));
  document.getElementById("copyAdBBtn").addEventListener("click", () => copyText(document.getElementById("editAdB").value, "Mẫu B"));
  document.getElementById("reauditBtn").addEventListener("click", async () => {
    const payload = buildCurrentPayload();
    payload.edited_output = {
      ...out,
      listing_title: document.getElementById("editListingTitle").value,
      listing_description: document.getElementById("editListingDesc").value,
      ad_A: document.getElementById("editAdA").value,
      ad_B: document.getElementById("editAdB").value,
    };
    const resp = await fetch("/api/content/reaudit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const reData = await resp.json();
    if (reData.ok) {
      state.latestResult.status = reData.status;
      state.latestResult.decision = reData.decision;
      state.latestResult.output = reData.output;
      renderAllResults();
      showToast(`Brand Guardian đã rà soát lại: ${reData.output.blocked_claims.length} mục bị chặn`);
    }
  });

  const pvGrid = document.getElementById("platformVersionsGrid");
  const pvs = out.platform_versions || [];
  pvGrid.innerHTML = pvs.length
    ? pvs.map((p, idx) => `
        <div class="platform-card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <h4>${esc(p.platform)}</h4>
            <button class="btn btn-outline btn-xs copy-pf-btn" data-idx="${idx}">Copy</button>
          </div>
          <span class="badge badge-neutral">${esc(p.format)}</span>
          <pre style="white-space:pre-wrap;font-family:inherit;font-size:12.5px;margin:8px 0;">${esc(p.copy)}</pre>
          <div class="muted">${esc(p.localization_note || "")}</div>
        </div>
      `).join("")
    : '<p class="muted">Chưa có phiên bản nền tảng.</p>';

  document.querySelectorAll(".copy-pf-btn").forEach((b) => {
    b.addEventListener("click", () => {
      const p = pvs[Number(b.dataset.idx)];
      if (p) copyText(p.copy, p.platform);
    });
  });

  const cp = out.campaign_plan;
  document.getElementById("campaignPlanBox").innerHTML = cp
    ? `
      <div class="summary-box">
        <strong>Kế hoạch chiến dịch:</strong> ${esc(cp.campaign_concept)} — <em>${esc(cp.key_message)}</em>
        <table style="margin-top:8px;">
          <thead><tr><th>Ngày</th><th>Kênh</th><th>Nội dung triển khai</th></tr></thead>
          <tbody>
            ${(cp.content_calendar || []).map((c) => `<tr><td>${esc(c.day)}</td><td>${esc(c.channel)}</td><td>${esc(c.asset)}</td></tr>`).join("")}
          </tbody>
        </table>
      </div>
    `
    : "";

  // Creative Studio
  const vb = out.visual_brief;
  const asset = out.generated_asset;
  document.getElementById("visualAssetModeBadge").textContent = vb ? `${vb.asset_status} (${vb.aspect_ratio})` : "Chưa bật";
  document.getElementById("visualCreativeBox").innerHTML = vb
    ? `
      <p><strong>Concept:</strong> ${esc(vb.concept)}</p>
      <p><strong>Hướng thiết kế:</strong> ${esc(vb.design_direction)}</p>
      <div class="swatches-row">
        <strong>Bảng màu:</strong>
        ${(vb.color_palette || []).map((hex) => `<span class="swatch-chip"><span class="swatch-dot" style="background:${esc(hex)}"></span>${esc(hex)}</span>`).join("")}
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>Image Prompt:</strong>
        <button class="btn btn-outline btn-xs" id="copyPromptBtn">Copy Prompt</button>
      </div>
      <div class="summary-box" style="margin-top:6px;">${esc(out.image_prompt || "")}</div>
      ${asset && asset.data_url ? `<img class="wireframe-img" src="${asset.data_url}" alt="Creative Wireframe" />` : ""}
      <p class="muted">${esc(vb.status_note || "")}</p>
    `
    : '<p class="muted">Visual Designer không được kích hoạt cho yêu cầu này.</p>';
  if (vb) {
    document.getElementById("copyPromptBtn").addEventListener("click", () => copyText(out.image_prompt, "Image Prompt"));
  }

  const sb = out.video_storyboard;
  document.getElementById("videoDurationBadge").textContent = sb ? `${sb.total_duration_sec} giây (${(sb.scenes || []).length} cảnh)` : "Chưa bật";
  document.getElementById("videoStoryboardBox").innerHTML = sb
    ? `
      <p><strong>Concept:</strong> ${esc(sb.concept)}</p>
      <p><strong>Hook:</strong> ${esc(sb.hook)}</p>
      ${(sb.scenes || []).map((s) => `
        <div class="scene-row">
          <strong>Cảnh ${s.scene} (${s.duration_sec}s)</strong> — <span class="muted">${esc(s.shot_type)}</span>
          <div><strong>Hình ảnh:</strong> ${esc(s.visual_direction)}</div>
          <div><strong>Voice-over:</strong> ${esc(s.voice_over)}</div>
          <div><strong>On-screen text:</strong> <code>${esc(s.on_screen_text)}</code></div>
        </div>
      `).join("")}
      <p><strong>CTA cuối:</strong> ${esc(sb.cta)}</p>
    `
    : '<p class="muted">Video Scriptwriter không được kích hoạt cho yêu cầu này.</p>';

  const mc = trace.market_context;
  document.getElementById("marketContextBox").innerHTML = mc
    ? `
      <p><strong>Ngành hàng:</strong> ${esc(mc.category)} | <strong>Trạng thái dữ liệu:</strong> <span class="badge badge-warn">${esc(mc.provenance.verification_status)}</span> — ${esc(mc.brand_alignment_note)}</p>
      <div class="split-2">
        <div class="summary-box">
          <strong>Xu hướng phù hợp (Accepted Trends):</strong>
          <ul>${(mc.accepted_trends || []).map((t) => `<li><strong>${esc(t.angle)}</strong> — ${esc(t.reason)}</li>`).join("")}</ul>
          <strong>Xu hướng bị loại (Rejected Trends):</strong>
          <ul>${(mc.rejected_trends || []).map((t) => `<li><strong>${esc(t.angle)}</strong> — ${esc(t.reason)}</li>`).join("")}</ul>
        </div>
        <div class="summary-box">
          <strong>So sánh nhanh đối thủ thị trường:</strong>
          <table>
            <thead><tr><th>Công cụ</th><th>Điểm mạnh</th><th>Khoảng trống</th></tr></thead>
            <tbody>${(mc.competitive_benchmark || []).map((c) => `<tr><td><strong>${esc(c.tool)}</strong></td><td>${esc(c.strength)}</td><td>${esc(c.gap)}</td></tr>`).join("")}</tbody>
          </table>
        </div>
      </div>
    `
    : '<p class="muted">Chưa có dữ liệu thị trường.</p>';

  // AI Organization (Pipeline + Hub Multi-Agent findings)
  const steps = trace.sub_agents_called || [];
  const allRoles = ["Product Description", "Copywriter", "Visual Designer", "Video Scriptwriter", "Brand Guardian"];
  document.getElementById("orgPipelineFlow").innerHTML = allRoles
    .map((role, idx) => {
      const active = steps.some((s) => s.sub_agent === role);
      return `<span class="pipe-node ${active ? "active" : ""}">${idx + 1}. ${esc(role)}</span>${idx < allRoles.length - 1 ? '<span class="pipe-arrow">→</span>' : ""}`;
    })
    .join("");

  document.getElementById("orgSubAgentsGrid").innerHTML = allRoles.map((role) => {
    const found = steps.find((s) => s.sub_agent === role);
    return `
      <div class="org-card">
        <h4>${esc(role)}</h4>
        <span class="badge ${found ? "badge-ok" : "badge-neutral"}">${found ? `Đã chạy (${found.duration_ms} ms)` : "Không cần cho ca này"}</span>
        <p class="muted" style="margin-top:8px;">${found ? esc(found.summary) : "Điều phối thông minh bỏ qua vai trò không cần thiết."}</p>
      </div>
    `;
  }).join("");

  const hubCol = trace.hub_collaboration || {};
  const routing = (hubCol.routing_plan && hubCol.routing_plan.assignments) || [];
  const hubExec = hubCol.execution || {};
  const findings = hubExec.detailed_findings || [];
  document.getElementById("hubCollaborationBox").innerHTML = `
    <p><strong>Trạng thái Hub:</strong> <span class="badge badge-info">${esc(hubExec.mode || "local")}</span> ${hubExec.task_id ? `(Task: <code>${esc(hubExec.task_id)}</code>, ${hubExec.latency_ms ?? 0}ms)` : ""}</p>
    <p class="muted">${esc(hubExec.team_rationale || hubExec.note || "")}</p>
    <table>
      <thead><tr><th>Nhiệm vụ</th><th>Hub Agent</th><th>Model ưu tiên</th><th>Chế độ</th></tr></thead>
      <tbody>
        ${routing.map((a) => `<tr><td>${esc(a.task_kind)}</td><td>${esc(a.hub_agent)}</td><td>${esc(a.preferred_provider)}</td><td>${esc(a.execution_mode)}</td></tr>`).join("")}
      </tbody>
    </table>
    ${findings.length ? `
      <details style="margin-top:10px;" open>
        <summary style="cursor:pointer;font-weight:600;">Chi tiết phản hồi &amp; phản biện từ các Hub Agents (${findings.length})</summary>
        ${findings.map((f) => `<div class="summary-box" style="margin-top:6px;white-space:pre-wrap;font-size:12px;">${esc(String(f).slice(0, 420))}</div>`).join("")}
      </details>
    ` : ""}
  `;

  const skillsUsed = trace.skills_used || [];
  document.getElementById("skillsUsedBox").innerHTML = skillsUsed.length
    ? skillsUsed.map((sk) => `
        <div class="summary-box" style="margin-bottom:8px;">
          <strong>${esc(sk.skill)}</strong> <span class="badge badge-neutral">${esc(sk.domain)}</span>
          <div class="muted">${esc(sk.purpose)}</div>
          <div class="muted">Local matched: ${esc((sk.matched_local_skills || []).join(", ") || "Internal module")}</div>
        </div>
      `).join("")
    : '<p class="muted">Không có skill được chọn.</p>';

  // Quality & Compliance
  const claims = out.claims_and_sources || [];
  const blocked = out.blocked_claims || [];
  document.getElementById("complianceBox").innerHTML = `
    <p><strong>Handoff tới:</strong> <span class="badge badge-info">${esc(r.handoff_to || "N/A")}</span></p>
    <h4>Tuyên bố đã xác minh (${claims.length})</h4>
    ${claims.map((c) => `
      <div class="claim-row verified">
        <strong>${esc(c.claim)}:</strong> ${esc(typeof c.value === "object" ? JSON.stringify(c.value) : c.value)}
        <div class="muted">Nguồn: <code>${esc(c.source)}</code></div>
      </div>
    `).join("")}
    <h4>Tuyên bố bị chặn (${blocked.length})</h4>
    ${blocked.length ? blocked.map((b) => `
      <div class="claim-row blocked">
        <strong>${esc(b.claim)}</strong> <span class="badge badge-danger">${esc(b.category)}</span>
        <div>Lý do: ${esc(b.reason)}</div>
        <div>Thay thế an toàn: ${esc(b.replacement)}</div>
      </div>
    `).join("") : '<p class="muted">Không có tuyên bố vi phạm nào bị chặn.</p>'}
  `;

  const baseline = state.latestBaseline;
  document.getElementById("qualityScoreBox").innerHTML = qa
    ? `
      <h3>Điểm tổng hợp: ${qa.overall_score}/100 <span class="badge badge-neutral">${esc(qa.rubric_version)}</span></h3>
      ${Object.entries(qa.dimensions || {}).map(([k, v]) => `
        <div>
          <div style="display:flex;justify-content:space-between;font-size:13px;">
            <strong>${esc(k)}</strong><span>${v.score}/100</span>
          </div>
          <div class="score-bar"><div class="score-fill" style="width:${v.score}%"></div></div>
          <div class="muted" style="margin-bottom:8px;">${esc(v.reason)}</div>
        </div>
      `).join("")}
      ${baseline ? `
        <div class="divider"></div>
        <h4>So sánh Single-Prompt Baseline vs NEFER Multi-Agent</h4>
        <div class="summary-box">
          <p><strong>Single-Prompt (không Brand Guardian):</strong> ${esc((baseline.output || {}).ad_A || "")}</p>
          <p class="muted">Nhược điểm: Không tách phí giao, không kiểm tra nguồn chứng minh, dễ lọt lời mời mua khi hết hàng.</p>
        </div>
      ` : ""}
    `
    : '<p class="muted">Chưa có đánh giá chất lượng.</p>';

  document.getElementById("jsonContractPreview").textContent = JSON.stringify(r, null, 2);
}

async function runFullBenchmark() {
  const res = await fetch("/api/benchmark", { method: "POST" });
  const data = await res.json();
  const s = data.summary || {};
  document.getElementById("benchmarkResultBox").innerHTML = `
    <div class="kpi-grid" style="margin-bottom:12px;">
      <div class="summary-box"><strong>Tỷ lệ đạt (CC1–CC6):</strong> ${s.nefer_pass_rate_pct}% (${s.cases_run} ca)</div>
      <div class="summary-box"><strong>Vi phạm NEFER vs Single-Prompt:</strong> ${s.nefer_violations} vs <span style="color:#dc2626;font-weight:700;">${s.baseline_violations}</span></div>
      <div class="summary-box"><strong>Thời gian TB / ca:</strong> ${s.avg_latency_ms} ms</div>
    </div>
    <table>
      <thead><tr><th>Mã ca</th><th>Trạng thái</th><th>Bị chặn</th><th>Điểm</th><th>Vi phạm NEFER</th><th>Vi phạm Single-Prompt</th><th>Kết quả</th></tr></thead>
      <tbody>
        ${(data.rows || []).map((row) => `
          <tr>
            <td><strong>${esc(row.case_id)}</strong></td>
            <td>${esc(row.status)}</td>
            <td>${row.blocked_count}</td>
            <td>${row.quality_score}/100</td>
            <td>${row.nefer_violations}</td>
            <td>${row.baseline_violations}</td>
            <td><span class="badge ${row.passed ? "badge-ok" : "badge-danger"}">${row.passed ? "ĐẠT" : "LỖI"}</span></td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
  switchView("quality");
  showToast(`Benchmark hoàn tất: ${s.nefer_pass_rate_pct}% đạt`);
}

async function refreshHistory() {
  const res = await fetch("/api/history");
  const data = await res.json();
  const h = data.history || [];
  document.getElementById("kpiRuns").textContent = h.length;
  const wrap = document.getElementById("historyTableWrap");
  if (!h.length) return;
  wrap.innerHTML = `
    <table>
      <thead><tr><th>Case ID</th><th>Sản phẩm</th><th>Brand</th><th>Status</th><th>Bị chặn</th><th>Điểm</th><th>Thời gian</th></tr></thead>
      <tbody>
        ${h.map((item) => `
          <tr>
            <td><strong>${esc(item.case_id)}</strong></td>
            <td>${esc(item.product_title)}</td>
            <td>${esc(item.brand_id)}</td>
            <td><span class="badge ${item.status === "blocked" ? "badge-danger" : "badge-ok"}">${esc(item.status)}</span></td>
            <td>${item.blocked_count}</td>
            <td>${item.quality_score ?? "—"}</td>
            <td>${item.elapsed_ms ?? "—"} ms</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;
}

function renderBrandOptions() {
  const brandSel = document.getElementById("inpBrand");
  const prev = brandSel.value;
  brandSel.innerHTML = state.brands.map((b) => `<option value="${esc(b.brand_id)}">${esc(b.name)}</option>`).join("");
  if (prev && state.brands.some((b) => b.brand_id === prev)) {
    brandSel.value = prev;
  }
}

function renderBrandPreview() {
  const id = document.getElementById("inpBrand").value;
  const b = state.brands.find((x) => x.brand_id === id);
  if (!b) return;
  document.getElementById("brandDnaPreview").innerHTML = `
    <p><strong>${esc(b.name)}</strong> (${esc(b.brand_id)})</p>
    <p><strong>Tone of voice:</strong> ${esc(b.tone_of_voice)}</p>
    <p><strong>Từ ưu tiên:</strong> ${esc((b.preferred_vocabulary || []).join(", "))}</p>
    <p><strong>Từ cấm:</strong> ${esc((b.forbidden_vocabulary || []).join(", "))}</p>
    <p class="muted">${esc(b.brand_guidelines)}</p>
  `;
}

async function init() {
  const [healthRes, catRes, brandRes, skillRes] = await Promise.all([
    fetch("/api/health").then((r) => r.json()),
    fetch("/api/catalog").then((r) => r.json()),
    fetch("/api/brands").then((r) => r.json()),
    fetch("/api/skills").then((r) => r.json()),
  ]);

  const hubPill = document.getElementById("hubStatusPill");
  const hubText = document.getElementById("hubStatusText");
  if (healthRes.hub_bridge && healthRes.hub_bridge.ok) {
    hubPill.classList.add("online");
    const liveCount = healthRes.hub_bridge.liveProviders || 0;
    hubText.textContent = liveCount > 0 ? `Hub Live (${liveCount} providers)` : "Hub Online (Demo Sandbox)";
    document.getElementById("kpiHubMode").textContent = liveCount > 0 ? "Hub Live API" : "Hub Demo Sandbox";
  } else {
    hubText.textContent = "Hub Offline (Local Core)";
    document.getElementById("kpiHubMode").textContent = "Local Fallback";
  }
  document.getElementById("kpiSkills").textContent = `${skillRes.installed_count || 0} Local`;

  state.catalog = catRes.items || [];
  state.demos = catRes.demos || [];
  state.platforms = catRes.platforms || [];
  state.brands = brandRes.brands || [];

  const catSel = document.getElementById("catalogSelect");
  catSel.innerHTML = state.catalog.map((i) => `<option value="${esc(i.offer_id)}">${esc(i.offer_id)} — ${esc(i.product_title)} (${esc(i.offers[0].seller)})</option>`).join("");
  catSel.addEventListener("change", () => {
    const found = state.catalog.find((i) => i.offer_id === catSel.value);
    if (found) loadProductIntoForm(found);
  });

  renderBrandOptions();
  document.getElementById("inpBrand").addEventListener("change", renderBrandPreview);
  renderBrandPreview();

  const pfBox = document.getElementById("platformCheckboxes");
  const defaultChecked = new Set(["TikTok", "Facebook", "Instagram", "Shopee"]);
  pfBox.innerHTML = state.platforms.map((pf) => `
    <label class="chip">
      <input type="checkbox" class="pf-check" value="${esc(pf)}" ${defaultChecked.has(pf) ? "checked" : ""} />
      <span>${esc(pf)}</span>
    </label>
  `).join("");

  const demoBox = document.getElementById("demoCards");
  demoBox.innerHTML = state.demos.map((d) => `
    <div class="demo-card">
      <h4>${esc(d.title)}</h4>
      <p class="muted">${esc(d.description)}</p>
      <button class="btn btn-primary run-demo-btn" data-demo="${esc(d.id)}">Chạy Demo này</button>
    </div>
  `).join("");

  document.querySelectorAll(".run-demo-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const demo = state.demos.find((d) => d.id === btn.dataset.demo);
      if (!demo) return;
      const baseItem = state.catalog.find((c) => c.offer_id === demo.payload.offer_ref) || state.catalog[0];
      loadProductIntoForm(baseItem);
      if (typeof demo.payload.stock_override === "number") {
        document.getElementById("inpStock").value = demo.payload.stock_override;
      }
      document.getElementById("inpCaseId").value = demo.payload.case_id;
      document.getElementById("inpRequest").value = demo.payload.request;
      document.getElementById("inpBrand").value = demo.payload.brand_id || "nefer-standard";
      document.getElementById("chkVisual").checked = Boolean(demo.payload.include_visual);
      document.getElementById("chkVideo").checked = Boolean(demo.payload.include_video);
      document.getElementById("chkCampaign").checked = Boolean(demo.payload.include_campaign_plan);
      if (demo.payload.video_duration_sec) {
        document.getElementById("inpVideoDuration").value = String(demo.payload.video_duration_sec);
      }
      const pSet = new Set(demo.payload.platforms || []);
      document.querySelectorAll(".pf-check").forEach((c) => { c.checked = pSet.has(c.value); });
      renderBrandPreview();
      await executeRun();
      switchView("content");
    });
  });

  if (state.catalog[0]) {
    loadProductIntoForm(state.catalog[0]);
    await validateProductForm();
  }
  await loadOfferComparison();
}

document.getElementById("validateProductBtn").addEventListener("click", validateProductForm);
document.getElementById("quickRunBtn").addEventListener("click", () => executeRun().then(() => switchView("content")));
document.getElementById("runCampaignBtn").addEventListener("click", () => executeRun().then(() => switchView("content")));
document.getElementById("runBenchmarkTopBtn").addEventListener("click", runFullBenchmark);
document.getElementById("runBenchmarkBtn").addEventListener("click", runFullBenchmark);

document.getElementById("fetchUrlBtn").addEventListener("click", async () => {
  const url = document.getElementById("inpProductUrl").value.trim();
  if (!url) return showToast("Vui lòng nhập URL sản phẩm");
  const res = await fetch("/api/products/from-url", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  const data = await res.json();
  if (data.ok && data.data) {
    loadProductIntoForm(data.data);
    await validateProductForm();
    showToast("Đã trích xuất thông tin từ URL");
  } else {
    showToast(data.error || "Không trích xuất được URL");
  }
});

document.getElementById("saveBrandBtn").addEventListener("click", async () => {
  const brand_id = document.getElementById("newBrandId").value.trim();
  const name = document.getElementById("newBrandName").value.trim();
  const tone_of_voice = document.getElementById("newBrandTone").value.trim();
  const preferred_vocabulary = document.getElementById("newBrandPref").value.split(",").map((s) => s.trim()).filter(Boolean);
  const forbidden_vocabulary = document.getElementById("newBrandForb").value.split(",").map((s) => s.trim()).filter(Boolean);
  const res = await fetch("/api/brands", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ brand_id, name, tone_of_voice, preferred_vocabulary, forbidden_vocabulary }),
  });
  const data = await res.json();
  if (data.ok) {
    const listRes = await fetch("/api/brands").then((r) => r.json());
    state.brands = listRes.brands || [];
    renderBrandOptions();
    document.getElementById("inpBrand").value = data.brand.brand_id;
    renderBrandPreview();
    showToast(`Đã lưu Brand DNA: ${data.brand.name}`);
  } else {
    showToast(data.error || "Không lưu được Brand DNA");
  }
});

document.getElementById("simulateOutOfStockBtn").addEventListener("click", async () => {
  document.getElementById("inpStock").value = 0;
  document.getElementById("inpCaseId").value = "DEMO-6-OOS";
  document.getElementById("inpRequest").value = "Kêu gọi mua ngay khi tồn kho vừa thay đổi về 0.";
  await validateProductForm();
  await executeRun();
  switchView("quality");
});

document.getElementById("simulatePriceChangeBtn").addEventListener("click", async () => {
  const cur = Number(document.getElementById("inpItemVnd").value || 0);
  document.getElementById("inpItemVnd").value = cur + 30000;
  document.getElementById("inpCaseId").value = "DEMO-6-PRICE";
  await validateProductForm();
  await executeRun();
  switchView("content");
});

document.getElementById("compareBrandsBtn").addEventListener("click", async () => {
  const payload = buildCurrentPayload();
  payload.brand_a = "nefer-minimal";
  payload.brand_b = "nefer-vibrant";
  const res = await fetch("/api/content/compare-brands", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  document.getElementById("brandCompareResult").innerHTML = `
    <div class="split-2">
      <div class="summary-box">
        <span class="badge badge-info">Brand A: Nefer Minimalist Studio</span>
        <p><strong>Title:</strong> ${esc(data.brand_a.output.listing_title)}</p>
        <p><strong>Ad A:</strong> ${esc(data.brand_a.output.ad_A)}</p>
      </div>
      <div class="summary-box">
        <span class="badge badge-info">Brand B: Nefer GenZ Pop</span>
        <p><strong>Title:</strong> ${esc(data.brand_b.output.listing_title)}</p>
        <p><strong>Ad A:</strong> ${esc(data.brand_b.output.ad_A)}</p>
      </div>
    </div>
  `;
  showToast("Đã so sánh 2 thương hiệu");
});

document.getElementById("productFileInput").addEventListener("change", async (ev) => {
  const file = ev.target.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch("/api/products/upload", { method: "POST", body: fd });
  const data = await res.json();
  if (data.ok && data.data) {
    loadProductIntoForm(data.data);
    await validateProductForm();
    showToast(`Đã nạp file ${file.name}`);
  } else {
    showToast(data.error || "Không đọc được file.");
  }
});

document.querySelectorAll("[data-export]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    if (!state.latestResult) {
      return showToast("Vui lòng chạy ít nhất một tác vụ trước khi xuất file.");
    }
    const fmt = btn.dataset.export;
    const res = await fetch(`/api/export/${fmt}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ result: state.latestResult }),
    });
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${state.latestResult.case_id || "nefer"}.${fmt}`;
    a.click();
    URL.revokeObjectURL(url);
    showToast(`Đã tải xuống ${fmt.toUpperCase()}`);
  });
});

init();
