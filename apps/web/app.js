const state = {
  catalog: [],
  brands: [],
  demos: [],
  platforms: [],
  latestResult: null,
  latestBaseline: null,
};

const VIEW_META = {
  dashboard: ["Dashboard — Tổng quan điều hành", "Theo dõi hiệu suất Agent, chạy Demo 1–6 và lịch sử kiểm chứng"],
  product: ["Product Workspace — Dữ liệu & Biến động sàn", "Nhập/Upload hồ sơ sản phẩm, kiểm tra giá+phí và mô phỏng đổi tồn kho"],
  campaign: ["Campaign Studio — Brand DNA & Đa nền tảng", "Chọn thương hiệu, nền tảng, định dạng và so sánh DEMO 2"],
  content: ["AI Content Studio — Tiêu đề, Mô tả & A/B Đa kênh", "Xem nội dung sản phẩm, A/B rationale và phiên bản theo từng nền tảng"],
  creative: ["Creative Studio — Visual Brief & Video Storyboard", "Ý tưởng hình ảnh, image prompt, layout wireframe và phân cảnh video"],
  org: ["AI Organization — 5 Sub-Agents & Hub Bridge", "Trạng thái 5 chuyên gia con, Skill Routing và điều phối AI Collaboration Hub"],
  quality: ["Quality & Compliance — Brand Guardian", "Bảng chứng cứ, tuyên bố bị chặn, điểm 7 trục và đối chiếu Single-Prompt"],
  export: ["Export Center — Xuất bản & Handoff", "Xuất DOCX, PDF, CSV, JSON và gói bàn giao Risk & Compliance"],
};

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function switchView(view) {
  document.querySelectorAll(".nav-item").forEach((b) => b.classList.toggle("active", b.dataset.view === view));
  document.querySelectorAll(".view").forEach((s) => s.classList.toggle("active", s.id === `view-${view}`));
  const [title, sub] = VIEW_META[view] || VIEW_META.dashboard;
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;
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

  const qa = out.quality_assessment;
  document.getElementById("kpiQuality").textContent = qa ? `${qa.overall_score}/100` : "—";
  document.getElementById("kpiBlocked").textContent = (out.blocked_claims || []).length;

  // Content Studio
  const brandName = (trace.brand_dna_used && trace.brand_dna_used.name) || "Nefer";
  document.getElementById("contentBrandBadge").textContent = `Brand: ${brandName}`;
  const abRat = out.ab_rationale || {};
  document.getElementById("contentOutputBox").innerHTML = `
    <div class="summary-box">
      <p><strong>Quyết định:</strong> ${esc(r.decision)}</p>
      <p><strong>Tiêu đề sản phẩm:</strong> ${esc(out.listing_title || "N/A")}</p>
      <p><strong>Mô tả sản phẩm:</strong> ${esc(out.listing_description || "N/A")}</p>
    </div>
    <div class="split-2" style="margin-top:12px;">
      <div class="summary-box">
        <span class="badge badge-info">Mẫu A — Thuộc tính / Lợi ích</span>
        <p>${esc(out.ad_A || "N/A")}</p>
        <p class="muted"><strong>Đối tượng:</strong> ${esc(abRat.version_A_target || "")}</p>
      </div>
      <div class="summary-box">
        <span class="badge badge-info">Mẫu B — Tổng giá giao vùng nhận</span>
        <p>${esc(out.ad_B || "N/A")}</p>
        <p class="muted"><strong>Đối tượng:</strong> ${esc(abRat.version_B_target || "")}</p>
      </div>
    </div>
    ${abRat.hypothesis ? `<p class="muted" style="margin-top:10px;"><strong>Giả thuyết A/B:</strong> ${esc(abRat.hypothesis)} (${esc(abRat.note)})</p>` : ""}
  `;

  const pvGrid = document.getElementById("platformVersionsGrid");
  const pvs = out.platform_versions || [];
  pvGrid.innerHTML = pvs.length
    ? pvs.map((p) => `
        <div class="platform-card">
          <h4>${esc(p.platform)} <span class="badge badge-neutral">${esc(p.format)}</span></h4>
          <pre style="white-space:pre-wrap;font-family:inherit;font-size:12.5px;margin:8px 0;">${esc(p.copy)}</pre>
          <div class="muted">${esc(p.audience_behavior || "")}</div>
        </div>
      `).join("")
    : '<p class="muted">Chưa có phiên bản nền tảng.</p>';

  // Creative Studio
  const vb = out.visual_brief;
  const asset = out.generated_asset;
  document.getElementById("visualAssetModeBadge").textContent = vb ? vb.asset_status : "Chưa bật";
  document.getElementById("visualCreativeBox").innerHTML = vb
    ? `
      <p><strong>Concept:</strong> ${esc(vb.concept)}</p>
      <p><strong>Hướng thiết kế:</strong> ${esc(vb.design_direction)}</p>
      <p><strong>Image Prompt:</strong></p>
      <div class="summary-box">${esc(out.image_prompt || "")}</div>
      ${asset && asset.data_url ? `<img class="wireframe-img" src="${asset.data_url}" alt="Creative Wireframe" />` : ""}
      <p class="muted">${esc(vb.status_note || "")}</p>
    `
    : '<p class="muted">Visual Designer không được kích hoạt cho yêu cầu này.</p>';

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

  // AI Organization
  const steps = trace.sub_agents_called || [];
  const allRoles = ["Product Description", "Copywriter", "Visual Designer", "Video Scriptwriter", "Brand Guardian"];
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
  document.getElementById("hubCollaborationBox").innerHTML = `
    <p><strong>Trạng thái Hub:</strong> <span class="badge badge-info">${esc(hubExec.mode || "local")}</span> — ${esc(hubExec.note || "")}</p>
    <table>
      <thead><tr><th>Nhiệm vụ</th><th>Hub Agent</th><th>Model ưu tiên</th><th>Chế độ</th></tr></thead>
      <tbody>
        ${routing.map((a) => `<tr><td>${esc(a.task_kind)}</td><td>${esc(a.hub_agent)}</td><td>${esc(a.preferred_provider)}</td><td>${esc(a.execution_mode)}</td></tr>`).join("")}
      </tbody>
    </table>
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

  // Export preview
  document.getElementById("jsonContractPreview").textContent = JSON.stringify(r, null, 2);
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

  const brandSel = document.getElementById("inpBrand");
  brandSel.innerHTML = state.brands.map((b) => `<option value="${esc(b.brand_id)}">${esc(b.name)}</option>`).join("");
  brandSel.addEventListener("change", renderBrandPreview);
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

  if (state.catalog[0]) loadProductIntoForm(state.catalog[0]);
}

document.getElementById("validateProductBtn").addEventListener("click", validateProductForm);
document.getElementById("quickRunBtn").addEventListener("click", () => executeRun().then(() => switchView("content")));
document.getElementById("runCampaignBtn").addEventListener("click", () => executeRun().then(() => switchView("content")));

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
  } else {
    alert(data.error || "Không đọc được file.");
  }
});

document.querySelectorAll("[data-export]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    if (!state.latestResult) {
      alert("Vui lòng chạy ít nhất một tác vụ trước khi xuất file.");
      return;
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
  });
});

init();
