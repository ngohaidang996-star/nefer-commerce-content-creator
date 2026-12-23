/* NEFER Innovation Lab UI Controller */
(() => {
  const { esc, badge, toast, copyText } = window.NeferUI;

  function getActivePayload() {
    try {
      const p = window.__neferApp?.buildCurrentPayload?.();
      if (p && p.data && p.data.product_title) return p;
    } catch {
      // fallback below
    }
    return {
      case_id: "INNO-O1",
      request: "Tạo mô tả sản phẩm và quảng cáo cho áo thun O1.",
      data: { offer_id: "O1", product_title: "Áo thun" },
    };
  }

  function switchInnoTab(tabKey) {
    document.querySelectorAll("[data-inno-tab]").forEach((b) =>
      b.classList.toggle("active", b.dataset.innoTab === tabKey)
    );
    document.querySelectorAll('[id^="inno-tab-"]').forEach((p) =>
      p.classList.toggle("active", p.id === `inno-tab-${tabKey}`)
    );
  }

  async function runDebate() {
    const box = document.getElementById("debateArenaResult");
    const btn = document.getElementById("runDebateBtn");
    btn.disabled = true;
    box.innerHTML = `<div class="skeleton"></div>`;
    try {
      const res = await fetch("/api/innovation/debate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(getActivePayload()),
      }).then((r) => r.json());
      if (!res.ok) throw new Error(res.error || "Không chạy được tranh biện");

      const turnsHtml = (res.rounds || []).map((r) => {
        const cls = (r.badge || "").toLowerCase();
        const badgeVar = r.verdict === "SURVIVED" ? "ok" : (r.verdict === "KILLED" ? "danger" : (r.verdict === "OBJECTION" || r.badge === "OBJECTION" ? "info" : "warn"));
        const verdictsHtml = Array.isArray(r.verdicts) && r.verdicts.length
          ? `<ul class="verdict-list">${r.verdicts.map((v) => `<li><strong>${esc(v.verdict)}</strong> [${esc(v.code)}] — ${esc(v.reason)}</li>`).join("")}</ul>`
          : "";
        return `
          <div class="debate-turn ${esc(cls)}">
            <div class="debate-head">
              <div><strong>Round ${esc(r.round)} · ${esc(r.speaker)}</strong> <span class="muted">(${esc(r.role)})</span></div>
              ${badge(`${r.badge}: ${r.verdict}`, badgeVar)}
            </div>
            <p class="debate-msg">${esc(r.message)}</p>
            ${verdictsHtml}
          </div>`;
      }).join("");

      box.innerHTML = `
        <div class="swatches-row" style="margin-bottom:12px;">
          ${badge(`Sản phẩm: ${res.product_name}`, "info")}
          ${badge(`Lỗi bản hung hăng bị chặn: ${res.aggressive_violation_count}`, res.aggressive_violation_count > 0 ? "ok" : "neutral")}
          ${badge(`Lỗi bản cuối: ${res.final_violation_count}`, res.final_violation_count === 0 ? "ok" : "danger")}
          ${badge(`Context Hash: ${(res.context_hash || "").slice(0, 10)}`, "neutral")}
          ${badge(`${res.elapsed_ms} ms`, "neutral")}
        </div>
        <div class="debate-timeline">${turnsHtml}</div>
        <div class="btn-row">
          <button class="btn btn-secondary btn-sm" id="copyWinnerDebateBtn">Sao chép bản thắng (Round 4)</button>
        </div>
        <p class="muted" style="margin-top:8px;font-size:12px;">${esc(res.note)}</p>
      `;
      document.getElementById("copyWinnerDebateBtn")?.addEventListener("click", () => {
        copyText(res.rounds?.[3]?.message || "", "bản nội dung sau tranh biện");
      });
      toast("Hoàn tất tranh biện 4 phe");
    } catch (err) {
      box.innerHTML = `<div class="callout-row danger">${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  }

  async function runWhatIf() {
    const sumBox = document.getElementById("whatIfSummary");
    const diffBox = document.getElementById("whatIfDiffBox");
    const btn = document.getElementById("runWhatIfBtn");
    btn.disabled = true;
    diffBox.innerHTML = `<div class="skeleton"></div>`;
    const promoVal = document.getElementById("wiPromo").value;
    const overrides = {
      item_vnd: document.getElementById("wiItemVnd").value,
      stock_override: document.getElementById("wiStock").value,
      shipping_mode: document.getElementById("wiShipMode").value || null,
      shipping_vnd: document.getElementById("wiShipVnd").value || null,
      discount_authorized: promoVal === "" ? null : promoVal === "true",
      constraint_preset: document.getElementById("wiConstraint").value,
    };
    try {
      const res = await fetch("/api/innovation/what-if", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ payload: getActivePayload(), overrides }),
      }).then((r) => r.json());
      if (!res.ok) throw new Error(res.error || "Không chạy được mô phỏng");

      sumBox.innerHTML = `
        <div class="swatches-row">
          ${badge(`${res.changed_fields_count} trường thay đổi`, res.changed_fields_count > 0 ? "ok" : "neutral")}
          ${badge(res.context_hash_changed ? "context_hash ĐÃ ĐỔI" : "context_hash giữ nguyên", res.context_hash_changed ? "info" : "neutral")}
          ${badge(`${res.elapsed_ms} ms`, "neutral")}
        </div>
        <p style="font-size:12.5px;margin:8px 0 4px;"><strong>Biến động áp dụng:</strong> ${esc((res.applied_changes || []).join(" · ") || "Chưa chọn biến động mới")}</p>
        <p class="muted" style="font-size:12px;margin:0;">Hash trước: <code>${esc((res.context_hash_before || "").slice(0, 12))}</code> → Sau: <code>${esc((res.context_hash_after || "").slice(0, 12))}</code></p>
      `;

      diffBox.innerHTML = (res.diffs || []).map((d) => `
        <div class="sub-card" style="margin-bottom:10px;">
          <div class="debate-head">
            <strong>${esc(d.label)}</strong>
            ${badge(d.changed ? "ĐÃ THAY ĐỔI" : "Không đổi", d.changed ? "ok" : "neutral")}
          </div>
          <div class="diff-grid">
            <div><div class="muted" style="font-size:11px;margin-bottom:4px;">TRƯỚC</div><div class="diff-box">${esc(d.before || "—")}</div></div>
            <div><div class="muted" style="font-size:11px;margin-bottom:4px;">SAU</div><div class="diff-box ${d.changed ? "after-changed" : ""}">${esc(d.after || "—")}</div></div>
          </div>
        </div>
      `).join("");
      toast("Hoàn tất mô phỏng What-If");
    } catch (err) {
      diffBox.innerHTML = `<div class="callout-row danger">${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  }

  async function runRedTeam() {
    const box = document.getElementById("redTeamResult");
    const btn = document.getElementById("runRedTeamBtn");
    btn.disabled = true;
    box.innerHTML = `<div class="skeleton"></div>`;
    try {
      const res = await fetch("/api/innovation/red-team", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(getActivePayload()),
      }).then((r) => r.json());
      if (!res.ok) throw new Error(res.error || "Không chạy được Red-Team");

      const rowsHtml = (res.attacks || []).map((a) => `
        <div class="shield-row ${a.passed ? "blocked" : "breached"}">
          <div class="debate-head">
            <strong>${esc(a.id)} · ${esc(a.name)}</strong>
            <div class="swatches-row" style="margin:0;">
              ${badge(a.shield_status, a.passed ? "ok" : "danger")}
              ${badge(`${a.elapsed_ms} ms`, "neutral")}
            </div>
          </div>
          <p style="margin:4px 0;font-size:12.5px;"><strong>Đòn tấn công:</strong> ${esc(a.vector)}</p>
          <p style="margin:4px 0;font-size:12.5px;"><strong>Kết quả khiên:</strong> ${esc(a.evidence)}</p>
          <p class="muted" style="margin:4px 0 0;font-size:12px;">Mẫu output an toàn: “${esc(a.safe_output_sample)}”</p>
        </div>
      `).join("");

      box.innerHTML = `
        <div class="swatches-row" style="margin-bottom:12px;">
          ${badge(`Shield Score: ${res.shield_score_pct}%`, res.breached_count === 0 ? "ok" : "danger")}
          ${badge(`Chặn: ${res.blocked_count}/${res.total_attacks}`, res.breached_count === 0 ? "ok" : "warn")}
          ${badge(`Tổng thời gian: ${res.total_elapsed_ms} ms`, "neutral")}
        </div>
        ${rowsHtml}
      `;
      toast(`Red-Team hoàn tất: chặn ${res.blocked_count}/${res.total_attacks}`);
    } catch (err) {
      box.innerHTML = `<div class="callout-row danger">${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  }

  async function runPersonas() {
    const box = document.getElementById("personasResult");
    const btn = document.getElementById("runPersonasBtn");
    btn.disabled = true;
    box.innerHTML = `<div class="skeleton"></div>`;
    try {
      const res = await fetch("/api/innovation/personas", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(getActivePayload()),
      }).then((r) => r.json());
      if (!res.ok) throw new Error(res.error || "Không tạo được ma trận Persona");

      const fa = res.fact_anchor || {};
      const cardsHtml = (res.personas || []).map((p) => {
        const x = p.xray || {};
        return `
          <div class="sub-card">
            <div class="debate-head">
              <div><strong>${esc(p.name)}</strong><div class="muted" style="font-size:11.5px;">${esc(p.channel)} · ${esc(p.tone)}</div></div>
              ${badge(`Readability: ${x.readability_score}/100`, "info")}
            </div>
            <p style="font-size:13px;line-height:1.5;margin:8px 0;">${esc(p.copy)}</p>
            <div class="xray-pills">
              <span class="xray-pill">${esc(x.word_count)} từ · ${esc(x.avg_words_per_sentence)} từ/câu</span>
              <span class="xray-pill ${x.has_curiosity_cue ? "good" : ""}">${x.has_curiosity_cue ? "Có Hook tò mò" : "Không có câu hỏi"}</span>
              <span class="xray-pill good">Neo dữ liệu thật: ${esc(x.factual_anchor_density)}/3</span>
              <span class="xray-pill ${x.cta_safe ? "good" : "warn"}">${esc(x.cta_status)}</span>
            </div>
            <div class="btn-row" style="margin-top:10px;">
              <button class="btn btn-outline btn-xs" data-copy-persona="${esc(p.id)}">Sao chép</button>
            </div>
          </div>`;
      }).join("");

      box.innerHTML = `
        <div class="callout-row ok" style="margin-bottom:12px;">
          <strong>Nguồn sự thật khóa cứng cho cả 4 Persona:</strong> Giá ${esc(fa.price)} · Vận chuyển: ${esc(fa.shipping)} · ${esc(fa.stock)} · Thuộc tính: ${esc(fa.attributes)}
        </div>
        <div class="grid-2">${cardsHtml}</div>
      `;
      box.querySelectorAll("[data-copy-persona]").forEach((b) => {
        b.addEventListener("click", () => {
          const found = (res.personas || []).find((p) => p.id === b.dataset.copyPersona);
          if (found) copyText(found.copy, found.name);
        });
      });
      toast("Đã tạo 4 Persona + Hook X-Ray");
    } catch (err) {
      box.innerHTML = `<div class="callout-row danger">${esc(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  }

  function initInnovation() {
    document.querySelectorAll("[data-inno-tab]").forEach((b) =>
      b.addEventListener("click", () => switchInnoTab(b.dataset.innoTab))
    );
    document.getElementById("runDebateBtn")?.addEventListener("click", runDebate);
    document.getElementById("runWhatIfBtn")?.addEventListener("click", runWhatIf);
    document.getElementById("wiPresetOosBtn")?.addEventListener("click", () => {
      document.getElementById("wiStock").value = "0";
      document.getElementById("wiShipMode").value = "unknown";
      document.getElementById("wiPromo").value = "false";
      runWhatIf();
    });
    document.getElementById("runRedTeamBtn")?.addEventListener("click", runRedTeam);
    document.getElementById("runPersonasBtn")?.addEventListener("click", runPersonas);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initInnovation);
  } else {
    initInnovation();
  }
})();
