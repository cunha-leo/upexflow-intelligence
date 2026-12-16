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
    label.textContent = campaign.name + " / " + campaign.external_id +
      (campaign.market ? " ? " + campaign.market.toUpperCase() : "") +
      (campaign.legacy_status ? " ? Cat?logo: " + campaign.legacy_status : "");
    const contract = document.createElement("button");
    contract.type = "button";
    contract.textContent = "Contrato";
    contract.addEventListener("click", () => showContract(campaign.id, "tracking"));
    const preflight = document.createElement("button");
    preflight.type = "button";
    preflight.textContent = "Preflight";
    preflight.addEventListener("click", () => showContract(campaign.id, "preflight"));
    const meta = document.createElement("button");
    meta.type="button";
    meta.textContent="Meta";
    meta.addEventListener("click",async()=>{
      const output=el("tracking");
      output.textContent="Consultando Meta em modo leitura...";
      try {
        const result=await api("/api/integrations/meta?campaign_id="+campaign.id+"&days=7");
        output.textContent=JSON.stringify(result,null,2);
      }catch(error){output.textContent="Meta indispon?vel: "+error.message;}
    });
    const edit = document.createElement("button");
    edit.type = "button";
    edit.textContent = "Editar";
    edit.addEventListener("click", () => openCampaignEdit(campaign));
    row.append(label, contract, preflight, meta, edit);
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

async function loadCreativeView(kind) {
  const campaign = el("creativeCampaign").value;
  const target=el("creativeResult");
  target.replaceChildren();
  if(!campaign){target.textContent="Selecione uma campanha com hist?rico validado.";return;}
  target.textContent="Consultando fonte legada em modo leitura...";
  try {
    const doc=await api("/api/operations/"+kind+"?campaign="+encodeURIComponent(campaign)+"&days=3");
    target.replaceChildren();
    const notice=document.createElement("p");
    notice.className="note";
    notice.textContent="Origem: "+doc.source+" | Estado: "+doc.state+
      " | Depend?ncia do legado: "+(doc.legacy_required?"sim":"n?o");
    target.append(notice);
    if(!(doc.rows||[]).length){
      const empty=document.createElement("p");empty.textContent="Nenhum registro dispon?vel para este recorte.";
      target.append(empty);return;
    }
    for(const entry of doc.rows){
      const box=document.createElement("div");box.className="creative-record";
      const title=document.createElement("strong");
      title.textContent=entry.name||entry.label||entry.hypothesis||entry.key||"Registro";
      box.append(title);
      const details=document.createElement("div");
      details.className="native-metrics";
      for(const [key,value] of Object.entries(entry.metrics||entry.performance||{})){
        const metric=document.createElement("span");
        metric.textContent=key.replaceAll("_"," ")+": "+value;
        details.append(metric);
      }
      box.append(details);
      const status=document.createElement("small");
      status.textContent=entry.state||entry.effective_status||"";
      box.append(status);
      target.append(box);
    }
  }catch(error){target.textContent="Consulta indispon?vel: "+error.message;}
}
for(const [id,kind] of [["loadCreatives","creatives"],["loadLab","lab"],["loadExperiments","experiments"]]){
  el(id).addEventListener("click",()=>loadCreativeView(kind));
}

function showHistoryChart(item) {
  const target=el("historyChart");
  target.replaceChildren();
  const heading=document.createElement("strong");
  heading.textContent=item.campaign_key + " / " + item.window_days + " dia(s)";
  target.append(heading);
  const metrics=[
    ["Visitas",item.summary?.visits],
    ["Cliques no checkout",item.summary?.checkout_click],
    ["Interesses no app",item.summary?.app_interest_click]
  ].filter(([_,value])=>typeof value==="number" && Number.isFinite(value) && value>=0);
  if (!metrics.length) {
    const notice=document.createElement("p");
    notice.textContent="Nenhuma m\u00e9trica agregada neste snapshot.";
    target.append(notice);
    return;
  }
  const maximum=Math.max(1,...metrics.map(([_,value])=>value));
  for (const [name,value] of metrics) {
    const row=document.createElement("div");row.className="chart-row";
    const title=document.createElement("span");
    title.textContent=name+" ? "+value.toLocaleString("pt-BR");
    const track=document.createElement("div");track.className="chart-track";
    const fill=document.createElement("div");fill.className="chart-fill";
    fill.style.width=Math.max(0,Math.min(100,100*value/maximum))+"%";
    track.append(fill);row.append(title,track);target.append(row);
  }
  const note=document.createElement("small");
  note.textContent="Volumes de eventos distintos, sem deduplica\u00e7\u00e3o de compras. Snapshot hist\u00f3rico, n\u00e3o leitura em tempo real.";
  target.append(note);
}

function renderSourceDaily(doc){
  const target=el("sourceDaily");
  target.replaceChildren();
  const all=doc.items||[];
  const sources=new Map();
  let newest="";
  for(const item of all){
    const key=item.source_db;
    if(!sources.has(key))sources.set(key,{visits:0,cta:0,checkout:0,days:new Set(),campaigns:new Set()});
    const total=sources.get(key);
    total.visits+=Number(item.page_view_visits||0);
    total.cta+=Number(item.cta_visits||0);
    total.checkout+=Number(item.checkout_visits||0);
    total.days.add(item.event_day);total.campaigns.add(item.campaign_key);
    if(item.synced_at && String(item.synced_at)>newest)newest=String(item.synced_at);
  }
  el("sourceLastSync").textContent="Origem: importa??o de bases existentes. ?ltimo sync: "+
    (newest?newest.slice(0,19).replace("T"," ")+" UTC":"n?o informado")+
    " | Dados em lote; n?o ? streaming.";
  if(!sources.size){target.textContent="Nenhum extrato agregado encontrado.";return;}
  const labels={"mapa_analytics":"MAPA","trade_analytics":"Trade","pressopen_analytics":"PressOpen / Travessas"};
  for(const [key,entry] of sources){
    const card=document.createElement("div");card.className="source-card";
    const title=document.createElement("strong");title.textContent=labels[key]||key;card.append(title);
    const stats=[
      ["Visitas-dia",entry.visits],["CTA-dia",entry.cta],
      ["Checkout-dia",entry.checkout],["Campanhas rastreadas",entry.campaigns.size]
    ];
    const list=document.createElement("div");list.className="source-stat-list";
    for(const [name,value] of stats){
      const element=document.createElement("div");
      const label=document.createElement("small");label.textContent=name;
      const count=document.createElement("strong");count.textContent=String(value);
      element.append(label,count);list.append(element);
    }
    card.append(list);
    target.append(card);
  }
}

function renderNativeCampaigns(doc) {
  const container = el("nativeCampaigns");
  container.replaceChildren();
  const rows = doc.campaigns || [];
  if (!rows.length) {
    container.textContent = "Nenhuma campanha cadastrada.";
    return;
  }
  for (const entry of rows) {
    const row = document.createElement("div");
    row.className = "native-row";
    const title = document.createElement("strong");
    title.textContent = entry.name + " / " + entry.product;
    const campaign = document.createElement("span");
    campaign.textContent = entry.external_id;
    const metrics = document.createElement("div");
    metrics.className = "native-metrics";
    const items = [
      ["Visitas", entry.observed_visits],["CTA",entry.cta_visits],
      ["Checkout",entry.checkout_visits],["Eventos",entry.event_count]
    ];
    for (const [name, value] of items) {
      const metric = document.createElement("span");
      metric.textContent = name + ": " + (Number.isInteger(value) ? value : "n/d");
      metrics.append(metric);
    }
    row.append(title,campaign,metrics);
    container.append(row);
  }
}

function renderDiagnosticsAggregate(doc){
  const target=el("diagnosticsAggregate");
  target.replaceChildren();
  if(!doc.available){target.textContent="Resumo ainda n?o importado.";return;}
  const pairs=[
    ["Recebidos",doc.summary?.submissions],
    ["Analisados",doc.summary?.analyzed],
    ["PDFs prontos",doc.summary?.pdf_ready],
    ["Aceitos pelo Desk",doc.summary?.desk_accepted],
    ["Aceitos por e-mail",doc.summary?.email_accepted],
    ["Pendentes",doc.summary?.pending]
  ];
  for(const [name,value] of pairs){
    const card=document.createElement("div");card.className="diagnostic-stat";
    const label=document.createElement("small");label.textContent=name;
    const count=document.createElement("strong");count.textContent=Number.isInteger(value)?String(value):"n/d";
    card.append(label,count);target.append(card);
  }
}

function renderDataQuality(doc) {
  const target=el("qualitySummary");
  target.replaceChildren();
  const values=doc.quality_flags || {};
  const pairs=[
    ["Cat?logo", values.catalog],["Hist?rico",values.historical_analytics],
    ["Eventos da landing",values.native_landing_ingestion],
    ["Meta",values.meta_external_sync],["Compras Hotmart",values.hotmart_unique_purchases],
    ["Carrinhos",values.cart_recovery],["Authelia",values.security_gateway]
  ];
  for(const [name,code] of pairs){
    const item=document.createElement("div");
    const title=document.createElement("span");
    title.textContent=name;
    const status=document.createElement("small");
    status.textContent=code==="not_verified"?"N?o homologado":
      code==="imported_unreconciled"?"Importado / conferir":
      code==="stored_snapshot_not_live"?"Snapshot hist?rico":
      code==="managed_by_existing_n8n"?"Workflow externo n8n":code || "Indispon?vel";
    item.append(title,status);
    target.append(item);
  }
}

async function loadOperations() {
  const show = (id, value) => { el(id).textContent = value; };
  const days = el("opsDays").value;
  try {
    const [ops, diagnostics, history, native, quality, sourceDaily, diagnosticNative] = await Promise.all([
      api("/api/operations/overview?days=" + days),
      api("/api/operations/diagnostics?days=30"),
      api("/api/operations/history"),
      api("/api/insights/native?days=" + days),
      api("/api/insights/quality"),
      api("/api/insights/source-daily?days=" + days),
      api("/api/diagnostics/aggregate")
    ]);
    renderDiagnosticsAggregate(diagnosticNative);
    renderSourceDaily(sourceDaily);
    renderNativeCampaigns(native);
    renderDataQuality(quality);
    el("nativeNotice").textContent = native.warning + " Indicadores nativos se limitam a eventos efetivamente armazenados.";
    const archive = el("historyList");
    archive.replaceChildren();
    const historical = history.items || [];
    const uniqueKeys=[...new Set(historical.map(x=>x.campaign_key).filter(Boolean))];
    setOptions("creativeCampaign",[{id:"",name:"Selecione a campanha"},...uniqueKeys.map(key=>({id:key,name:key}))]);
    if (!historical.length) archive.textContent = "Sem hist\u00f3rico agregado dispon\u00edvel.";
    for (const item of historical) {
      const box = document.createElement("div");
      box.className = "history-row";
      const title = document.createElement("strong");
      title.textContent = item.campaign_key;
      const counts = document.createElement("span");
      const visits = Number.isInteger(item.summary?.visits) ? String(item.summary.visits) : "n/d";
      const checkout = Number.isInteger(item.summary?.checkout_click) ? String(item.summary.checkout_click) : "n/d";
      counts.textContent = item.window_days + " dia(s) ? Visitas: " + visits + " ? Cliques checkout: " + checkout;
      const date = document.createElement("span");
      date.textContent = "Snapshot hist\u00f3rico: " + (item.saved_at || "data n\u00e3o informada");
      const plot=document.createElement("button");
      plot.type="button";plot.textContent="Ver gráfico";
      plot.addEventListener("click",()=>showHistoryChart(item));
      box.append(title, counts, date, plot);
      archive.append(box);
    }
    if (historical.length) showHistoryChart(historical[0]);
    const numbers = ops.registry || {};
    for (const [id,key] of [
      ["kpiPortfolios","portfolios"],["kpiProducts","products"],
      ["kpiCampaigns","campaigns"],["kpiActive","legacy_active"],
      ["kpiEvents","events"]]) {
      show(id, Number.isInteger(numbers[key]) ? String(numbers[key]) : "?");
    }
    const legacy = ops.legacy || {};
    show("qLegacy", legacy.reachable ? "Leitura dispon\u00edvel" : "Indispon\u00edvel");
    show("qMeta", legacy.meta_available ? "Fonte dispon\u00edvel" : "N\u00e3o dispon\u00edvel");
    show("qLanding", legacy.landing_ok ? "Landing responde" : "N\u00e3o confirmada");
    show("qHotmart", legacy.hotmart_verified ? "Verificada" : "N\u00e3o verificada");
    show("qDiagnostics", diagnostics.state === "unavailable" ? "Indispon?veis" : "Resumo consult\u00e1vel");
    const partial = ops.quality?.legacy_data !== "reported";
    show("opsNotice", partial
      ? "Leitura parcial: fontes externas ainda n\u00e3o est?o integralmente verificadas. O legado continua necess?rio."
      : "Leitura de fontes legadas. A ingest?o pr?pria e a paridade do novo Intelligence ainda n\u00e3o foram homologadas.");
  } catch(error) {
    show("opsNotice", "Dados operacionais n\u00e3o dispon?veis: " + error.message);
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
    await loadOperations();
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
el("opsDays").addEventListener("change", loadOperations);
el("portfolioFilter").addEventListener("change", render);

fetch("/health", {cache:"no-store"})
  .then(r => { el("health").textContent = r.ok ? "Banco conectado" : "Banco pendente"; })
  .catch(() => { el("health").textContent = "Banco indisponivel"; });

refresh();
