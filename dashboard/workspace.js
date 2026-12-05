(()=>{
"use strict";
const $=id=>document.getElementById(id);
const names={overview:"Visão geral",campaigns:"Campanhas e anúncios","campaign-lab":"Campaign Lab",creatives:"Creative Intelligence",landings:"Landing & jornada",commerce:"Checkout & vendas",method:"Leitura estratégica",journal:"Diário de experimentos",agent:"Marketing Agent"};
let active="overview",chartId=null,opener=null;
const chartNames={"daily-chart":"Evolução das impressões","acquisition-funnel":"Funil de aquisição","landing-funnel":"Profundidade da jornada","lab-visuals":"Comparativo de campanhas","lab-cross-chart":"Cruzamento por segmento",impressions:"Impressões",ctr:"CTR do link",cpc:"CPC do link",cpm:"CPM",spend:"Investimento",reach:"Alcance"};
const chartLabel=id=>id?.startsWith("lab-metric:")?chartNames[id.split(":")[1]]:chartNames[id]||"Nenhum gráfico selecionado";
const panel=$("copilot-panel"),launch=$("copilot-launch");
function updateContext(){
 if(panel.hidden)return;
 const scope=window.intelligenceScopeContext?.()||{product_key:"mapa"};
 const lab=active==="campaign-lab"?window.intelligenceLabContext?.():null;
 const creative=active==="creatives"?window.intelligenceCreativeContext?.():null;
 const journal=active==="journal"?window.intelligenceJournalContext?.():null;
 const mode=$("copilot-mode").value;
 const node=$("copilot-context");node.replaceChildren();
 const rows=[["Produto","MAPA"],["Módulo",names[active]],["Campanha",scope.campaign||"Não selecionada"],["Janela Analytics",String(scope.analytics_days||"—")+" dias"],["Meta",scope.meta?(scope.meta.state==="snapshot_preserved"?"Snapshot preservado":"Leitura disponível"):"Sem leitura validada"],["Analytics",scope.analytics?.state||"Sem leitura validada"]];
 if(journal)rows.push(["Diário",String(journal.total)+" registros no filtro"]);
 if(creative)rows.push(["Criativo",creative.selected?.name||"Biblioteca da campanha"]);
 if(lab)rows.push(["Comparativo",lab.days+" dias de calendário"],["Dimensão",lab.dimension],["Indicador",lab.metric]);
 if(mode==="chart")rows.push(["Gráfico",chartLabel(chartId)]);
 if(mode==="product")rows.push(["Histórico","Consulta completa ainda não conectada"]);
 const dl=document.createElement("dl");
 for(const [k,v] of rows){const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=k;dd.textContent=v;dl.append(dt,dd)}
 node.append(dl);
}
function route(){
 const hash=location.hash.slice(1);
 const next=Object.hasOwn(names,hash)?hash:"overview";
 const changed=active!==next;active=next;
 if(changed){chartId=null;if($("copilot-mode").value==="chart")$("copilot-mode").value="page";}
 document.querySelectorAll("[data-module]").forEach(e=>{e.hidden=e.dataset.module!==active});
 document.querySelectorAll(".side-nav a").forEach(a=>{const current=a.hash==="#"+active;a.classList.toggle("active",current);if(current)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current")});
 $("workspace-crumb").textContent=names[active];document.title=names[active]+" · UpexFlow Intelligence";
 if(changed)window.scrollTo({top:0,behavior:"instant"});
 updateContext();
}
function openAgent(mode="page",id=null){
 opener=document.activeElement;chartId=id;$("copilot-mode").value=mode;panel.hidden=false;launch.setAttribute("aria-expanded","true");updateContext();$("copilot-close").focus();
}
function closeAgent(){panel.hidden=true;launch.setAttribute("aria-expanded","false");if(opener?.isConnected)opener.focus()}
launch.addEventListener("click",()=>panel.hidden?openAgent():closeAgent());
window.addEventListener("intelligence-open-agent",()=>{if(panel.hidden)openAgent();else updateContext()});
$("copilot-close").addEventListener("click",closeAgent);
$("copilot-mode").addEventListener("change",updateContext);
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!panel.hidden){e.stopPropagation();closeAgent()}});
window.addEventListener("hashchange",route);
document.addEventListener("click",e=>{
 const b=e.target.closest("[data-open-agent],[data-context-chart]");
 if(!b)return;
 if(b.dataset.contextChart)openAgent("chart",b.dataset.contextChart);else openAgent();
});
document.addEventListener("change",()=>queueMicrotask(updateContext));
function addChartActions(){
 const targets=[["daily-chart","Evolução das impressões"],["acquisition-funnel","Funil de aquisição"],["landing-funnel","Profundidade da jornada"],["lab-visuals","Comparativo de campanhas"],["lab-cross-chart","Cruzamento por segmento"]];
 for(const [id,label] of targets){
  const el=$(id);if(!el)continue;
  const b=document.createElement("button");b.type="button";b.className="context-chart-action";b.dataset.contextChart=id;b.textContent="✦ Analisar "+label.toLowerCase();el.insertAdjacentElement("afterend",b);
 }
}
$("copilot-copy").addEventListener("click",async()=>{
 const scope=window.intelligenceScopeContext?.()||{product_key:"mapa"};
 const lab=active==="campaign-lab"?window.intelligenceLabContext?.():null;
 const mode=$("copilot-mode").value;
 let graph=null;
 if(mode==="chart"){
  if(chartId==="daily-chart")graph={source:"Meta",period:scope.meta?.period,observed_at:scope.meta?.observed_at,state:scope.meta?.state,series:scope.meta?.daily_impressions||null};
  else if(chartId==="landing-funnel")graph={source:"Analytics próprio",analytics:scope.analytics};
  else if(chartId==="acquisition-funnel")graph={source:"Meta e Analytics · recortes distintos",meta:scope.meta,analytics:scope.analytics};
  else if(chartId==="lab-cross-chart")graph={source:"Meta",dimension:lab?.dimension,metric:lab?.metric,segments:lab?.segments};
  else if(chartId?.startsWith("lab-metric:")){const metric=chartId.split(":")[1];graph={source:"Meta",metric,campaigns:lab?.comparison?.map(r=>({campaign:r.campaign,period:r.period,objective:r.objective,state:r.performance?.state,value:r.performance?.rows?.[0]?.[metric]??null,currency:r.performance?.rows?.[0]?.currency??null}))||null}}
  else if(chartId==="lab-visuals")graph={source:"Meta",comparison:lab?.comparison};
 }
 const context={product_key:"mapa",module:active,mode,chart:mode==="chart"?chartLabel(chartId):null,graph,journal:mode==="chart"?null:journal,creative:mode==="chart"?null:creative,scope:mode==="chart"?{campaign:scope.campaign,analytics_since:scope.analytics_since,analytics_days:scope.analytics_days}:scope,lab:mode==="chart"?null:lab,warning:"Dados agregados; janelas e objetivos diferentes não provam causalidade. Contexto integral do produto e modelo de IA ainda não conectados."};
 const question=$("copilot-question").value.trim();
 if(!question){$("copilot-feedback").textContent="Escreva uma pergunta antes de copiar.";return}
 if(mode==="chart"&&!chartId){$("copilot-feedback").textContent="Selecione um gráfico com o botão Analisar.";return}
 try{await navigator.clipboard.writeText(question+"\n\nContexto UpexFlow Intelligence:\n"+JSON.stringify(context,null,2));$("copilot-feedback").textContent="Pergunta e contexto agregados copiados."}
 catch(_){$("copilot-feedback").textContent="Não foi possível copiar neste navegador."}
});
addChartActions();route();
const observer=new MutationObserver(updateContext);
for(const id of ["scope-state","meta-timestamp","pulse-read-state","lab-state","lab-cross-state","creative-state","creative-preview-title","journal-state"]){const node=$(id);if(node)observer.observe(node,{childList:true,subtree:true,characterData:true})}
})();
