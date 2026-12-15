"use strict";

const el = (id) => document.getElementById(id);
const state = { portfolios: [], products: [], campaigns: [], editingCampaignId: null };

async function api(path, data, method = "POST") {
  const headers = { Authorization: "Bearer " + el("adminToken").value };
  if (data !== undefined) headers["Content-Type"] = "application/json";
  const response = await fetch(path, {
    method: data === undefined ? "GET" : method,
    headers,
    body: data === undefined ? undefined : JSON.stringify(data),
    cache: "no-store"
  });
  if (!response.ok) {
    let detail = "";
    try { detail = (await response.json()).error || ""; } catch (_) { }
    throw new Error("HTTP " + response.status + (detail ? " - " + detail : ""));
  }
  return response.json();
}

function setOptions(id, items) {
  const select = el(id);
  const previous = select.value;
  select.replaceChildren(...items.map((item) => {
    const option = document.createElement("option");
    option.value = item.id;
    option.textContent = item.name;
    return option;
  }));
  if ([...select.options].some(option => option.value === previous)) select.value = previous;
}

function render() {
  setOptions("portfolioFilter", [{ id: "", name: "Todos os portfolios" }, ...state.portfolios]);
  setOptions("portfolios", state.portfolios);
  const selectedPortfolio = el("portfolioFilter").value;
  const visibleProducts = selectedPortfolio
    ? state.products.filter(p => String(p.portfolio_id) === selectedPortfolio)
    : state.products;
  setOptions("products", visibleProducts);
  const allowed = new Set(visibleProducts.map(p => p.id));
  const campaigns = state.campaigns.filter(c => allowed.has(c.product_id));
  const list = el("list");
  list.replaceChildren();

  if (!campaigns.length) {
    list.textContent = "Nenhuma campanha para este contexto.";
    return;
  }
  for (const campaign of campaigns) {
    const row = document.createElement("div");
    row.className = "campaign-row";
    const label = document.createElement("span");
    label.textContent = campaign.name + " / " + campaign.external_id;
    const contract = document.createElement("button");
    contract.type = "button";
    contract.textContent = "Contrato";
    contract.addEventListener("click", () => showContract(campaign.id, "tracking"));
    const preflight = document.createElement("button");
    preflight.type = "button";
    preflight.textContent = "Preflight";
    preflight.addEventListener("click", () => showContract(campaign.id, "preflight"));
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "Editar";
    edit.addEventListener("click", () => openCampaignEdit(campaign));
    row.append(label, contract, preflight, edit);
    list.append(row);
  }
}

function openCampaignEdit(campaign) {
  state.editingCampaignId = campaign.id;
  const form = el("campaignEdit");
  form.elements.name.value = campaign.name;
  for (const field of ["landing_url", "checkout_url", "meta_campaign_id",
                      "hotmart_product_id", "hotmart_offer_id", "utm_campaign"]) {
    form.elements[field].value = campaign[field] || "";
  }
  const enabled = new Set(campaign.events_enabled || []);
  for (const box of form.querySelectorAll('input[name="events_enabled"]')) {
    box.checked = enabled.has(box.value);
  }
  el("campaignEditSection").hidden = false;
  el("campaignEditSection").scrollIntoView({behavior:"smooth",block:"start"});
}

el("cancelCampaignEdit").addEventListener("click", () => {
  state.editingCampaignId = null;
  el("campaignEditSection").hidden = true;
});

el("campaignEdit").addEventListener("submit", async event => {
  event.preventDefault();
  if (state.editingCampaignId == null) return;
  const fields = new FormData(event.currentTarget);
  const payload = Object.fromEntries(fields);
  payload.events_enabled = fields.getAll("events_enabled");
  try {
    await api("/api/campaigns/" + state.editingCampaignId, payload, "PATCH");
    state.editingCampaignId = null;
    el("campaignEditSection").hidden = true;
    await refresh();
    el("status").textContent = "Configuracao atualizada no Intelligence.";
  } catch (error) {
    el("status").textContent = "Falha ao atualizar: " + error.message;
  }
});

async function showContract(id, kind) {
  const result = el("tracking");
  result.textContent = "Consultando...";
  try {
    result.textContent = JSON.stringify(await api("/api/campaigns/" + id + "/" + kind), null, 2);
  } catch (error) {
    result.textContent = "Consulta indisponivel: " + error.message;
  }
}

async function refresh() {
  try {
    const [portfolios, products, campaigns] = await Promise.all(
      ["/api/portfolios", "/api/products", "/api/campaigns"].map(path => api(path))
    );
    state.portfolios = portfolios;
    state.products = products;
    state.campaigns = campaigns;
    render();
    el("status").textContent = "";
  } catch (error) {
    el("status").textContent = "Acesso administrativo pendente: " + error.message;
  }
}

for (const [id, path] of [
  ["portfolio", "portfolios"],
  ["product", "products"],
  ["campaign", "campaigns"]
]) {
  el(id).addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = new FormData(form);
    const data = Object.fromEntries(fields);
    if (path === "campaigns") data.events_enabled = fields.getAll("events_enabled");
    try {
      await api("/api/" + path, data);
      form.reset();
      await refresh();
      el("status").textContent = "Cadastro registrado no Intelligence.";
    } catch (error) {
      el("status").textContent = "Nao foi possivel registrar: " + error.message;
    }
  });
}
el("adminToken").addEventListener("change", refresh);
el("portfolioFilter").addEventListener("change", render);

fetch("/health", {cache:"no-store"})
  .then(r => { el("health").textContent = r.ok ? "Banco conectado" : "Banco pendente"; })
  .catch(() => { el("health").textContent = "Banco indisponivel"; });

refresh();
