"use strict";
const $ = id => document.getElementById(id);
let session, selected, current, page = 1, busy = false;
const label = value => String(value ?? "Unavailable").replaceAll("_", " ");

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
async function request(url, payload) {
  const options = payload ? {method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify(payload)} : {};
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}
function showError(error) { $("notice").textContent = error.message; }
function renderCounts(counts) {
  $("verified").textContent = counts.verified;
  $("evaluation").textContent = `${counts.verified}/20 verified interactions · ${counts.reversals}/5 verified reversals`
    + (counts.rehearsal ? ` · ${counts.rehearsal} rehearsal turns` : ` · ${counts.pending} awaiting verification`);
}
function pill(text) { return element("span", label(text), "pill " + text); }
function highlight() {
  for (const row of $("products").rows) row.classList.toggle("selected", row.dataset.item === selected);
}
async function discover() {
  const query = new URLSearchParams(new FormData($("search")));
  query.set("page", page);
  const data = await request("/api/products?" + query);
  $("catalog").textContent = data.catalog_size.toLocaleString();
  $("scored").textContent = data.scored.toLocaleString();
  $("mode").textContent = data.mode === "human" ? "Human evaluation" : "Rehearsal";
  $("total").textContent = `${data.total.toLocaleString()} matches`;
  $("page").textContent = `Page ${page} of ${Math.max(1, Math.ceil(data.total / 15))}`;
  $("prev").disabled = page <= 1;
  $("next").disabled = page * 15 >= data.total;
  const category = $("search").elements.category;
  if (category.options.length === 1) for (const name of data.categories) category.add(new Option(name, name));
  const rows = data.products.map(row => {
    const tr = element("tr");
    tr.dataset.item = row.item;
    const item = element("td");
    const button = element("button", row.item);
    button.type = "button";
    button.onclick = () => turn("select", {}, row.item);
    item.append(button, element("small", row.category));
    tr.append(element("td", row.rank ?? "—"), item,
      element("td", row.prediction?.predicted_tier ?? "—"),
      element("td", row.prediction ? row.prediction.ranking_score.toFixed(4) : "—"));
    return tr;
  });
  $("products").replaceChildren(...rows);
  highlight();
  renderCounts(data.counts);
}
function inspect(node) {
  const data = node.data;
  const title = element("h2", label(node.kind));
  const fields = [];
  for (const [key, value] of Object.entries(data)) {
    if (value === null || value === undefined || key === "kind") continue;
    if (key === "url" && typeof value === "string" && value.startsWith("https://fred.stlouisfed.org/")) {
      const link = element("a", "Open source");
      link.href = value;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      fields.push(link);
    } else {
      fields.push(element("pre", `${label(key)}\n${typeof value === "object" ? JSON.stringify(value, null, 2) : value}`));
    }
  }
  $("inspector").replaceChildren(title, ...fields);
}
function drawGraph(trace) {
  const nodes = new Map(trace.nodes.map(node => [node.id, node]));
  const rows = trace.claims.map(claim => {
    const row = element("div", undefined, "graph-row");
    const button = element("button", claim.claim);
    button.onclick = () => inspect(nodes.get(claim.id));
    const edges = element("div", undefined, "edges");
    for (const edge of trace.edges.filter(edge => edge.to === claim.id && edge.relation !== "assessed_for")) {
      const node = nodes.get(edge.from);
      const name = node.kind === "buyer_attestation" ? "Buyer assertion"
        : node.kind === "market_observation" ? "Market retrieval" : label(node.kind);
      const reliability = node.data.verification?.reliability || node.data.reliability;
      const source = element("button", `${name} · ${label(edge.relation)}${reliability ? " · " + reliability : ""}`, edge.relation);
      source.onclick = () => inspect(node);
      edges.append(source);
    }
    row.append(button, edges, pill(claim.status));
    return row;
  });
  const decision = element("button", `Recommendation → ${trace.conclusion}`);
  decision.onclick = () => inspect(nodes.get("conclusion"));
  rows.push(decision);
  if (nodes.has("prediction")) {
    const prediction = element("button", "Commercial prediction");
    prediction.onclick = () => inspect(nodes.get("prediction"));
    rows.push(prediction);
  }
  $("graph").replaceChildren(...rows);
  $("inspector").replaceChildren();
}
function populate(select, options, active) {
  const picked = active || select.value;
  if (!select.options.length) {
    for (const [code, description] of Object.entries(options)) select.add(new Option(`${code} · ${description}`, code));
  }
  if (picked) select.value = picked;
}
function render(data) {
  current = data;
  const trace = data.trace;
  const prediction = trace.commercial_prediction;
  $("detail").hidden = false;
  $("selection").textContent = `${trace.product.item_id} · ${trace.product.shop_main_cate}`;
  $("recommendation").className = "pill " + trace.conclusion;
  $("recommendation").textContent = "Recommendation · " + trace.conclusion;
  $("summary").replaceChildren(...[
    ["Commercial rank", data.rank ?? "Unavailable"], ["Predicted tier", prediction?.predicted_tier ?? "Unavailable"],
    ["Ranking score", prediction?.ranking_score.toFixed(4) ?? "Unavailable"], ["Listing eligibility", trace.eligibility],
  ].map(([key, value]) => {
    const node = element("div");
    node.append(element("small", key), element("strong", value));
    return node;
  }));
  $("messages").replaceChildren(...data.messages.map(turn => {
    const box = element("div", undefined, "message");
    box.append(element("b", turn.buyer), element("p", turn.reply));
    return box;
  }), element("p", trace.uncertainty, "muted"));
  if (data.change.overturned) {
    $("messages").append(element("p", `Overturned: ${data.change.initial} → ${data.change.revised}. ${data.change.reason}.`, "message"));
  }
  $("messages").scrollTop = $("messages").scrollHeight;
  populate($("challenge").elements.code, data.checks, data.active);
  populate($("override").elements.code, Object.fromEntries(Object.entries(data.reasons).map(([key, value]) => [key, value.name])));
  $("submit").hidden = !data.active;
  $("audit").textContent = data.audit_context.reason
    ? `${data.audit_context.reason.desc} · Historical disagreements for this reason: ${data.audit_context.historical_disagreements}` : "";
  $("history").replaceChildren(...(data.overrides.length ? data.overrides.map(record =>
    element("p", `${record.decision.toUpperCase()} · ${record.code} · ${record.reason} · ${record.recorded_at}`, "message"))
    : [element("p", "No buyer overrides in this session.", "message")]));
  drawGraph(trace);
  highlight();
  renderCounts(data.counts);
}
async function turn(action, values = {}, item = selected) {
  if (busy) return false;
  busy = true;
  $("notice").textContent = action === "market" ? "Retrieving category evidence…" : "";
  try {
    const data = await request("/api/turn", {session, item, action, ...values});
    selected = item;
    render(data);
    $("notice").textContent = "";
    return true;
  } catch (error) {
    showError(error);
    return false;
  } finally {
    busy = false;
  }
}
$("search").onsubmit = event => { event.preventDefault(); page = 1; discover().catch(showError); };
$("prev").onclick = () => { page -= 1; discover().catch(showError); };
$("next").onclick = () => { page += 1; discover().catch(showError); };
for (const id of ["chat", "cap", "challenge", "submit", "override"]) {
  $(id).onsubmit = async event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.target));
    if (id === "submit") values.code = current.active;
    if (await turn(id, values) && ["chat", "submit", "override"].includes(id)) event.target.reset();
  };
}
for (const button of document.querySelectorAll("[data-action]")) button.onclick = () => turn(button.dataset.action);
for (const button of document.querySelectorAll("[data-tab]")) button.onclick = () => {
  for (const tab of document.querySelectorAll(".tab")) tab.hidden = tab.id !== button.dataset.tab;
  for (const control of document.querySelectorAll("[data-tab]")) control.setAttribute("aria-pressed", String(control === button));
};
(async () => {
  session = (await request("/api/session", {})).session;
  await discover();
})().catch(showError);
