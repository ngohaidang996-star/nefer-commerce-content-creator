/* NEFER AI CONTENT STUDIO — Main SaaS Controller */
(() => {
  const { esc, icon, badge, emptyState, skeletonCards, toast, copyText, openModal, closeModal } = window.NeferUI;

  const state = {
    catalog: [],
    brands: [],
    demos: [],
    platforms: [],
    skillsData: null,
    intelData: null,
    knowledgeItems: [],
    agentsOrg: null,
    observability: null,
    latestResult: null,
    latestBaseline: null,
    latestTaskId: null,
    isRunning: false,
  };

  const VIEW_META = {
    dashboard: ["Overview Dashboard", "Trạng thái hệ thống thực tế, cảnh báo cần xử lý và hành động tiếp theo"],
    studio: ["AI Content Studio", "Workflow 10 bước: Sản phẩm → Chiến dịch → Tạo nội dung → Chỉnh sửa → Kiểm chứng & Xuất file"],
    innovation: ["Innovation Lab", "Debate War Room, What-If Simulator, Red-Team Attack Lab & Persona X-Ray trên pipeline thật"],
    agents: ["Agent Organization", "Quản lý 6 NEFER Agents & 10 Hub Bridge Agents kèm Learning Profile và hiệu suất"],
    intelligence: ["AI Intelligence Center", "Market Trends, Model Radar, Skills Radar, Competitor Radar & Improvement Recommendations"],
    skills: ["Skills Library", "Quản lý 45 Local Skills (chỉ đọc) & Đề xuất cài đặt an toàn có Rollback"],
    knowledge: ["Knowledge Center", "Kho tri thức 10 lĩnh vực có nguồn, phiên bản (versioning) và rollback"],
    workflow: ["Workflow & Automation", "Theo dõi Execution Traces, Feedback và Research Scheduler thực tế"],
    settings: ["Settings & Integrations", "Quản lý Providers, Hub Bridge, Antigravity Bridge, GitHub & Giao diện (che secrets)"],
  };

  function initIconsAndTheme() {
    document.querySelectorAll("[data-icon]").forEach((el) => {
      el.innerHTML = icon(el.dataset.icon);
    });
    document.getElementById("mobileMenuBtn").innerHTML = icon("menu");
    const savedTheme = localStorage.getItem("nefer_theme") || "light";
    document.documentElement.setAttribute("data-theme", savedTheme);
  }

  function setTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("nefer_theme", theme);
    toast(`Đã chuyển sang ${theme === "dark" ? "Dark Mode" : "Light Mode"}`);
  }

  function switchView(view) {
    document.querySelectorAll(".nav-item").forEach((b) => {
      const active = b.dataset.view === view;
      b.classList.toggle("active", active);
      if (active) b.setAttribute("aria-current", "page");
      else b.removeAttribute("aria-current");
    });
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === `view-${view}`));
    const [t, s] = VIEW_META[view] || VIEW_META.dashboard;
    document.getElementById("pageTitle").textContent = t;
    document.getElementById("pageSubtitle").textContent = s;
    document.getElementById("sidebar").classList.remove("open");
    document.getElementById("sidebarBackdrop").classList.remove("open");
    window.scrollTo({ top: 0, behavior: "instant" });

    if (view === "agents") loadAgentsOrg();
    if (view === "intelligence") loadIntelligenceCenter();
    if (view === "skills") loadSkillsLibrary();
    if (view === "knowledge") loadKnowledgeCenter();
    if (view === "workflow") loadWorkflowAndObservability();
    if (view === "settings") loadSettings();
  }

  function switchStudioTab(tabKey) {
    document.querySelectorAll("[data-studio-tab]").forEach((b) => b.classList.toggle("active", b.dataset.studioTab === tabKey));
    document.querySelectorAll('[id^="studio-tab-"]').forEach((p) => p.classList.toggle("active", p.id === `studio-tab-${tabKey}`));
    const stepMap = { setup: 1, content: 4, creative: 4, compliance: 5 };
    const activeNum = stepMap[tabKey] || 1;
    document.querySelectorAll("#studioStepper .step-pill").forEach((el) => {
      const n = Number(el.dataset.step);
      el.classList.toggle("done", n < activeNum);
      el.classList.toggle("active", n === activeNum);
    });
  }

  function switchIntelTab(tabKey) {
    document.querySelectorAll("[data-intel-tab]").forEach((b) => b.classList.toggle("active", b.dataset.intelTab === tabKey));
    document.querySelectorAll('[id^="intel-tab-"]').forEach((p) => p.classList.toggle("active", p.id === `intel-tab-${tabKey}`));
  }

  function buildCurrentPayload() {
    let attrs = {};
    try { attrs = JSON.parse(document.getElementById("inpAttributes").value || "{}"); } catch { attrs = {}; }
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
        offers: [{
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
        }],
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
    if (item.brief) document.getElementById("inpRequest").value = item.brief;
  }

  async function validateProductForm() {
    const payload = buildCurrentPayload();
    const res = await fetch("/api/products/validate", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload.data),
    });
    const v = await res.json();
    const box = document.getElementById("productValidationBox");
    if (!v.ok) {
      box.innerHTML = `${badge("Thiếu dữ liệu", "danger")}<p>Trường thiếu: ${esc(v.missing_fields.join(", "))}</p>`;
      return;
    }
    const p = v.pricing;
    box.innerHTML = `
      ${badge(v.out_of_stock ? "Hết hàng (Stock = 0)" : `Hợp lệ — Tồn kho: ${v.effective_stock}`, v.out_of_stock ? "danger" : "ok")}
      <p style="margin:6px 0 2px;"><strong>Chào bán:</strong> ${esc(v.offer.id)} (${esc(v.offer.seller)}) | <strong>Ngành:</strong> ${esc(v.offer.category)}</p>
      <p class="tabular" style="margin:0;"><strong>Tổng thanh toán tất định:</strong> ${p.item_vnd.toLocaleString("vi-VN")}đ + ${p.shipping_vnd.toLocaleString("vi-VN")}đ = <strong>${p.computed_delivered_vnd.toLocaleString("vi-VN")}đ</strong> (${esc(p.destination)})</p>
      ${v.warnings.length ? `<p class="muted" style="margin:6px 0 0;">Cảnh báo: ${esc(v.warnings.join(" "))}</p>` : ""}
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
              <td class="nowrap tabular">${Number(r.delivered_vnd).toLocaleString("vi-VN")}đ</td>
              <td class="nowrap tabular">${r.stock}</td>
              <td>${badge(r.reason, r.eligible ? "ok" : "danger")}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  }

  async function executeRun(customPayload = null) {
    const payload = customPayload || buildCurrentPayload();
    state.isRunning = true;
    const stBadge = document.getElementById("activeStatusBadge");
    stBadge.textContent = "Running...";
    stBadge.className = "badge badge-warn";
    const runBtn = document.getElementById("runCampaignBtn");
    runBtn.disabled = true;

    try {
      const res = await fetch("/api/content/generate", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const data = await res.json();
      state.latestResult = data.result;
      state.latestBaseline = data.baseline;
      state.latestTaskId = data.task_id;
      renderAllStudioResults();
      await Promise.all([loadDashboard(), loadHistory()]);
      toast(`Hoàn tất ${data.result.case_id} (${data.result.status})`);
    } catch (err) {
      toast("Lỗi kết nối khi chạy Content Creator Agent");
      stBadge.textContent = "Error";
      stBadge.className = "badge badge-danger";
    } finally {
      state.isRunning = false;
      runBtn.disabled = false;
    }
  }

  function renderAllStudioResults() {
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
      banner.innerHTML = `<div><strong>Cần bổ sung dữ liệu:</strong> ${esc(r.decision)}</div><button class="btn btn-outline btn-xs" id="fixMissingBtn">Điền dữ liệu ngay</button>`;
      document.getElementById("fixMissingBtn").addEventListener("click", () => { switchView("studio"); switchStudioTab("setup"); });
    } else {
      banner.classList.add("hidden");
    }

    // Content Tab
    const brandName = (trace.brand_dna_used && trace.brand_dna_used.name) || "Nefer";
    document.getElementById("contentBrandBadge").textContent = `Brand: ${brandName}`;
    const abRat = out.ab_rationale || {};
    document.getElementById("contentOutputBox").innerHTML = `
      <div class="sub-card">
        <p style="margin:0 0 8px;"><strong>Quyết định:</strong> ${esc(r.decision)} | <strong>Knowledge đã truy xuất:</strong> ${(trace.knowledge_retrieved || []).length} tài liệu</p>
        <div class="form-grid">
          <label class="full">Tiêu đề sản phẩm <input id="editListingTitle" value="${esc(out.listing_title || "")}" /></label>
          <label class="full">Mô tả sản phẩm <textarea id="editListingDesc" rows="2">${esc(out.listing_description || "")}</textarea></label>
        </div>
      </div>
      <div class="grid-2" style="margin-top:12px;">
        <div class="sub-card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            ${badge("Mẫu A — Thuộc tính / Lợi ích", "info")}
            <button class="btn btn-outline btn-xs" id="copyAdABtn">Copy Mẫu A</button>
          </div>
          <textarea id="editAdA" rows="3" style="margin-top:8px;">${esc(out.ad_A || "")}</textarea>
          <p class="muted" style="margin:6px 0 0;"><strong>Đối tượng:</strong> ${esc(abRat.version_A_target || "")}</p>
        </div>
        <div class="sub-card">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            ${badge("Mẫu B — Tổng giá giao vùng nhận", "info")}
            <button class="btn btn-outline btn-xs" id="copyAdBBtn">Copy Mẫu B</button>
          </div>
          <textarea id="editAdB" rows="3" style="margin-top:8px;">${esc(out.ad_B || "")}</textarea>
          <p class="muted" style="margin:6px 0 0;"><strong>Đối tượng:</strong> ${esc(abRat.version_B_target || "")}</p>
        </div>
      </div>
      <div class="btn-row">
        <button class="btn btn-primary btn-sm" id="reauditBtn">Rà soát lại bản sửa bằng Brand Guardian</button>
        <span class="muted">${esc(abRat.hypothesis || "")}</span>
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
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      const reData = await resp.json();
      if (reData.ok) {
        state.latestResult.status = reData.status;
        state.latestResult.decision = reData.decision;
        state.latestResult.output = reData.output;
        renderAllStudioResults();
        toast(`Brand Guardian đã rà soát lại: ${reData.output.blocked_claims.length} vi phạm bị chặn`);
      }
    });

    const pvs = out.platform_versions || [];
    document.getElementById("platformVersionsGrid").innerHTML = pvs.length
      ? pvs.map((p, idx) => `
          <div class="sub-card">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <h4>${esc(p.platform)}</h4>
              <button class="btn btn-outline btn-xs copy-pf-btn" data-idx="${idx}">Copy</button>
            </div>
            ${badge(p.format, "neutral")}
            <pre style="white-space:pre-wrap;font-family:inherit;font-size:12.5px;margin:8px 0;">${esc(p.copy)}</pre>
            <div class="muted">${esc(p.localization_note || "")}</div>
          </div>
        `).join("")
      : emptyState("Chưa có phiên bản nền tảng", "Chọn ít nhất 1 nền tảng và chạy Content Creator Agent.");
    document.querySelectorAll(".copy-pf-btn").forEach((b) => {
      b.addEventListener("click", () => { const p = pvs[Number(b.dataset.idx)]; if (p) copyText(p.copy, p.platform); });
    });

    const cp = out.campaign_plan;
    document.getElementById("campaignPlanBox").innerHTML = cp ? `
      <div class="sub-card">
        <strong>Campaign Calendar:</strong> ${esc(cp.campaign_concept)} — <em>${esc(cp.key_message)}</em>
        <div class="table-scroll" style="margin-top:8px;">
          <table><thead><tr><th>Ngày</th><th>Kênh</th><th>Tài sản triển khai</th></tr></thead>
          <tbody>${(cp.content_calendar || []).map((c) => `<tr><td>${esc(c.day)}</td><td>${esc(c.channel)}</td><td>${esc(c.asset)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>` : "";

    // Creative Tab
    const vb = out.visual_brief;
    const asset = out.generated_asset;
    document.getElementById("visualAssetModeBadge").textContent = vb ? `${vb.asset_status} (${vb.aspect_ratio})` : "Chưa bật";
    document.getElementById("visualCreativeBox").innerHTML = vb ? `
      <p><strong>Concept:</strong> ${esc(vb.concept)}</p>
      <p><strong>Hướng thiết kế:</strong> ${esc(vb.design_direction)}</p>
      <div class="swatches-row"><strong>Bảng màu:</strong>${(vb.color_palette || []).map((hex) => `<span class="swatch-chip"><span class="swatch-dot" style="background:${esc(hex)}"></span>${esc(hex)}</span>`).join("")}</div>
      <div style="display:flex;justify-content:space-between;align-items:center;"><strong>Image Prompt:</strong><button class="btn btn-outline btn-xs" id="copyPromptBtn">Copy Prompt</button></div>
      <div class="sub-card" style="margin-top:6px;">${esc(out.image_prompt || "")}</div>
      ${asset && asset.data_url ? `<img class="wireframe-img" src="${asset.data_url}" alt="Creative Wireframe Preview" />` : ""}
      <p class="muted">${esc(vb.status_note || "")}</p>
    ` : emptyState("Visual Designer chưa bật", "Bật Visual Designer ở tab Sản phẩm & Chiến dịch để tạo brief và wireframe.");
    if (vb) document.getElementById("copyPromptBtn").addEventListener("click", () => copyText(out.image_prompt, "Image Prompt"));

    const sb = out.video_storyboard;
    document.getElementById("videoDurationBadge").textContent = sb ? `${sb.total_duration_sec}s (${(sb.scenes || []).length} cảnh)` : "Chưa bật";
    document.getElementById("videoStoryboardBox").innerHTML = sb ? `
      <p><strong>Concept:</strong> ${esc(sb.concept)}</p>
      <p><strong>Hook:</strong> ${esc(sb.hook)}</p>
      ${(sb.scenes || []).map((s) => `
        <div class="callout-row">
          <strong>Cảnh ${s.scene} (${s.duration_sec}s)</strong> — <span class="muted">${esc(s.shot_type)}</span>
          <div><strong>Hình ảnh:</strong> ${esc(s.visual_direction)}</div>
          <div><strong>Voice-over:</strong> ${esc(s.voice_over)}</div>
          <div><strong>On-screen text:</strong> <code>${esc(s.on_screen_text)}</code></div>
        </div>
      `).join("")}
      <p><strong>CTA cuối:</strong> ${esc(sb.cta)}</p>
    ` : emptyState("Video Scriptwriter chưa bật", "Bật Video Scriptwriter để tạo bảng phân cảnh video 15s/30s/60s.");

    const mc = trace.market_context;
    document.getElementById("marketContextBox").innerHTML = mc ? `
      <p><strong>Ngành:</strong> ${esc(mc.category)} | ${badge(mc.provenance.verification_status, "warn")} — ${esc(mc.brand_alignment_note)}</p>
      <div class="grid-2">
        <div class="sub-card">
          <strong>Xu hướng phù hợp:</strong><ul>${(mc.accepted_trends || []).map((t) => `<li><strong>${esc(t.angle)}</strong> — ${esc(t.reason)}</li>`).join("")}</ul>
          <strong>Xu hướng bị loại:</strong><ul>${(mc.rejected_trends || []).map((t) => `<li><strong>${esc(t.angle)}</strong> — ${esc(t.reason)}</li>`).join("")}</ul>
        </div>
        <div class="sub-card table-scroll">
          <strong>So sánh đối thủ:</strong>
          <table><thead><tr><th>Công cụ</th><th>Điểm mạnh</th><th>Khoảng trống</th></tr></thead>
          <tbody>${(mc.competitive_benchmark || []).map((c) => `<tr><td><strong>${esc(c.tool)}</strong></td><td>${esc(c.strength)}</td><td>${esc(c.gap)}</td></tr>`).join("")}</tbody></table>
        </div>
      </div>
    ` : "";

    // Compliance Tab
    const claims = out.claims_and_sources || [];
    const blocked = out.blocked_claims || [];
    document.getElementById("complianceBox").innerHTML = `
      <p><strong>Handoff tới:</strong> ${badge(r.handoff_to || "N/A", "info")}</p>
      <h4>Tuyên bố đã xác minh (${claims.length})</h4>
      ${claims.map((c) => `<div class="callout-row ok"><strong>${esc(c.claim)}:</strong> ${esc(typeof c.value === "object" ? JSON.stringify(c.value) : c.value)}<div class="muted">Nguồn: <code>${esc(c.source)}</code></div></div>`).join("")}
      <h4>Tuyên bố bị chặn (${blocked.length})</h4>
      ${blocked.length ? blocked.map((b) => `<div class="callout-row danger"><strong>${esc(b.claim)}</strong> ${badge(b.category, "danger")}<div>Lý do: ${esc(b.reason)}</div><div>Thay thế an toàn: ${esc(b.replacement)}</div></div>`).join("") : '<p class="muted">Không có tuyên bố vi phạm nào bị chặn.</p>'}
    `;

    const qa = out.quality_assessment;
    const baseline = state.latestBaseline;
    document.getElementById("qualityScoreBox").innerHTML = qa ? `
      <h3 class="tabular" style="margin-top:0;">Điểm tổng hợp: ${qa.overall_score}/100 ${badge(qa.rubric_version, "neutral")}</h3>
      ${Object.entries(qa.dimensions || {}).map(([k, v]) => `
        <div>
          <div style="display:flex;justify-content:space-between;font-size:12.5px;"><strong>${esc(k)}</strong><span class="tabular">${v.score}/100</span></div>
          <div class="score-bar"><div class="score-fill" style="width:${v.score}%"></div></div>
          <div class="muted" style="margin-bottom:6px;">${esc(v.reason)}</div>
        </div>
      `).join("")}
      ${baseline ? `<div class="divider"></div><div class="sub-card"><strong>Single-Prompt Baseline (đối chiếu):</strong><p style="margin:4px 0 0;">${esc((baseline.output || {}).ad_A || "")}</p></div>` : ""}
    ` : "";

    document.getElementById("jsonContractPreview").textContent = JSON.stringify(r, null, 2);
  }

  async function loadDashboard() {
    const [health, obs, intel, skills] = await Promise.all([
      fetch("/api/health").then((r) => r.json()),
      fetch("/api/observability").then((r) => r.json()),
      fetch("/api/intelligence/overview").then((r) => r.json()),
      fetch("/api/skills").then((r) => r.json()),
    ]);

    const hubPill = document.getElementById("hubStatusPill");
    const hubText = document.getElementById("hubStatusText");
    const hubOk = Boolean(health.hub_bridge && health.hub_bridge.ok);
    const liveCount = Number((health.hub_bridge && health.hub_bridge.liveProviders) || 0);
    hubPill.classList.toggle("online", hubOk);
    hubText.textContent = hubOk ? (liveCount > 0 ? `Hub Live (${liveCount} providers)` : "Hub Online (Demo Sandbox)") : "Hub Offline (Local Core)";

    const s = obs.summary || {};
    const mkt = intel.market_overview || {};
    const pendingRecs = (intel.recommendations || []).filter((x) => x.status === "pending");

    document.getElementById("dashboardKpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">AI Agents Sẵn Sàng</div><div class="kpi-value">6 + 10</div><div class="kpi-sub">6 NEFER + 10 Hub Bridge</div></div>
      <div class="kpi-card"><div class="kpi-label">Nội dung đã tạo (DB)</div><div class="kpi-value">${s.total_runs || 0}</div><div class="kpi-sub">${s.has_data ? `Success rate: ${s.task_success_rate}%` : "Chưa có dữ liệu chạy"}</div></div>
      <div class="kpi-card"><div class="kpi-label">Chất lượng trung bình</div><div class="kpi-value">${s.avg_quality_score !== null && s.avg_quality_score !== undefined ? `${s.avg_quality_score}/100` : "—"}</div><div class="kpi-sub">Tuyên bố đã chặn: ${s.total_blocked_claims || 0}</div></div>
      <div class="kpi-card"><div class="kpi-label">Model Providers</div><div class="kpi-value">${liveCount} Live</div><div class="kpi-sub">${hubOk ? "Hub Bridge Connected (Demo Sandbox)" : "Hub Offline"}</div></div>
      <div class="kpi-card"><div class="kpi-label">Skills &amp; Knowledge</div><div class="kpi-value">${skills.installed_count || 0} / ${mkt.total_knowledge || 0}</div><div class="kpi-sub">Skills local / Knowledge Base</div></div>
    `;

    document.getElementById("dashHubBadge").textContent = hubOk ? (liveCount > 0 ? "Live Models" : "Demo Sandbox") : "Offline Fallback";
    document.getElementById("dashThreeQuestions").innerHTML = `
      <div class="callout-row ok">
        <strong>1. Hệ thống đang hoạt động thế nào?</strong>
        <div>Orchestrator &amp; 5 Sub-Agents sẵn sàng; Hub Bridge ${hubOk ? "đang kết nối tại 127.0.0.1:3456" : "đang offline (dùng local fallback)"}; đã lưu ${s.total_runs || 0} lượt chạy vào SQLite.</div>
      </div>
      <div class="callout-row ${liveCount === 0 ? "" : "ok"}">
        <strong>2. Vấn đề nào cần chú ý?</strong>
        <div>${liveCount === 0 ? "Hiện có 0 Live API Provider key nên Hub chạy chế độ Demo Sandbox và tạo ảnh ở chế độ brief_only." : "Các provider live đã sẵn sàng."} Có ${pendingRecs.length} đề xuất cải tiến đang chờ duyệt.</div>
      </div>
      <div class="callout-row">
        <strong>3. Hành động tiếp theo gợi ý:</strong>
        <div>Chạy thử <strong>DEMO 1</strong> bên dưới, kiểm tra <strong>Improvement Recommendations</strong> tại Intelligence Center, hoặc cấu hình Live API key ở Settings.</div>
      </div>
    `;

    document.getElementById("dashRecommendations").innerHTML = pendingRecs.length
      ? pendingRecs.slice(0, 3).map((rec) => `
          <div class="sub-card" style="margin-bottom:8px;">
            <div style="display:flex;justify-content:space-between;gap:8px;align-items:center;">
              <strong>${esc(rec.title)}</strong>
              ${badge(`${rec.impact_tier} Impact`, rec.impact_tier === "High" ? "danger" : rec.impact_tier === "Medium" ? "warn" : "info")}
            </div>
            <p class="muted" style="margin:4px 0 0;">${esc(rec.current_problem)}</p>
          </div>
        `).join("")
      : emptyState("Không còn đề xuất chờ duyệt", "Tất cả đề xuất cải tiến đã được xử lý.");
  }

  async function loadHistory() {
    const res = await fetch("/api/history").then((r) => r.json());
    const h = res.history || [];
    const wrap = document.getElementById("historyTableWrap");
    if (!h.length) {
      wrap.innerHTML = emptyState("Chưa có lượt chạy nào", "Chọn một kịch bản DEMO 1–6 bên trên hoặc mở AI Content Studio để bắt đầu.");
      return;
    }
    wrap.innerHTML = `
      <div class="table-scroll">
        <table>
          <thead><tr><th>Task ID</th><th>Case</th><th>Sản phẩm</th><th>Brand</th><th>Status</th><th>Bị chặn</th><th>Điểm</th><th>Latency</th><th></th></tr></thead>
          <tbody>
            ${h.map((item) => `
              <tr>
                <td class="mono nowrap">${esc(item.task_id)}</td>
                <td class="nowrap"><strong>${esc(item.case_id)}</strong></td>
                <td>${esc(item.product_title)}</td>
                <td class="nowrap">${esc(item.brand_id)}</td>
                <td class="nowrap">${badge(item.status, item.status === "blocked" ? "danger" : "ok")}</td>
                <td class="tabular">${item.blocked_count}</td>
                <td class="tabular">${item.quality_score ?? "—"}</td>
                <td class="tabular nowrap">${item.elapsed_ms ?? "—"} ms</td>
                <td class="nowrap"><button class="btn btn-outline btn-xs inspect-trace-btn" data-task="${esc(item.task_id)}">Xem Trace</button></td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    `;
    document.querySelectorAll(".inspect-trace-btn").forEach((b) => {
      b.addEventListener("click", () => openTraceModal(b.dataset.task));
    });
  }

  async function openTraceModal(taskId) {
    const res = await fetch(`/api/traces/${encodeURIComponent(taskId)}`).then((r) => r.json());
    if (!res.ok) return toast("Không tìm thấy trace");
    const t = res.trace;
    openModal(`Execution Trace — ${t.task_id}`, `
      <p><strong>Case:</strong> ${esc(t.case_id)} | <strong>Model:</strong> ${esc(t.model_used)} | <strong>Latency:</strong> ${t.latency_ms} ms</p>
      <p><strong>Skills:</strong> ${esc((t.skills_retrieved || []).join(", "))} | <strong>Tools:</strong> ${esc((t.tools_used || []).join(", "))}</p>
      <h4>Các bước thực thi</h4>
      ${(t.step_results || []).map((s) => `<div class="callout-row ok"><strong>${esc(s.sub_agent)}</strong> (${s.duration_ms} ms) — ${esc(s.summary)}</div>`).join("")}
      <div class="divider"></div>
      <h4>Gửi Feedback để Continuous Improvement học hỏi</h4>
      <div class="btn-row">
        <select id="fbRatingSelect" class="input-inline"><option value="5">5 - Xuất sắc</option><option value="4">4 - Tốt</option><option value="3">3 - Khá</option><option value="2">2 - Chưa đạt (tạo đề xuất sửa)</option><option value="1">1 - Lỗi (tạo đề xuất P0)</option></select>
        <input id="fbNoteInput" placeholder="Nhận xét chi tiết..." style="flex:1;" />
        <button class="btn btn-primary btn-sm" id="submitFeedbackBtn">Gửi Feedback</button>
      </div>
    `);
    document.getElementById("submitFeedbackBtn").addEventListener("click", async () => {
      const rating = Number(document.getElementById("fbRatingSelect").value);
      const note = document.getElementById("fbNoteInput").value;
      const r = await fetch(`/api/traces/${encodeURIComponent(taskId)}/feedback`, {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ rating, note }),
      }).then((x) => x.json());
      if (r.ok) {
        toast("Đã lưu feedback vào Observability & Learning Loop");
        closeModal();
        loadHistory();
      }
    });
  }

  async function loadAgentsOrg() {
    document.getElementById("neferAgentsGrid").innerHTML = skeletonCards(3);
    const data = await fetch("/api/agents/organization").then((r) => r.json());
    state.agentsOrg = data;
    document.getElementById("hubOrgBadge").textContent = data.hub_offline ? "Hub Offline" : `${(data.hub_agents || []).length} Hub Agents`;

    document.getElementById("neferAgentsGrid").innerHTML = (data.nefer_agents || []).map((ag, idx) => `
      <div class="sub-card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h4>${esc(ag.name)}</h4>
          ${badge(ag.status, "neutral")}
        </div>
        <div class="muted">${esc(ag.role)}</div>
        <p style="font-size:12.5px;margin:8px 0;">${esc(ag.description)}</p>
        <div class="muted tabular">Runs: ${ag.runs_count} | Avg: ${ag.avg_latency_ms} ms | KB: ${ag.learned_knowledge_count} mục</div>
        <div class="btn-row"><button class="btn btn-outline btn-xs agent-detail-btn" data-idx="${idx}">Xem hồ sơ Agent</button></div>
      </div>
    `).join("");

    document.querySelectorAll(".agent-detail-btn").forEach((b) => {
      b.addEventListener("click", () => {
        const ag = data.nefer_agents[Number(b.dataset.idx)];
        const lp = ag.learning_profile || {};
        openModal(`Agent Profile — ${ag.display_name}`, `
          <p><strong>Vai trò:</strong> ${esc(ag.role)} | <strong>Prompt Version:</strong> ${badge(ag.prompt_version, "info")}</p>
          <p><strong>Model:</strong> ${esc(ag.model)} | <strong>Trạng thái:</strong> ${badge(ag.status, "neutral")}</p>
          <p><strong>Skills kết nối:</strong> ${esc((ag.skills || []).join(", "))}</p>
          <p><strong>Tools được cấp quyền:</strong> <code>${esc((ag.tools || []).join(", "))}</code></p>
          <p class="tabular"><strong>Hiệu suất:</strong> ${ag.runs_count} lượt chạy | Avg ${ag.avg_latency_ms} ms | Cost $${ag.cost_usd} | Quality Avg ${ag.quality_score ?? "—"}</p>
          <div class="sub-card"><strong>System Instruction:</strong><p class="muted" style="margin:4px 0 0;">${esc(ag.prompt_preview)}</p></div>
          <div class="sub-card" style="margin-top:10px;">
            <strong>Learning Profile (${ag.learned_knowledge_count} kiến thức đã học):</strong>
            <ul>${(lp.learning_topics || []).map((t) => `<li>${esc(t)}</li>`).join("")}</ul>
          </div>
        `);
      });
    });

    document.getElementById("hubAgentsGrid").innerHTML = (data.hub_agents || []).map((ha) => `
      <div class="sub-card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h4>${esc(ha.code)} — ${esc(ha.name)}</h4>
          ${badge(ha.status || "idle", "neutral")}
        </div>
        <div class="muted">${esc(ha.roleTitle)}</div>
        <div class="muted" style="margin-top:6px;">Provider: <code>${esc(ha.providerId)} / ${esc(ha.model)}</code></div>
      </div>
    `).join("") || emptyState("Hub Offline", "Khởi chạy Hub tại 127.0.0.1:3456 để xem 10 Hub Agents.");
  }

  async function loadIntelligenceCenter() {
    const data = await fetch("/api/intelligence/overview").then((r) => r.json());
    state.intelData = data;

    document.getElementById("learningPipelineFlow").innerHTML = (data.pipeline_stages || [])
      .map((st, idx) => `<span class="pipe-node active">${idx + 1}. ${esc(st)}</span>${idx < data.pipeline_stages.length - 1 ? '<span class="pipe-arrow">→</span>' : ""}`)
      .join("");

    const m = data.market_overview || {};
    document.getElementById("intelMarketBox").innerHTML = `
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">Kiến thức đã thu thập</div><div class="kpi-value">${m.total_knowledge || 0}</div><div class="kpi-sub">${m.verified_or_applied || 0} verified/applied</div></div>
        <div class="kpi-card"><div class="kpi-label">Official SDKs Tracked</div><div class="kpi-value">${(m.tracked_sdks || []).length}</div><div class="kpi-sub">Từ global-ai-intelligence</div></div>
        <div class="kpi-card"><div class="kpi-label">GitHub Repos Monitored</div><div class="kpi-value">${(m.tracked_repos || []).length}</div><div class="kpi-sub">LangGraph, A2A, ADK, Skills</div></div>
        <div class="kpi-card"><div class="kpi-label">Đề xuất chờ duyệt</div><div class="kpi-value">${m.pending_recommendations || 0}</div><div class="kpi-sub">Yêu cầu Main Owner phê duyệt</div></div>
      </div>
      <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Official SDKs &amp; GitHub Repositories Snapshot (Xác minh từ Monitor)</h2></div>
        <div class="grid-2">
          <div class="table-scroll"><table><thead><tr><th>SDK</th><th>Phiên bản</th><th>Hệ sinh thái</th></tr></thead>
            <tbody>${(m.tracked_sdks || []).map((s) => `<tr><td><strong>${esc(s.package)}</strong></td><td class="mono">${esc(s.version || s.latest || "—")}</td><td>${esc(s.ecosystem)}</td></tr>`).join("")}</tbody></table></div>
          <div class="table-scroll"><table><thead><tr><th>Repository</th><th>Stars</th><th>License</th></tr></thead>
            <tbody>${(m.tracked_repos || []).map((r) => `<tr><td><strong>${esc(r.repo)}</strong></td><td class="tabular">${Number(r.stars || 0).toLocaleString()}</td><td>${esc(r.license)}</td></tr>`).join("")}</tbody></table></div>
        </div>
      </div>
    `;

    const topicSel = document.getElementById("intelTopicFilter");
    if (topicSel.options.length <= 1) {
      topicSel.innerHTML = `<option value="">Tất cả chủ đề</option>${(data.categories || []).map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}`;
    }
    renderDiscoveriesList();

    document.getElementById("intelModelsBox").innerHTML = `
      <div class="panel">
        <div class="panel-header"><h2 class="panel-title">AI Model Radar (Real Hub Provider Telemetry)</h2><span class="badge badge-info">${esc(data.model_radar.source_note)}</span></div>
        <div class="table-scroll"><table><thead><tr><th>Provider</th><th>Giao thức</th><th>Trạng thái</th><th>API Key</th><th>Live Ready</th></tr></thead>
          <tbody>${(data.model_radar.providers || []).map((p) => `
            <tr><td><strong>${esc(p.name)}</strong></td><td>${esc(p.protocol)}</td><td>${badge(p.status, p.liveReady ? "ok" : "warn")}</td><td>${p.hasKey ? "Đã cấu hình" : "Chưa có"}</td><td>${p.liveReady ? "Yes" : "No"}</td></tr>
          `).join("")}</tbody></table></div>
      </div>
    `;

    const sr = data.skills_radar || {};
    document.getElementById("intelSkillsRadarBox").innerHTML = `
      <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Skills Radar — Đánh giá ứng viên từ global-ai-intelligence</h2></div>
        <div class="grid-3">
          ${(sr.evaluated_candidates || []).map((c) => `
            <div class="sub-card">
              <h4>${esc(c.repo)} (${esc(c.slug)})</h4>
              <p class="muted">Score: <strong>${c.evaluation?.totalScore}/100</strong> (${esc(c.evaluation?.tier)}) | Risk: ${c.security?.riskScore}</p>
              <p class="muted">License: ${esc(c.license)} | Stars: ${c.stars} | Dedup: ${esc(c.dedup?.decision)}</p>
            </div>
          `).join("") || emptyState("Chưa có ứng viên mới", "Chạy global-ai-intelligence skill-discovery để cập nhật.")}
        </div>
      </div>
    `;

    document.getElementById("intelCompetitorsBox").innerHTML = `
      <div class="panel">
        <div class="panel-header"><h2 class="panel-title">Competitor Radar</h2></div>
        <div class="table-scroll"><table><thead><tr><th>Đối thủ</th><th>Trọng tâm</th><th>Điểm mạnh</th><th>Điểm yếu</th><th>Cơ hội của NEFER</th></tr></thead>
          <tbody>${(data.competitor_radar || []).map((c) => `
            <tr><td><strong>${esc(c.name)}</strong></td><td>${esc(c.focus)}</td><td>${esc(c.strengths)}</td><td>${esc(c.weaknesses)}</td><td>${esc(c.nefer_edge)}</td></tr>
          `).join("")}</tbody></table></div>
      </div>
    `;

    document.getElementById("intelAgentLearningBox").innerHTML = `
      <div class="grid-3">
        ${(data.agent_learning_progress || []).map((ag) => `
          <div class="panel" style="margin-bottom:0;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <h3 style="margin:0;font-size:14.5px;">${esc(ag.agent)}</h3>
              ${badge(`${ag.verified_count}/${ag.knowledge_count} verified`, "ok")}
            </div>
            <div class="muted">${esc(ag.role)}</div>
            <ul style="padding-left:18px;margin:8px 0;">${(ag.latest_items || []).map((i) => `<li style="font-size:12.5px;">${esc(i.title)} (${badge(i.verification_status, "info")})</li>`).join("") || '<li class="muted">Chưa có mục nào</li>'}</ul>
          </div>
        `).join("")}
      </div>
    `;

    renderRecommendationsList(data.recommendations || []);

    document.getElementById("intelHistoryBox").innerHTML = `
      <div class="panel table-scroll">
        <table><thead><tr><th>Run ID</th><th>Loại</th><th>Trạng thái</th><th>Thu thập</th><th>Mới</th><th>Trùng</th><th>Xung đột</th><th>Tóm tắt</th></tr></thead>
          <tbody>${(data.research_history || []).map((r) => `
            <tr><td class="mono">${esc(r.run_id)}</td><td>${esc(r.trigger_type)}</td><td>${badge(r.status, "ok")}</td><td>${r.discoveries_count}</td><td>${r.verified_count}</td><td>${r.duplicates_skipped}</td><td>${r.conflicts_detected}</td><td>${esc(r.summary)}</td></tr>
          `).join("")}</tbody></table>
      </div>
    `;
  }

  function renderDiscoveriesList() {
    if (!state.intelData) return;
    const q = document.getElementById("intelSearchInput").value.trim().toLowerCase();
    const cat = document.getElementById("intelTopicFilter").value;
    const st = document.getElementById("intelStatusFilter").value;
    const items = (state.intelData.latest_discoveries || []).filter((i) => {
      if (cat && i.category !== cat) return false;
      if (st && i.verification_status !== st) return false;
      if (q && !`${i.title} ${i.summary}`.toLowerCase().includes(q)) return false;
      return true;
    });
    document.getElementById("intelDiscoveriesBox").innerHTML = items.length
      ? items.map((i) => `
          <div class="sub-card" style="margin-bottom:10px;">
            <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
              <strong>${esc(i.title)}</strong>
              <div>${badge(i.category, "info")} ${badge(i.verification_status, i.verification_status === "outdated" ? "danger" : "ok")} ${badge(`v${i.version}`, "neutral")}</div>
            </div>
            <p style="margin:6px 0;">${esc(i.summary)}</p>
            <div class="muted">Nguồn: <code>${esc(i.source_url)}</code> | Tin cậy: ${i.reliability_score}% | Liên quan: ${i.relevance_score}% | Agents: ${esc((i.target_agents || []).join(", "))}</div>
          </div>
        `).join("")
      : emptyState("Không khớp bộ lọc", "Thử thay đổi từ khóa hoặc bộ lọc trạng thái.");
  }

  function renderRecommendationsList(recs) {
    document.getElementById("intelRecommendationsBox").innerHTML = recs.length
      ? recs.map((r) => `
          <div class="panel">
            <div class="panel-header">
              <h3 style="margin:0;font-size:15px;">${esc(r.title)}</h3>
              <div>${badge(`${r.impact_tier} Impact`, r.impact_tier === "High" ? "danger" : r.impact_tier === "Medium" ? "warn" : "info")} ${badge(r.priority, "neutral")} ${badge(r.status, r.status === "approved" ? "ok" : r.status === "rejected" ? "danger" : "warn")}</div>
            </div>
            <div class="grid-2" style="font-size:13px;">
              <div>
                <p><strong>Vấn đề hiện tại:</strong> ${esc(r.current_problem)}</p>
                <p><strong>Giải pháp đề xuất:</strong> ${esc(r.proposed_solution)}</p>
                <p><strong>Nguồn tham khảo:</strong> <code>${esc(r.reference_source)}</code></p>
                <p><strong>Lợi ích kỳ vọng:</strong> ${esc(r.expected_benefit)}</p>
              </div>
              <div>
                <p><strong>Chi phí dự kiến:</strong> ${esc(r.estimated_cost)}</p>
                <p><strong>Rủi ro:</strong> ${esc(r.risks)}</p>
                <p><strong>Phương án thử nghiệm:</strong> ${esc(r.test_plan)}</p>
                <p><strong>Kết quả thử nghiệm:</strong> ${esc(r.experiment_result || "Chưa chạy")}</p>
              </div>
            </div>
            <div class="btn-row">
              <button class="btn btn-ok btn-sm rec-action-btn" data-id="${esc(r.id)}" data-dec="approved">Phê duyệt (Approve)</button>
              <button class="btn btn-secondary btn-sm rec-action-btn" data-id="${esc(r.id)}" data-dec="research_more">Nghiên cứu thêm</button>
              <button class="btn btn-danger btn-sm rec-action-btn" data-id="${esc(r.id)}" data-dec="rejected">Từ chối (Reject)</button>
            </div>
          </div>
        `).join("")
      : emptyState("Chưa có đề xuất nào", "Chạy Pipeline Học tập để phát hiện cơ hội cải tiến.");

    document.querySelectorAll(".rec-action-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await fetch(`/api/recommendations/${encodeURIComponent(b.dataset.id)}/review`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ decision: b.dataset.dec, note: `Reviewed by Main Owner (${b.dataset.dec})` }),
        }).then((x) => x.json());
        if (res.ok) {
          toast(`Đã cập nhật đề xuất: ${b.dataset.dec}`);
          await loadIntelligenceCenter();
          await loadDashboard();
        }
      });
    });
  }

  async function loadSkillsLibrary() {
    const data = await fetch("/api/skills").then((r) => r.json());
    state.skillsData = data;
    const domSel = document.getElementById("skillDomainFilter");
    if (domSel.options.length <= 1) {
      domSel.innerHTML = `<option value="">Tất cả lĩnh vực</option>${Object.keys(data.content_creator_domains || {}).map((d) => `<option value="${esc(d)}">${esc(d)}</option>`).join("")}`;
    }
    renderSkillsCards();
  }

  function renderSkillsCards() {
    const data = state.skillsData;
    if (!data) return;
    const q = document.getElementById("skillSearchInput").value.trim().toLowerCase();
    const dom = document.getElementById("skillDomainFilter").value;
    const list = (data.skills_detailed || []).filter((s) => {
      if (dom && !(s.mapped_domains || []).includes(dom)) return false;
      if (q && !`${s.name} ${s.description}`.toLowerCase().includes(q)) return false;
      return true;
    });
    document.getElementById("skillsGrid").innerHTML = list.map((s) => `
      <div class="sub-card">
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <h4>${esc(s.name)}</h4>
          ${badge("Installed", "ok")}
        </div>
        <p class="muted" style="margin:6px 0;">${esc(s.description)}</p>
        <div class="muted">Security: ${badge(s.security_status, "info")}</div>
      </div>
    `).join("") || emptyState("Không tìm thấy Skill phù hợp", "Thử từ khóa khác.");

    const props = data.proposals || [];
    document.getElementById("skillProposalsBox").innerHTML = props.length
      ? `<div class="table-scroll"><table><thead><tr><th>Skill</th><th>Repo</th><th>Risk Score</th><th>Utility</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
          <tbody>${props.map((p) => `
            <tr>
              <td><strong>${esc(p.name)}</strong></td>
              <td class="mono">${esc(p.repo_url)}</td>
              <td>${p.security_risk_score}</td>
              <td>${p.utility_score}/100</td>
              <td>${badge(p.status, p.status === "approved_staged" ? "ok" : p.status.includes("reject") ? "danger" : "warn")}</td>
              <td class="nowrap">
                <button class="btn btn-ok btn-xs skill-act-btn" data-slug="${esc(p.slug)}" data-act="approve">Approve Stage</button>
                <button class="btn btn-outline btn-xs skill-act-btn" data-slug="${esc(p.slug)}" data-act="rollback">Rollback</button>
              </td>
            </tr>
          `).join("")}</tbody></table></div>`
      : emptyState("Chưa có đề xuất cài đặt Skill mới", "Bấm '+ Đề xuất Skill mới (Staging)' để kiểm tra bảo mật và staged proposal.");

    document.querySelectorAll(".skill-act-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await fetch(`/api/skills/proposals/${encodeURIComponent(b.dataset.slug)}/action`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: b.dataset.act }),
        }).then((x) => x.json());
        if (res.ok) { toast(`Đã ${b.dataset.act} đề xuất ${b.dataset.slug}`); loadSkillsLibrary(); }
        else toast(res.error || "Thao tác bị từ chối");
      });
    });
  }

  async function loadKnowledgeCenter() {
    const q = document.getElementById("kbSearchInput").value.trim();
    const cat = document.getElementById("kbCategoryFilter").value;
    const st = document.getElementById("kbStatusFilter").value;
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (cat) params.set("category", cat);
    if (st) params.set("status", st);

    const data = await fetch(`/api/knowledge?${params.toString()}`).then((r) => r.json());
    const catSel = document.getElementById("kbCategoryFilter");
    if (catSel.options.length <= 1) {
      catSel.innerHTML = `<option value="">Tất cả 10 danh mục</option>${(data.categories || []).map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("")}`;
    }

    const items = data.items || [];
    document.getElementById("knowledgeTableBox").innerHTML = items.length ? `
      <table>
        <thead><tr><th>Tiêu đề &amp; Nguồn</th><th>Danh mục</th><th>Trạng thái</th><th>Ver</th><th>Agents</th><th>Thao tác</th></tr></thead>
        <tbody>${items.map((k) => `
          <tr>
            <td><strong>${esc(k.title)}</strong><div class="muted">${esc(k.summary.slice(0, 110))}...</div><div class="mono muted">${esc(k.source_url)}</div></td>
            <td class="nowrap">${badge(k.category, "info")}</td>
            <td class="nowrap">${badge(k.verification_status, k.verification_status === "outdated" ? "danger" : "ok")}</td>
            <td class="nowrap">v${k.version}</td>
            <td>${esc((k.target_agents || []).join(", "))}</td>
            <td class="nowrap">
              <button class="btn btn-outline btn-xs kb-ver-btn" data-id="${esc(k.id)}">Lịch sử / Rollback</button>
              <button class="btn btn-secondary btn-xs kb-verify-btn" data-id="${esc(k.id)}">Xác minh</button>
            </td>
          </tr>
        `).join("")}</tbody>
      </table>
    ` : emptyState("Không tìm thấy tài liệu", "Thêm tài liệu nguồn mới hoặc điều chỉnh bộ lọc.");

    document.querySelectorAll(".kb-verify-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        await fetch(`/api/knowledge/${encodeURIComponent(b.dataset.id)}/verify`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ verification_status: "verified" }),
        });
        toast("Đã xác minh tài liệu");
        loadKnowledgeCenter();
      });
    });

    document.querySelectorAll(".kb-ver-btn").forEach((b) => {
      b.addEventListener("click", async () => {
        const res = await fetch(`/api/knowledge/${encodeURIComponent(b.dataset.id)}/versions`).then((r) => r.json());
        openModal(`Version History — ${b.dataset.id}`, (res.versions || []).map((v) => `
          <div class="sub-card" style="margin-bottom:8px;">
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <strong>Version ${v.version}</strong> (${esc(v.reason)})
              <button class="btn btn-outline btn-xs rollback-kb-btn" data-id="${esc(b.dataset.id)}" data-ver="${v.version}">Rollback về v${v.version}</button>
            </div>
            <div class="muted">${esc(v.created_at)} | Status: ${esc(v.snapshot?.verification_status || "")}</div>
          </div>
        `).join(""));
        document.querySelectorAll(".rollback-kb-btn").forEach((rb) => {
          rb.addEventListener("click", async () => {
            await fetch(`/api/knowledge/${encodeURIComponent(rb.dataset.id)}/rollback`, {
              method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ version: Number(rb.dataset.ver) }),
            });
            toast(`Đã rollback về v${rb.dataset.ver}`);
            closeModal();
            loadKnowledgeCenter();
          });
        });
      });
    });
  }

  async function loadWorkflowAndObservability() {
    const [sched, obs] = await Promise.all([
      fetch("/api/scheduler").then((r) => r.json()),
      fetch("/api/observability").then((r) => r.json()),
    ]);

    const sb = document.getElementById("schedulerBadge");
    sb.textContent = sched.enabled ? `Running (${sched.cadence})` : "Paused";
    sb.className = `badge ${sched.enabled ? "badge-ok" : "badge-warn"}`;

    document.getElementById("schedulerControlBox").innerHTML = `
      <p class="muted">Lịch chạy nền thực tế bằng Python worker thread + SQLite.</p>
      <div class="form-grid">
        <label>Chu kỳ nghiên cứu
          <select id="schedCadence">
            <option value="daily" ${sched.cadence === "daily" ? "selected" : ""}>Daily (Hằng ngày)</option>
            <option value="weekly" ${sched.cadence === "weekly" ? "selected" : ""}>Weekly (Hằng tuần)</option>
            <option value="monthly" ${sched.cadence === "monthly" ? "selected" : ""}>Monthly (Hằng tháng)</option>
          </select>
        </label>
        <label>Lần chạy gần nhất <input value="${esc(sched.last_run_at || "Chưa chạy")}" readonly /></label>
        <label class="full">Nguồn URL bổ sung (mỗi dòng 1 URL công khai)
          <textarea id="schedSources" rows="2">${esc((sched.sources || []).join("\n"))}</textarea>
        </label>
      </div>
      <div class="btn-row">
        <button class="btn btn-ok btn-sm" id="schedStartBtn">Start Scheduler</button>
        <button class="btn btn-warn btn-sm" id="schedPauseBtn">Pause</button>
        <button class="btn btn-primary btn-sm" id="schedRunNowBtn">Run Now</button>
        <button class="btn btn-secondary btn-sm" id="schedSaveCfgBtn">Lưu cấu hình</button>
      </div>
    `;

    document.getElementById("schedStartBtn").addEventListener("click", async () => { await fetch("/api/scheduler/start", { method: "POST" }); toast("Đã bật Research Scheduler"); loadWorkflowAndObservability(); });
    document.getElementById("schedPauseBtn").addEventListener("click", async () => { await fetch("/api/scheduler/pause", { method: "POST" }); toast("Đã tạm dừng Scheduler"); loadWorkflowAndObservability(); });
    document.getElementById("schedRunNowBtn").addEventListener("click", async () => { await fetch("/api/scheduler/run-now", { method: "POST" }); toast("Đã chạy Research Pipeline xong"); loadWorkflowAndObservability(); });
    document.getElementById("schedSaveCfgBtn").addEventListener("click", async () => {
      await fetch("/api/scheduler/config", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cadence: document.getElementById("schedCadence").value, sources: document.getElementById("schedSources").value }),
      });
      toast("Đã lưu cấu hình Scheduler");
      loadWorkflowAndObservability();
    });

    const s = obs.summary || {};
    document.getElementById("observabilityMetricsBox").innerHTML = s.has_data ? `
      <div class="grid-2 tabular">
        <div class="sub-card"><strong>Task Success Rate:</strong> ${s.task_success_rate}%</div>
        <div class="sub-card"><strong>Avg Quality Score:</strong> ${s.avg_quality_score ?? "—"}/100</div>
        <div class="sub-card"><strong>Avg Latency:</strong> ${s.avg_latency_ms} ms</div>
        <div class="sub-card"><strong>Tool Success / Error:</strong> ${s.tool_call_success_rate}% / ${s.error_rate}%</div>
        <div class="sub-card"><strong>Tokens / Cost:</strong> ${s.total_tokens} / $${s.total_cost_usd}</div>
        <div class="sub-card"><strong>Human Feedback Avg:</strong> ${s.avg_human_feedback ?? "Chưa có"}</div>
      </div>
    ` : emptyState("Chưa có số liệu Observability", "Chạy một tác vụ trong AI Content Studio để ghi nhận execution trace thực tế.");

    const traces = obs.traces || [];
    document.getElementById("workflowTracesBox").innerHTML = traces.length ? `
      <table><thead><tr><th>Task ID</th><th>Case</th><th>Model</th><th>Agents gọi</th><th>Quality</th><th>Feedback</th><th></th></tr></thead>
        <tbody>${traces.map((t) => `
          <tr>
            <td class="mono nowrap">${esc(t.task_id)}</td>
            <td><strong>${esc(t.case_id)}</strong></td>
            <td>${esc(t.model_used)}</td>
            <td>${esc((t.agents_called || []).join(" → "))}</td>
            <td class="tabular">${t.quality_score ?? "—"}</td>
            <td>${t.human_feedback_rating ? `${t.human_feedback_rating}/5` : "—"}</td>
            <td class="nowrap"><button class="btn btn-outline btn-xs trace-open-btn" data-task="${esc(t.task_id)}">Chi tiết / Feedback</button></td>
          </tr>
        `).join("")}</tbody></table>
    ` : emptyState("Chưa có trace nào", "Mọi tác vụ chạy qua Agent sẽ tự động ghi lại trace tại đây.");
    document.querySelectorAll(".trace-open-btn").forEach((b) => b.addEventListener("click", () => openTraceModal(b.dataset.task)));
  }

  async function loadSettings() {
    const data = await fetch("/api/settings/status").then((r) => r.json());
    document.getElementById("settingsIntegrationsBox").innerHTML = `
      <p><strong>Database:</strong> <code>${esc(data.db_path)}</code></p>
      <p><strong>GitHub Repository:</strong> <code>${esc(data.github_repo.name)}</code> (${badge("main protected", "ok")})</p>
      <p><strong>Hub Bridge:</strong> ${data.hub_health.ok ? badge("Connected (127.0.0.1:3456)", "ok") : badge("Offline", "warn")} | <strong>Visual Engine:</strong> ${badge(data.image_provider.mode, "info")}</p>
      <h4>Trạng thái Providers (API keys luôn được ẩn)</h4>
      <div class="table-scroll">
        <table><thead><tr><th>Provider</th><th>Giao thức</th><th>Key</th><th>Trạng thái</th></tr></thead>
          <tbody>${(data.providers || []).map((p) => `
            <tr><td><strong>${esc(p.name)}</strong></td><td>${esc(p.protocol)}</td><td>${p.hasKey ? "Configured (Masked)" : "Not set"}</td><td>${badge(p.status, p.liveReady ? "ok" : "warn")}</td></tr>
          `).join("")}</tbody></table>
      </div>
    `;
  }

  async function runFullBenchmark() {
    const data = await fetch("/api/benchmark", { method: "POST" }).then((r) => r.json());
    const s = data.summary || {};
    document.getElementById("benchmarkResultBox").innerHTML = `
      <div class="kpi-grid" style="margin-bottom:12px;">
        <div class="sub-card"><strong>Tỷ lệ đạt CC1–CC6:</strong> ${s.nefer_pass_rate_pct}% (${s.cases_run} ca)</div>
        <div class="sub-card"><strong>Vi phạm NEFER vs Single-Prompt:</strong> ${s.nefer_violations} vs <span style="color:var(--status-danger);font-weight:700;">${s.baseline_violations}</span></div>
        <div class="sub-card"><strong>Thời gian TB / ca:</strong> ${s.avg_latency_ms} ms</div>
      </div>
      <div class="table-scroll"><table>
        <thead><tr><th>Mã ca</th><th>Trạng thái</th><th>Bị chặn</th><th>Điểm</th><th>Vi phạm NEFER</th><th>Vi phạm Single-Prompt</th><th>Kết quả</th></tr></thead>
        <tbody>${(data.rows || []).map((row) => `
          <tr><td><strong>${esc(row.case_id)}</strong></td><td>${esc(row.status)}</td><td>${row.blocked_count}</td><td>${row.quality_score}/100</td><td>${row.nefer_violations}</td><td>${row.baseline_violations}</td><td>${badge(row.passed ? "ĐẠT" : "LỖI", row.passed ? "ok" : "danger")}</td></tr>
        `).join("")}</tbody>
      </table></div>
    `;
    switchView("studio");
    switchStudioTab("compliance");
    toast(`Benchmark hoàn tất: ${s.nefer_pass_rate_pct}% đạt`);
  }

  function renderBrandOptions() {
    const sel = document.getElementById("inpBrand");
    const prev = sel.value;
    sel.innerHTML = state.brands.map((b) => `<option value="${esc(b.brand_id)}">${esc(b.name)}</option>`).join("");
    if (prev && state.brands.some((b) => b.brand_id === prev)) sel.value = prev;
  }

  function renderBrandPreview() {
    const b = state.brands.find((x) => x.brand_id === document.getElementById("inpBrand").value);
    if (!b) return;
    document.getElementById("brandDnaPreview").innerHTML = `
      <p style="margin:0 0 4px;"><strong>${esc(b.name)}</strong> (<code>${esc(b.brand_id)}</code>)</p>
      <p style="margin:0 0 4px;"><strong>Tone:</strong> ${esc(b.tone_of_voice)}</p>
      <p class="muted" style="margin:0;"><strong>Từ ưu tiên:</strong> ${esc((b.preferred_vocabulary || []).join(", "))} | <strong>Từ cấm:</strong> ${esc((b.forbidden_vocabulary || []).join(", "))}</p>
    `;
  }

  async function init() {
    initIconsAndTheme();

    document.querySelectorAll(".nav-item").forEach((b) => b.addEventListener("click", () => switchView(b.dataset.view)));
    document.querySelectorAll("[data-studio-tab]").forEach((b) => b.addEventListener("click", () => switchStudioTab(b.dataset.studioTab)));
    document.querySelectorAll("[data-intel-tab]").forEach((b) => b.addEventListener("click", () => switchIntelTab(b.dataset.intelTab)));

    document.getElementById("mobileMenuBtn").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
      document.getElementById("sidebarBackdrop").classList.toggle("open");
    });
    document.getElementById("sidebarBackdrop").addEventListener("click", () => {
      document.getElementById("sidebar").classList.remove("open");
      document.getElementById("sidebarBackdrop").classList.remove("open");
    });
    document.getElementById("modalCloseBtn").addEventListener("click", closeModal);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeModal(); });

    document.getElementById("themeToggleBtn").addEventListener("click", () => {
      const cur = document.documentElement.getAttribute("data-theme") || "light";
      setTheme(cur === "dark" ? "light" : "dark");
    });
    document.getElementById("setLightBtn").addEventListener("click", () => setTheme("light"));
    document.getElementById("setDarkBtn").addEventListener("click", () => setTheme("dark"));

    const [catRes, brandRes] = await Promise.all([
      fetch("/api/catalog").then((r) => r.json()),
      fetch("/api/brands").then((r) => r.json()),
    ]);
    state.catalog = catRes.items || [];
    state.demos = catRes.demos || [];
    state.platforms = catRes.platforms || [];
    state.brands = brandRes.brands || [];

    const catSel = document.getElementById("catalogSelect");
    catSel.innerHTML = state.catalog.map((i) => `<option value="${esc(i.offer_id)}">${esc(i.offer_id)} — ${esc(i.product_title)} (${esc(i.offers[0].seller)})</option>`).join("");
    catSel.addEventListener("change", () => { const f = state.catalog.find((x) => x.offer_id === catSel.value); if (f) loadProductIntoForm(f); });

    renderBrandOptions();
    document.getElementById("inpBrand").addEventListener("change", renderBrandPreview);
    renderBrandPreview();

    const defaultChecked = new Set(["TikTok", "Facebook", "Instagram", "Shopee"]);
    document.getElementById("platformCheckboxes").innerHTML = state.platforms.map((pf) => `
      <label class="chip"><input type="checkbox" class="pf-check" value="${esc(pf)}" ${defaultChecked.has(pf) ? "checked" : ""} /><span>${esc(pf)}</span></label>
    `).join("");

    document.getElementById("demoCards").innerHTML = state.demos.map((d) => `
      <div class="sub-card">
        <h4>${esc(d.title)}</h4>
        <p class="muted">${esc(d.description)}</p>
        <button class="btn btn-primary btn-sm run-demo-btn" data-demo="${esc(d.id)}">Chạy Demo này</button>
      </div>
    `).join("");

    document.querySelectorAll(".run-demo-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const demo = state.demos.find((d) => d.id === btn.dataset.demo);
        if (!demo) return;
        const baseItem = state.catalog.find((c) => c.offer_id === demo.payload.offer_ref) || state.catalog[0];
        loadProductIntoForm(baseItem);
        if (typeof demo.payload.stock_override === "number") document.getElementById("inpStock").value = demo.payload.stock_override;
        document.getElementById("inpCaseId").value = demo.payload.case_id;
        document.getElementById("inpRequest").value = demo.payload.request;
        document.getElementById("inpBrand").value = demo.payload.brand_id || "nefer-standard";
        document.getElementById("chkVisual").checked = Boolean(demo.payload.include_visual);
        document.getElementById("chkVideo").checked = Boolean(demo.payload.include_video);
        document.getElementById("chkCampaign").checked = Boolean(demo.payload.include_campaign_plan);
        if (demo.payload.video_duration_sec) document.getElementById("inpVideoDuration").value = String(demo.payload.video_duration_sec);
        const pSet = new Set(demo.payload.platforms || []);
        document.querySelectorAll(".pf-check").forEach((c) => { c.checked = pSet.has(c.value); });
        renderBrandPreview();
        await executeRun();
        switchView("studio");
        switchStudioTab("content");
      });
    });

    if (state.catalog[0]) {
      loadProductIntoForm(state.catalog[0]);
      await validateProductForm();
    }

    // Wire Studio, Intelligence, Skills, Knowledge & Settings actions
    document.getElementById("validateProductBtn").addEventListener("click", validateProductForm);
    document.getElementById("quickRunBtn").addEventListener("click", () => switchView("studio"));
    document.getElementById("runCampaignBtn").addEventListener("click", () => executeRun().then(() => switchStudioTab("content")));
    document.getElementById("runBenchmarkTopBtn").addEventListener("click", runFullBenchmark);
    document.getElementById("runBenchmarkBtn").addEventListener("click", runFullBenchmark);

    document.getElementById("fetchUrlBtn").addEventListener("click", async () => {
      const url = document.getElementById("inpProductUrl").value.trim();
      if (!url) return toast("Vui lòng nhập URL sản phẩm");
      const data = await fetch("/api/products/from-url", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url }),
      }).then((r) => r.json());
      if (data.ok && data.data) { loadProductIntoForm(data.data); await validateProductForm(); toast("Đã trích xuất từ URL"); }
      else toast(data.error || "Không lấy được từ URL");
    });

    document.getElementById("productFileInput").addEventListener("change", async (ev) => {
      const file = ev.target.files[0]; if (!file) return;
      const fd = new FormData(); fd.append("file", file);
      const data = await fetch("/api/products/upload", { method: "POST", body: fd }).then((r) => r.json());
      if (data.ok && data.data) { loadProductIntoForm(data.data); await validateProductForm(); toast(`Đã nạp ${file.name}`); }
      else toast(data.error || "Lỗi đọc file");
    });

    document.getElementById("simulateOutOfStockBtn").addEventListener("click", async () => {
      document.getElementById("inpStock").value = 0;
      document.getElementById("inpCaseId").value = "DEMO-6-OOS";
      document.getElementById("inpRequest").value = "Kêu gọi mua ngay khi tồn kho vừa đổi về 0.";
      await validateProductForm();
      await executeRun();
      switchStudioTab("compliance");
    });

    document.getElementById("simulatePriceChangeBtn").addEventListener("click", async () => {
      document.getElementById("inpItemVnd").value = Number(document.getElementById("inpItemVnd").value || 0) + 30000;
      document.getElementById("inpCaseId").value = "DEMO-6-PRICE";
      await validateProductForm();
      await executeRun();
      switchStudioTab("content");
    });

    document.getElementById("compareBrandsBtn").addEventListener("click", async () => {
      const payload = buildCurrentPayload();
      payload.brand_a = "nefer-minimal";
      payload.brand_b = "nefer-vibrant";
      const data = await fetch("/api/content/compare-brands", {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      }).then((r) => r.json());
      document.getElementById("brandCompareResult").innerHTML = `
        <div class="grid-2">
          <div class="sub-card">${badge("Nefer Minimalist Studio", "info")}<p><strong>${esc(data.brand_a.output.listing_title)}</strong></p><p>${esc(data.brand_a.output.ad_A)}</p></div>
          <div class="sub-card">${badge("Nefer GenZ Pop", "info")}<p><strong>${esc(data.brand_b.output.listing_title)}</strong></p><p>${esc(data.brand_b.output.ad_A)}</p></div>
        </div>
      `;
    });

    document.getElementById("saveBrandBtn").addEventListener("click", async () => {
      const brand_id = document.getElementById("newBrandId").value.trim();
      const name = document.getElementById("newBrandName").value.trim();
      const tone_of_voice = document.getElementById("newBrandTone").value.trim();
      const preferred_vocabulary = document.getElementById("newBrandPref").value.split(",").map((s) => s.trim()).filter(Boolean);
      const forbidden_vocabulary = document.getElementById("newBrandForb").value.split(",").map((s) => s.trim()).filter(Boolean);
      const res = await fetch("/api/brands", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ brand_id, name, tone_of_voice, preferred_vocabulary, forbidden_vocabulary }),
      }).then((r) => r.json());
      if (res.ok) {
        state.brands = (await fetch("/api/brands").then((r) => r.json())).brands || [];
        renderBrandOptions();
        document.getElementById("inpBrand").value = res.brand.brand_id;
        renderBrandPreview();
        toast(`Đã lưu Brand DNA: ${res.brand.name}`);
      } else toast(res.error || "Không lưu được Brand");
    });

    document.querySelectorAll("[data-export]").forEach((btn) => {
      btn.addEventListener("click", async () => {
        if (!state.latestResult) return toast("Vui lòng chạy Content Creator Agent trước khi xuất file");
        const fmt = btn.dataset.export;
        const res = await fetch(`/api/export/${fmt}`, {
          method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ result: state.latestResult }),
        });
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url; a.download = `${state.latestResult.case_id || "nefer"}.${fmt}`; a.click();
        URL.revokeObjectURL(url);
        toast(`Đã xuất ${fmt.toUpperCase()}`);
      });
    });

    // Intelligence, Skills & Knowledge listeners
    document.getElementById("runLearningPipelineBtn").addEventListener("click", async () => {
      const res = await fetch("/api/intelligence/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).then((r) => r.json());
      toast(res.run.summary);
      loadIntelligenceCenter();
    });
    ["intelSearchInput", "intelTopicFilter", "intelStatusFilter"].forEach((id) => {
      document.getElementById(id).addEventListener("input", renderDiscoveriesList);
      document.getElementById(id).addEventListener("change", renderDiscoveriesList);
    });
    ["skillSearchInput", "skillDomainFilter"].forEach((id) => {
      document.getElementById(id).addEventListener("input", renderSkillsCards);
      document.getElementById(id).addEventListener("change", renderSkillsCards);
    });
    ["kbSearchInput", "kbCategoryFilter", "kbStatusFilter"].forEach((id) => {
      document.getElementById(id).addEventListener("input", loadKnowledgeCenter);
      document.getElementById(id).addEventListener("change", loadKnowledgeCenter);
    });

    document.getElementById("openProposeSkillBtn").addEventListener("click", () => {
      openModal("Đề xuất Skill mới (Staging — Bảo toàn Skills hiện có)", `
        <div class="form-grid">
          <label>Slug <input id="propSlug" placeholder="vd: ecommerce-cro-copy" /></label>
          <label>Tên Skill <input id="propName" placeholder="vd: E-commerce CRO Copy" /></label>
          <label class="full">GitHub Repo URL <input id="propRepo" placeholder="https://github.com/coreyhaines31/marketingskills" /></label>
          <label>Security Risk Score (0-100) <input id="propRisk" type="number" value="10" /></label>
          <label>Utility Score (0-100) <input id="propUtil" type="number" value="88" /></label>
        </div>
        <div class="btn-row"><button class="btn btn-primary btn-sm" id="submitPropSkillBtn">Gửi vào Staging</button></div>
      `);
      document.getElementById("submitPropSkillBtn").addEventListener("click", async () => {
        const res = await fetch("/api/skills/propose", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            slug: document.getElementById("propSlug").value,
            name: document.getElementById("propName").value,
            repo_url: document.getElementById("propRepo").value,
            security_risk_score: Number(document.getElementById("propRisk").value),
            utility_score: Number(document.getElementById("propUtil").value),
          }),
        }).then((r) => r.json());
        if (res.ok) { toast("Đã lưu đề xuất Skill"); closeModal(); loadSkillsLibrary(); }
        else toast(res.error || "Không tạo được đề xuất");
      });
    });

    document.getElementById("openAddKnowledgeBtn").addEventListener("click", () => {
      openModal("Thêm tài liệu vào Knowledge Center", `
        <div class="form-grid">
          <label class="full">Tiêu đề <input id="kbNewTitle" /></label>
          <label>Danh mục <select id="kbNewCat"><option>E-commerce Knowledge</option><option>Product Knowledge</option><option>Brand Knowledge</option><option>Marketing Knowledge</option><option>Copywriting Knowledge</option><option>Visual Design Knowledge</option><option>Video Production Knowledge</option><option>AI Engineering Knowledge</option><option>Platform Knowledge</option><option>Customer Behavior Knowledge</option></select></label>
          <label>Source URL <input id="kbNewUrl" placeholder="https://..." /></label>
          <label class="full">Tóm tắt nội dung <textarea id="kbNewSum" rows="3"></textarea></label>
        </div>
        <div class="btn-row"><button class="btn btn-primary btn-sm" id="submitNewKbBtn">Lưu tài liệu</button></div>
      `);
      document.getElementById("submitNewKbBtn").addEventListener("click", async () => {
        const res = await fetch("/api/knowledge", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            title: document.getElementById("kbNewTitle").value,
            category: document.getElementById("kbNewCat").value,
            source_url: document.getElementById("kbNewUrl").value,
            summary: document.getElementById("kbNewSum").value,
          }),
        }).then((r) => r.json());
        if (res.ok) { toast("Đã lưu vào Knowledge Base"); closeModal(); loadKnowledgeCenter(); }
        else toast(res.error || "Thiếu thông tin");
      });
    });

    document.getElementById("clearTracesBtn").addEventListener("click", async () => {
      await fetch("/api/data/clear-traces", { method: "POST" });
      toast("Đã xóa Execution Traces");
      loadDashboard();
      loadHistory();
    });

    await Promise.all([loadDashboard(), loadHistory(), loadOfferComparison()]);
  }

  window.__neferApp = { switchView, switchStudioTab, buildCurrentPayload };
  init();
})();
