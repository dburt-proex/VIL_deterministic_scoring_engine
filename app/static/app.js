const $ = (id) => document.getElementById(id);

const routeClass = (route) => `route-badge route-${route}`;
let latestResult = null;
let examples = [];

async function getJson(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${detail}`);
  }
  return response.json();
}

function setStatus(message, isError = false) {
  $("statusMessage").textContent = message;
  $("statusMessage").classList.toggle("error", isError);
}

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  if (className) element.className = className;
  return element;
}

function renderMetrics(metrics) {
  $("totalSignals").textContent = metrics.total_signals ?? 0;
  $("averageScore").textContent = (metrics.average_vil_score ?? 0).toFixed(1);
  $("passRate").textContent = `${metrics.pass_rate ?? 0}%`;
  $("reviewLoad").textContent = metrics.review_load ?? 0;
  $("haltCount").textContent = metrics.halt_count ?? 0;
}

function renderResult(result) {
  latestResult = result;
  const card = node("div", undefined, "score-card");
  card.append(node("span", result.route, routeClass(result.route)));
  card.append(node("div", result.vil_score.toFixed(1), "score-main"));
  card.append(node("p", result.reason, "reason"));

  const breakdown = node("div", undefined, "breakdown");
  for (const [label, value] of [
    ["Weighted Signal", result.weighted_signal_score],
    ["Verifiability Cap", result.verifiability_score],
  ]) {
    const item = node("div");
    item.append(node("span", label), node("strong", value.toFixed(1)));
    breakdown.append(item);
  }
  card.append(breakdown);

  const details = node("div", undefined, "breakdown");
  for (const [label, value] of [
    ["Signal Type", result.signal_type],
    ["Source", result.source],
  ]) {
    const item = node("div");
    item.append(node("span", label), node("strong", value));
    details.append(item);
  }
  card.append(details);
  card.append(node("p", `Recommended action: ${result.recommended_action}`, "reason"));
  card.append(node("p", `Audit: ${result.audit.audit_id}`, "reason"));
  const copyButton = node("button", "Copy decision JSON", "secondary");
  copyButton.type = "button";
  copyButton.id = "copyResultBtn";
  card.append(copyButton);
  const container = $("latestResult");
  container.className = "";
  container.replaceChildren(card);
}

function renderAudits(audits) {
  const rows = audits.map((item) => {
    const row = document.createElement("tr");
    const routeCell = document.createElement("td");
    routeCell.append(node("span", item.route, routeClass(item.route)));
    row.append(routeCell);
    for (const value of [
      item.vil_score.toFixed(1),
      item.signal_type,
      item.source,
      item.reason,
    ]) {
      row.append(node("td", value));
    }
    return row;
  });
  if (!rows.length) {
    const row = document.createElement("tr");
    row.append(node("td", "No audit records match these filters.", undefined));
    row.firstChild.colSpan = 5;
    rows.push(row);
  }
  $("auditRows").replaceChildren(...rows);
}

function buildPayload() {
  const riskFlags = $("riskFlags").value
    .split(",")
    .map((value) => value.trim())
    .filter(Boolean);

  const metadata = {};
  if ($("industry").value.trim()) metadata.industry = $("industry").value.trim();
  if ($("workflow").value.trim()) metadata.workflow = $("workflow").value.trim();

  return {
    source: $("source").value.trim(),
    signal_type: $("signalType").value,
    content: $("content").value.trim(),
    metadata,
    source_pointers: [{ type: "dashboard", value: "manual commercial dashboard intake" }],
    risk_flags: riskFlags,
  };
}

function filterParams(limit = 25) {
  const params = new URLSearchParams({ limit: String(limit) });
  if ($("auditRoute").value) params.set("route", $("auditRoute").value);
  if ($("auditFrom").value) params.set("from", $("auditFrom").value);
  if ($("auditTo").value) params.set("to", $("auditTo").value);
  if ($("auditSearch").value.trim()) params.set("search", $("auditSearch").value.trim());
  return params;
}

async function refreshDashboard() {
  const [metrics, audits] = await Promise.all([
    getJson("/metrics"),
    getJson(`/audits?${filterParams().toString()}`),
  ]);
  renderMetrics(metrics);
  renderAudits(audits);
}

async function loadExamples() {
  examples = await getJson("/examples");
  const select = $("exampleSelect");
  for (const example of examples) {
    const option = node("option", example.title);
    option.value = example.id;
    select.append(option);
  }
}

function applyExample(example) {
  const signal = example.signal;
  $("source").value = signal.source;
  $("signalType").value = signal.signal_type;
  $("content").value = signal.content;
  $("industry").value = signal.metadata?.industry ?? "";
  $("workflow").value = signal.metadata?.workflow ?? "";
  $("riskFlags").value = (signal.risk_flags ?? []).join(", ");
  setStatus(`Loaded ${example.title} example.`);
}

async function downloadAuditExport(format) {
  const params = filterParams(10000);
  params.set("format", format);
  const response = await fetch(`/audits/export?${params.toString()}`);
  if (!response.ok) throw new Error(`${response.status} ${response.statusText}`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `vil-audits.${format}`;
  link.click();
  URL.revokeObjectURL(url);
}

$("scoreForm").addEventListener("submit", async (event) => {
  event.preventDefault();
  setStatus("Scoring signal…");
  try {
    const result = await getJson("/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(buildPayload()),
    });
    renderResult(result);
    await refreshDashboard();
    setStatus("Decision recorded in the audit ledger.");
  } catch (error) {
    setStatus(error.message, true);
  }
});

$("scoreForm").addEventListener("reset", () => {
  latestResult = null;
  $("exampleSelect").value = "";
  $("latestResult").className = "empty";
  $("latestResult").textContent = "Score a signal to generate a VIL decision.";
});

$("exampleSelect").addEventListener("change", () => {
  const example = examples.find((item) => item.id === $("exampleSelect").value);
  if (example) applyExample(example);
});

$("refreshBtn").addEventListener("click", () => {
  refreshDashboard().then(() => setStatus("Audit ledger refreshed."))
    .catch((error) => setStatus(error.message, true));
});

for (const id of ["auditRoute", "auditFrom", "auditTo"]) {
  $(id).addEventListener("change", () => {
    refreshDashboard().catch((error) => setStatus(error.message, true));
  });
}
$("auditSearch").addEventListener("input", () => {
  clearTimeout($("auditSearch").searchTimer);
  $("auditSearch").searchTimer = setTimeout(() => {
    refreshDashboard().catch((error) => setStatus(error.message, true));
  }, 250);
});

$("exportJsonBtn").addEventListener("click", () => {
  downloadAuditExport("json").catch((error) => setStatus(error.message, true));
});
$("exportCsvBtn").addEventListener("click", () => {
  downloadAuditExport("csv").catch((error) => setStatus(error.message, true));
});

$("latestResult").addEventListener("click", async (event) => {
  if (event.target.id !== "copyResultBtn" || !latestResult) return;
  try {
    await navigator.clipboard.writeText(JSON.stringify(latestResult, null, 2));
    setStatus("Latest decision copied as JSON.");
  } catch (error) {
    setStatus(`Unable to copy decision: ${error.message}`, true);
  }
});

Promise.all([loadExamples(), refreshDashboard()])
  .catch((error) => setStatus(error.message, true));
