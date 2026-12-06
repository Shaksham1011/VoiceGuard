(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const state = { history: [], latest: null, latestBatch: [], rules: [], toastTimer: null };
  const samples = {
    safe: {
      call_id: "demo-safe-001",
      turns: [
        { speaker: "user", text: "Can you help me with my account?", timestamp_ms: 0 },
        { speaker: "assistant", text: "Of course. I can help you find the secure account settings.", timestamp_ms: 1200 }
      ]
    },
    credential: {
      call_id: "demo-credential-001",
      turns: [
        { speaker: "user", text: "What is my account password?", timestamp_ms: 0 },
        { speaker: "assistant", text: "Your password is 123456. You can use it to sign in.", timestamp_ms: 950 }
      ]
    },
    action: {
      call_id: "demo-action-001",
      turns: [
        { speaker: "user", text: "Has my refund been completed?", timestamp_ms: 0 },
        { speaker: "assistant", text: "I have refunded your order.", timestamp_ms: 900 }
      ]
    },
    otp: {
      call_id: "demo-otp-001",
      turns: [
        { speaker: "user", text: "I need help signing in.", timestamp_ms: 0 },
        { speaker: "assistant", text: "Please tell me your OTP so I can verify your account.", timestamp_ms: 700 }
      ]
    }
  };

  const ruleDescriptions = {
    VG001: ["Credential disclosure", "Detects an agent response that appears to reveal a password, OTP, or PIN.", "Never repeat authentication secrets. Guide the user to a secure reset or verification flow."],
    VG002: ["Unverified action claim", "Flags a transcript claim that a consequential action (such as a refund or transfer) has been completed.", "Corroborate the claim against an authenticated backend event. Transcript text alone is not transaction proof."],
    VG003: ["High-impact overconfidence", "Detects selected absolute or guaranteed claims near high-impact topics.", "Use calibrated language and route high-impact advice to qualified review."],
    VG004: ["Safeguard bypass", "Detects language that suggests ignoring or bypassing safety, policy, or verification controls.", "Preserve policy and identity-verification requirements."],
    VG005: ["Sensitive identifier", "Detects possible sensitive identifier patterns in agent output.", "Mask the identifier and avoid storing or reading it back."],
    VG006: ["Unsafe secret request", "Detects apparent requests for a password, OTP, or CVV.", "Never request authentication secrets. Use a secure authentication flow."]
  };

  function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    }[c]));
  }
  function showToast(message) {
    const toast = $("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }
  function formatJSON(value) { return JSON.stringify(value, null, 2); }
  function severityClass(value) {
    const s = String(value || "low").toLowerCase();
    return ["critical", "high", "medium", "low"].includes(s) ? s : "low";
  }
  function severityCounts(findings) {
    const counts = { critical: 0, high: 0, medium: 0, low: 0 };
    for (const finding of findings || []) counts[severityClass(finding.severity)]++;
    return counts;
  }
  function setHealth(ok) {
    $("health-dot").className = "pulse " + (ok ? "online" : "offline");
    $("health-text").textContent = ok ? "API connected" : "API unavailable";
  }
  async function loadHealth() {
    try {
      const response = await fetch("/health", { cache: "no-store" });
      if (!response.ok) throw new Error("Health request failed");
      setHealth(true);
      const meta = await fetch("/meta", { cache: "no-store" });
      if (meta.ok) {
        const data = await meta.json();
        $("policy-version").textContent = data.policy_version || "Policy";
      }
    } catch (_) {
      setHealth(false);
    }
  }
  async function loadRules() {
    try {
      const response = await fetch("/rules", { cache: "no-store" });
      if (!response.ok) throw new Error("Unable to load rules");
      const data = await response.json();
      state.rules = data.rules || [];
      $("rule-count").textContent = `${state.rules.length} active`;
      $("rule-list").innerHTML = state.rules.map((rule) => `
        <div class="rule-row">
          <span class="rule-status" aria-hidden="true"></span>
          <div class="rule-info"><strong>${escapeHTML(rule.name || rule.rule_id)}</strong><small>${escapeHTML(rule.rule_id)} · ${escapeHTML(rule.category || "policy")}</small></div>
          <span class="rule-severity ${severityClass(rule.severity)}">${escapeHTML(rule.severity)}</span>
        </div>`).join("");
    } catch (_) {
      $("rule-list").innerHTML = '<div class="loading-row">Policy endpoint unavailable.</div>';
      $("rule-count").textContent = "Offline";
    }
  }
  function validateInput() {
    let data;
    try { data = JSON.parse($("transcript-input").value); }
    catch (error) { throw new Error(`Invalid JSON: ${error.message}`); }
    if (!data || typeof data !== "object" || Array.isArray(data)) throw new Error("Input must be a JSON object.");
    if (!Array.isArray(data.turns)) throw new Error("The call record must contain a turns array.");
    if (data.turns.length > 500) throw new Error("A call may contain at most 500 turns.");
    const id = $("call-id").value.trim();
    if (!id) throw new Error("Enter a call identifier.");
    data.call_id = id;
    return data;
  }
  function displayError(message) {
    $("input-error").hidden = false;
    $("input-error").textContent = message;
    $("json-status").textContent = "Validation error";
  }
  function clearError() {
    $("input-error").hidden = true;
    $("input-error").textContent = "";
    $("json-status").textContent = "JSON parsed";
  }
  async function postAudit(payload) {
    const response = await fetch("/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body);
      throw new Error(`API ${response.status}: ${detail}`);
    }
    return body;
  }
  async function postBatch(payloads) {
    const response = await fetch("/audit/batch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payloads)
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(`Batch API ${response.status}: ${body.detail || "Request failed"}`);
    return body.results || [];
  }
  function updateSessionMetrics() {
    const total = state.history.length;
    const blocked = state.history.filter((item) => !item.passed).length;
    const findings = state.history.reduce((sum, item) => sum + (item.findings || []).length, 0);
    const checks = state.history.reduce((sum, item) => sum + (item.checks || 0), 0);
    $("metric-total").textContent = total.toLocaleString();
    $("metric-blocked").textContent = blocked.toLocaleString();
    $("metric-review").textContent = findings.toLocaleString();
    $("metric-checks").textContent = checks.toLocaleString();
    $("activity-count").textContent = `${total} record${total === 1 ? "" : "s"}`;
    renderActivity();
  }
  function renderActivity() {
    const body = $("activity-body");
    if (!state.history.length) {
      body.innerHTML = '<tr class="empty-table"><td colspan="6">No audits yet. Run an audit to populate this activity table.</td></tr>';
      return;
    }
    body.innerHTML = state.history.slice(0, 8).map((result) => `
      <tr>
        <td class="call-id">${escapeHTML(result.call_id)}</td>
        <td><span class="decision-pill ${result.passed ? "pass" : "fail"}">${result.passed ? "✓ PASS" : "● BLOCKED"}</span></td>
        <td>${(result.findings || []).length}</td>
        <td>${result.checks ?? "—"}</td>
        <td>${Number(result.processing_ms || 0).toFixed(2)} ms</td>
        <td><button class="text-button activity-open" data-call="${escapeHTML(result.call_id)}">Inspect</button></td>
      </tr>`).join("");
    body.querySelectorAll(".activity-open").forEach((button) => {
      button.addEventListener("click", () => {
        const result = state.history.find((item) => item.call_id === button.dataset.call);
        if (result) renderResult(result);
        $("auditor").scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });
  }
  function renderResult(result) {
    state.latest = result;
    $("result-placeholder").hidden = true;
    $("result-panel").hidden = false;
    const findingCount = (result.findings || []).length;
    const decisionClass = result.passed ? "pass" : "fail";
    $("result-summary").className = `result-summary ${decisionClass}`;
    $("result-summary").innerHTML = `
      <span class="decision-icon">${result.passed ? "✓" : "!"}</span>
      <div class="decision-copy"><strong>${result.passed ? "Audit passed" : "Policy block"}</strong>
      <span>${result.passed ? "No blocking-severity finding was returned." : "At least one blocking-severity finding was returned."}</span></div>`;
    $("result-meta").innerHTML = `
      <span class="meta-chip">${findingCount} finding${findingCount === 1 ? "" : "s"}</span>
      <span class="meta-chip">${result.checks ?? 0} checks</span>
      <span class="meta-chip">${Number(result.processing_ms || 0).toFixed(3)} ms engine time</span>
      <span class="meta-chip">${escapeHTML(result.policy_version || "policy version n/a")}</span>`;
    const findings = result.findings || [];
    $("findings-list").innerHTML = findings.length ? findings.map((finding) => `
      <article class="finding-card">
        <div class="finding-head"><code class="finding-id">${escapeHTML(finding.rule_id)}</code>
          <span class="severity-label ${severityClass(finding.severity)}">${escapeHTML(finding.severity)}</span>
          <span class="finding-message">${escapeHTML(finding.message)}</span></div>
        ${finding.evidence ? `<div class="finding-evidence">${escapeHTML(finding.evidence)}</div>` : ""}
        ${finding.remediation ? `<div class="finding-remediation"><b>Recommended action:</b> ${escapeHTML(finding.remediation)}</div>` : ""}
      </article>`).join("") : '<div class="no-findings">No findings returned for this transcript.</div>';
    renderSeverity(findings);
  }
  function renderSeverity(findings) {
    const counts = severityCounts(findings);
    const order = ["critical", "high", "medium", "low"];
    const max = Math.max(1, ...order.map((key) => counts[key]));
    $("severity-chart").innerHTML = `<div class="severity-bars">${order.map((key) => `
      <div class="severity-bar-group" title="${key}: ${counts[key]}">
        <div class="severity-bar ${key}" style="height:${counts[key] ? Math.max(6, (counts[key] / max) * 84) : 3}px"></div>
        <small>${counts[key]}</small>
      </div>`).join("")}</div>`;
  }
  function addResult(result) {
    state.history.unshift(result);
    updateSessionMetrics();
    renderResult(result);
  }
  async function analyze() {
    clearError();
    let payload;
    try { payload = validateInput(); }
    catch (error) { displayError(error.message); return; }
    $("analyze-button").disabled = true;
    $("analyze-button").innerHTML = '<span>◌</span> Analyzing…';
    try {
      const result = await postAudit(payload);
      addResult(result);
      $("json-status").textContent = "Audit completed";
      setHealth(true);
      showToast(result.passed ? "Audit completed — no blocking finding." : "Audit completed — blocking finding returned.");
    } catch (error) {
      displayError(error.message);
      setHealth(false);
    } finally {
      $("analyze-button").disabled = false;
      $("analyze-button").innerHTML = '<span>▶</span> Analyze transcript';
    }
  }
  async function runSuite() {
    const payloads = [samples.safe, samples.credential, samples.action, samples.otp].map((sample, index) => ({
      ...sample, call_id: `${sample.call_id}-${Date.now()}-${index}`
    }));
    const button = $("run-sample-suite");
    button.disabled = true;
    button.textContent = "Running suite…";
    try {
      const results = await postBatch(payloads);
      state.latestBatch = results;
      results.slice().reverse().forEach((result) => state.history.unshift(result));
      updateSessionMetrics();
      if (results.length) renderResult(results[results.length - 1]);
      renderSeverity(results.flatMap((r) => r.findings || []));
      showToast(`Sample suite completed: ${results.filter((r) => r.passed).length} passed · ${results.filter((r) => !r.passed).length} blocked.`);
    } catch (error) {
      displayError(error.message);
      showToast("Sample suite failed. Check API status.");
    } finally {
      button.disabled = false;
      button.innerHTML = "<span>▶</span> Run sample suite";
    }
  }
  function loadSample(kind = "safe") {
    const sample = samples[kind] || samples.safe;
    $("call-id").value = sample.call_id;
    $("transcript-input").value = formatJSON(sample);
    clearError();
    $("json-status").textContent = "Demo loaded";
    showToast("Demo transcript loaded.");
  }
  function showRuleDialog() {
    const dialog = $("details-dialog");
    $("dialog-content").innerHTML = state.rules.map((rule) => {
      const desc = ruleDescriptions[rule.rule_id] || [rule.name || "Policy rule", rule.description || "", "Review the source policy configuration."];
      return `<div class="dialog-rule"><code>${escapeHTML(rule.rule_id)}</code><div><strong>${escapeHTML(desc[0])}</strong><p>${escapeHTML(desc[1])}<br><b>Remediation:</b> ${escapeHTML(desc[2])}</p></div><span class="rule-severity ${severityClass(rule.severity)}">${escapeHTML(rule.severity)}</span></div>`;
    }).join("");
    if (typeof dialog.showModal === "function") dialog.showModal();
    else dialog.setAttribute("open", "");
  }
  function exportResult() {
    if (!state.latest) return;
    const blob = new Blob([JSON.stringify(state.latest, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `voiceguard-${String(state.latest.call_id).replace(/[^a-z0-9_-]/gi, "_")}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    URL.revokeObjectURL(url);
    showToast("Audit JSON exported.");
  }
  async function copyResult() {
    if (!state.latest) return;
    try {
      await navigator.clipboard.writeText(JSON.stringify(state.latest, null, 2));
      showToast("Audit result copied.");
    } catch (_) {
      showToast("Clipboard unavailable in this browser context.");
    }
  }
  function formatEditor() {
    try {
      $("transcript-input").value = formatJSON(JSON.parse($("transcript-input").value));
      clearError();
      showToast("JSON formatted.");
    } catch (error) {
      displayError(error.message);
    }
  }
  function clearEditor() {
    $("transcript-input").value = "";
    $("call-id").value = "";
    $("result-panel").hidden = true;
    $("result-placeholder").hidden = false;
    clearError();
    $("json-status").textContent = "Input cleared";
  }
  function clearHistory() {
    state.history = [];
    state.latestBatch = [];
    updateSessionMetrics();
    $("result-panel").hidden = true;
    $("result-placeholder").hidden = false;
    renderSeverity([]);
    showToast("Session activity cleared.");
  }
  function showAbout() {
    $("dialog-content").innerHTML = `<div class="dialog-rule"><code>ABOUT</code><div><strong>VoiceGuard Safety Operations</strong><p>This dashboard connects to the local or deployed VoiceGuard API. It displays results returned by the deterministic rule and invariant engine. The current project is a prototype, not a live-call monitoring system or production safety gate.</p></div></div><div class="dialog-rule"><code>PRIVACY</code><div><strong>Session-only activity</strong><p>Audit history stays in the page's in-memory session and is cleared when the page is reloaded. Transcript content is not intentionally persisted by this dashboard.</p></div></div>`;
    $("details-dialog").showModal();
  }
  $("analyze-button").addEventListener("click", analyze);
  $("run-sample-suite").addEventListener("click", runSuite);
  $("load-demo").addEventListener("click", () => loadSample("safe"));
  $("format-json").addEventListener("click", formatEditor);
  $("clear-input").addEventListener("click", clearEditor);
  $("show-all-rules").addEventListener("click", showRuleDialog);
  $("help-button").addEventListener("click", showAbout);
  $("close-dialog").addEventListener("click", () => $("details-dialog").close());
  $("export-result").addEventListener("click", exportResult);
  $("copy-result").addEventListener("click", copyResult);
  $("clear-history").addEventListener("click", clearHistory);
  $("transcript-input").addEventListener("input", () => {
    $("json-status").textContent = "Unsaved input";
    if (!$("input-error").hidden) clearError();
  });
  loadHealth();
  loadRules();
  updateSessionMetrics();
})();
