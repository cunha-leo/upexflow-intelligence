(() => {
"use strict";
const $=id=>document.getElementById(id);
const esc=v=>String(v??"N/D").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt=v=>v==null?"N/D":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:2});
const money=(v,currency)=>v==null?"N/D":currency&&/^[A-Z]{3}$/.test(currency)?Number(v).toLocaleString("pt-BR",{style:"currency",currency}):fmt(v)+" (moeda não verificada)";
const budget=(v,currency)=>v==null?"N/D":currency==="BRL"||currency==="USD"||currency==="EUR"?money(Number(v)/100,currency):String(v)+" (unidade monetária mínima Meta)";
const lockFilters=locked=>["lab-days","lab-campaign","lab-dimension","lab-refresh","lab-breakdown","lab-cross","lab-metric"].forEach(id=>$(id).disabled=locked);
const list=v=>Array.isArray(v)?v.length?v.join(", "):"Lista vazia":"Não informado";
const states={busy:"Coleta em andamento; tente novamente.",authorization_required:"Autorização Meta indisponível.",unavailable:"Consulta indisponível.",window_pending:"Janela ainda não concluída.",empty:"Meta não retornou linhas.",ok:"Consulta concluída."};
const groupLabels=groups=>Array.isArray(groups)?groups.map((g,i)=>"Grupo "+(i+1)+": "+[...(g.interests||[]),...(g.behaviors||[])].join(", ")).join(" | "):"Não informado";
const dt=(label,value)=>"<dt>"+esc(label)+"</dt><dd>"+esc(value)+"</dd>";
const table=(heads,rows)=>'<div class="table-scroll" tabindex="0" aria-label="Tabela com rolagem horizontal"><table class="data-table"><thead><tr>'+heads.map(h=>"<th>"+esc(h)+"</th>").join("")+"</tr></thead><tbody>"+rows.map(row=>"<tr>"+row.map(v=>"<td>"+esc(v)+"</td>").join("")+"</tr>").join("")+"</tbody></table></div>";
const val=(r,key)=>r?.[key]??null;
const metricRow=(label,m)=>[label,fmt(val(m,"impressions")),fmt(val(m,"reach")),fmt(val(m,"clicks")),val(m,"ctr")==null?"N/D":fmt(m.ctr)+"%",money(val(m,"spend"),m?.currency),money(val(m,"cpc"),m?.currency),money(val(m,"cpm"),m?.currency)];
function card(row){
 const c=row.configuration,h=row.history;
 let body='<article class="lab-card"><h3>'+esc(row.label)+'</h3><p class="footnote">Observação: '+esc(row.observed_at)+' · '+esc(h?.state==="saved"?"histórico registrado":"histórico indisponível")+'</p>';
 if(!c)return body+'<p>Configuração atual não disponível na Meta.</p><p class="footnote">Revisões previamente registradas: '+esc(h?.revisions?.length??"N/D")+' · não apresentadas como atuais.</p></article>';
 body+="<dl>"+dt("Nome",c.name)+dt("Objetivo",c.objective)+dt("Moeda",c.account?.currency)+dt("Fuso da conta",c.account?.timezone_name)+dt("Tipo de compra",c.buying_type)+dt("Lance",c.bid_strategy)+dt("Orçamento diário",budget(c.daily_budget,c.account?.currency))+dt("Orçamento total",budget(c.lifetime_budget,c.account?.currency))+dt("Criada em",c.created_time)+dt("Início",c.start_time)+dt("Estado efetivo",c.effective_status)+"</dl>";
 for(const a of c.adsets||[]){
  const t=a.targeting||{},m=row.adset_performance?.rows?.find(x=>x.adset_id===a.id);
  body+='<details open><summary>'+esc(a.name||a.id)+'</summary><dl>'+dt("Otimização",a.optimization_goal)+dt("Cobrança",a.billing_event)+dt("Estratégia de lance",a.bid_strategy)+dt("Orçamento diário",budget(a.daily_budget,c.account?.currency))+dt("Orçamento total",budget(a.lifetime_budget,c.account?.currency))+dt("Início / término",String(a.start_time??"N/D")+" / "+String(a.end_time??"N/D"))+dt("Idade configurada",String(t.age_min??"N/D")+" – "+String(t.age_max??"N/D"))+dt("Gênero configurado",Array.isArray(t.genders)?list(t.genders.map(x=>({0:"Todos",1:"Homens",2:"Mulheres"}[x]||x))):"Não informado")+dt("Países",list(t.geo_locations?.countries))+dt("Regiões",list(t.geo_locations?.regions?.map(x=>x.name||x.key)))+dt("Plataformas configuradas",list(t.publisher_platforms))+dt("Plataformas efetivas (Meta)",list(t.effective_publisher_platforms))+dt("Posições Facebook",list(t.facebook_positions))+dt("Posições Instagram",list(t.instagram_positions))+dt("Dispositivos",list(t.device_platforms))+dt("Públicos personalizados (quantidade)",t.custom_audiences_count)+dt("Grupos de regras de público (quantidade)",t.flexible_spec_count)+dt("Interesses (catálogo Meta)",list(t.interests_labels))+dt("Comportamentos (catálogo Meta)",list(t.behaviors_labels))+dt("Regras públicas",groupLabels(t.public_targeting_groups))+dt("Advantage audience",t.targeting_automation?.advantage_audience)+dt("Atribuição",Array.isArray(a.attribution_spec)?a.attribution_spec.map(x=>String(x.event_type)+" "+String(x.window_days)+"d").join(", "):"Não informado")+dt("Impressões no recorte",fmt(m?.impressions))+dt("Gasto no recorte",money(m?.spend,m?.currency))+dt("CTR no recorte",m?.ctr==null?"N/D":fmt(m.ctr)+"%")+"</dl></details>";
 }
 const revs=h?.revisions||[];
 body+='<details><summary>Histórico de configurações ('+esc(revs.length)+')</summary><p class="footnote">Registros observados pela primeira vez; não retroativos.</p>'+revs.slice().reverse().map(r=>'<div class="lab-note">'+esc(r.first_observed_at)+' · até '+esc(r.last_observed_at)+' · '+esc(r.configuration.objective)+' · '+esc((r.configuration.adsets||[]).length)+' conjunto(s)</div><details><summary>Configuração registrada</summary><dl>'+dt("Tipo de compra",r.configuration.buying_type)+dt("Lance",r.configuration.bid_strategy)+dt("Orçamento diário",budget(r.configuration.daily_budget,r.configuration.account?.currency))+dt("Orçamento total",budget(r.configuration.lifetime_budget,r.configuration.account?.currency))+(r.configuration.adsets||[]).map(a=>dt(a.name||a.id,[a.optimization_goal,"idade "+String(a.targeting?.age_min??"N/D")+"–"+String(a.targeting?.age_max??"N/D"),"plataformas "+list(a.targeting?.publisher_platforms),"diário "+budget(a.daily_budget,c.account?.currency),"total "+budget(a.lifetime_budget,c.account?.currency)].join(" · "))).join("")+'</dl></details>').join("")+'</details>';
 body+='<details><summary>Últimas observações de desempenho ('+esc(h?.report_count??"N/D")+')</summary>'+table(["Observada em","Recorte","Impressões","Gasto"],(h?.reports||[]).slice().reverse().map(r=>[r.observed_at,r.period.since+" a "+r.period.until,fmt(r.metrics?.[0]?.impressions),money(r.metrics?.[0]?.spend,r.metrics?.[0]?.currency)]))+'</details></article>';
 return body;
}
const labels={impressions:"Impressões",ctr:"CTR do link",cpc:"CPC do link",cpm:"CPM",spend:"Investimento",clicks:"Cliques no link",reach:"Alcance"};
const palette=["#c67a53","#85b6a8"];
const valueText=(v,key,currency)=>v==null?"N/D":key==="ctr"?fmt(v)+"%":["cpc","cpm","spend"].includes(key)?money(v,currency):fmt(v);
function metricVal(m,key){
 const v=m?.[key];
 return typeof v==="number"&&Number.isFinite(v)&&v>=0?v:null;
}
function chart(title,key,groups,series){
 const isMoney=["cpc","cpm","spend"].includes(key);
 const currencies=new Set(groups.flatMap(g=>g.values).filter(m=>metricVal(m,key)!==null).map(m=>m.currency||"unknown"));
 const incompatible=isMoney&&(currencies.size>1||currencies.has("unknown"));
 const max=Math.max(0,...groups.flatMap(g=>g.values.map(m=>metricVal(m,key)||0)));
 const legend='<div class="lab-legend">'+series.map((s,i)=>'<span><i style="background:'+palette[i]+'"></i>'+esc(s)+'</span>').join("")+'</div>';
 const content=incompatible?'<p class="footnote">Moedas diferentes ou não confirmadas: comparação monetária bloqueada.</p>':groups.map(g=>'<div class="lab-chart-group"><div class="lab-chart-label">'+esc(g.label)+'</div>'+g.values.map((m,i)=>{
  const v=metricVal(m,key),pct=v!==null&&max>0?v/max*100:0;
  return '<div class="lab-bar-row"><span class="lab-bar-series">'+esc(series[i])+'</span><div class="lab-bar-track">'+(v===null?'': '<i style="width:'+pct.toFixed(4)+'%;background:'+palette[i]+'"></i>')+'</div><strong>'+esc(valueText(v,key,m?.currency))+'</strong></div>';
 }).join("")+'</div>').join("");
 return '<article class="lab-chart"><h3>'+esc(title)+'</h3>'+legend+(groups.length?content:'<p class="footnote">Nenhum segmento com dados disponíveis.</p>')+'<p class="footnote">Escala própria deste indicador, a partir de zero. N/D não equivale a zero.</p></article>';
}
const campaignName=r=>r.key==="mapa_criterio_v2_202612"?"T02 · Vendas":r.key==="mapa_criterio_t03_202612"?"T03 · Alcance":r.label;
function renderCampaignCharts(rows){
 const series=rows.map(campaignName);
 const group={label:"Mesmo número de dias de calendário",values:rows.map(r=>r.performance?.state==="ok"?r.performance.rows?.[0]:null)};
 $("lab-visuals").innerHTML=["impressions","ctr","cpc","cpm","spend","reach"].map(k=>chart(labels[k],k,[group],series).replace("</article>",'<button type="button" class="context-chart-action" data-context-chart="lab-metric:'+k+'">✦ Analisar este gráfico</button></article>')).join("");
}
let crossData=null;let comparisonData=null;
window.intelligenceLabContext=()=>({product_key:"mapa",days:Number($("lab-days").value),dimension:$("lab-dimension").value,metric:$("lab-metric").value,comparison:comparisonData,segments:crossData?.entries.map(e=>({campaign:e.key,state:e.data?.state,period:e.data?.period,rows:e.data?.rows||null}))||null});
function renderCross(){
 if(!crossData)return;
 const key=$("lab-metric").value;
 const entries=crossData.entries;
 const maps=entries.map(e=>new Map((e.data?.state==="ok"?e.data.rows||[]:[]).map(r=>[Object.values(r.segment||{}).join(" / "),r])));
 const names=[...new Set(maps.flatMap(m=>[...m.keys()]))];
 const groups=names.map(label=>({label,values:maps.map(m=>m.get(label)||null)}));
 groups.sort((a,b)=>b.values.reduce((sum,m)=>sum+(m?.impressions||0),0)-a.values.reduce((sum,m)=>sum+(m?.impressions||0),0));
 $("lab-cross-state").textContent=entries.map(e=>e.label+": "+(states[e.data?.state]||"Indisponível")+" "+(e.data?.period?e.data.period.since+" a "+e.data.period.until:"")).join(" · ");
 $("lab-cross-chart").innerHTML=chart(labels[key]+" por "+crossData.dimensionLabel,key,groups,entries.map(e=>e.label))+'<p class="lab-note">Comparação descritiva do MAPA. T02 (vendas), T03 (alcance) e T04 (tráfego LPV) têm objetivos distintos. Segmentos não comprovam conversão; amostras pequenas não sustentam vencedor. Ausência de linha na Meta é N/D.</p>'+table(["Segmento","Campanha","Impressões","Cliques","CTR","Gasto","CPC","CPM"],groups.flatMap(g=>g.values.map((m,i)=>[g.label,entries[i].label,fmt(m?.impressions),fmt(m?.clicks),valueText(m?.ctr,"ctr",m?.currency),valueText(m?.spend,"spend",m?.currency),valueText(m?.cpc,"cpc",m?.currency),valueText(m?.cpm,"cpm",m?.currency)])));
}
let busy=false;
$("lab-cross").addEventListener("click",async()=>{
 if(busy)return;busy=true;lockFilters(true);crossData=null;$("lab-cross-chart").innerHTML="";$("lab-cross-state").textContent="Consultando os três recortes…";
 const days=$("lab-days").value,dimension=$("lab-dimension").value,dimensionLabel=$("lab-dimension").selectedOptions[0].textContent;
 const entries=[{key:"mapa_criterio_v2_202612",label:"T02"},{key:"mapa_criterio_t03_202612",label:"T03"},{key:"mapa_criterio_t04_202612",label:"T04"},{key:"mapa_criterio_t05_br_202612",label:"T05 Brasil"},{key:"mapa_criterio_t05_latam_202612",label:"T05 LATAM"}];
 try{
  for(const e of entries){
   try{
    const q=new URLSearchParams({days,campaign:e.key,dimension});
    const res=await fetch("/api/campaign-lab-breakdown?"+q,{cache:"no-store"});
    const data=res.ok?await res.json():null;
    e.data=data?.campaign===e.key&&data?.dimension===dimension&&data?.product_key==="mapa"?data:{state:"unavailable"};
   }catch(_){e.data={state:"unavailable"}}
  }
  crossData={entries,dimensionLabel};renderCross();
 }finally{busy=false;lockFilters(false)}
});
$("lab-metric").addEventListener("change",renderCross);
$("lab-refresh").addEventListener("click",async()=>{
 if(busy)return;busy=true;lockFilters(true);$("lab-state").textContent="Consultando Meta…";
 comparisonData=null;$("lab-comparison").innerHTML="";$("lab-configs").innerHTML="";$("lab-visuals").innerHTML="";
 try{
  const res=await fetch("/api/campaign-lab?days="+encodeURIComponent($("lab-days").value),{cache:"no-store"});
  if(!res.ok)throw Error("http");
  const d=await res.json();
  $("lab-state").textContent=states[d.state]||"Consulta indisponível.";
  if(d.state!=="ok")return;
  if(d.product_key!=="mapa")throw Error("wrong product");
  const rows=d.campaigns||[];comparisonData=rows.map(r=>({campaign:r.key,period:r.period,performance:r.performance,objective:r.configuration?.objective||null,buying_type:r.configuration?.buying_type||null}));renderCampaignCharts(rows);
  $("lab-comparison").innerHTML='<p class="lab-note">'+esc(d.warning)+'</p>'+table(["Campanha / recorte","Impressões","Alcance","Cliques","CTR","Gasto","CPC","CPM"],rows.map(r=>metricRow(r.label+" · "+r.period.since+" a "+r.period.until+" · "+(r.period.timezone_verified?r.period.timezone:"fuso não confirmado")+" · "+(states[r.performance.state]||r.performance.state),r.performance.rows?.[0])));
  $("lab-configs").innerHTML=rows.map(card).join("");
 }catch(_){$("lab-state").textContent="Consulta indisponível. Nenhum valor estimado."}
 finally{busy=false;lockFilters(false)}
});
$("lab-breakdown").addEventListener("click",async()=>{
 if(busy)return;busy=true;lockFilters(true);$("lab-breakdown-state").textContent="Consultando…";$("lab-segments").innerHTML="";
 try{
  const query=new URLSearchParams({days:$("lab-days").value,campaign:$("lab-campaign").value,dimension:$("lab-dimension").value});
  const res=await fetch("/api/campaign-lab-breakdown?"+query,{cache:"no-store"});
  if(!res.ok)throw Error("http");
  const d=await res.json();
  $("lab-breakdown-state").textContent=states[d.state]||"Indisponível";
  if(d.state!=="ok")return;
  $("lab-segments").innerHTML='<p class="footnote">'+esc(d.period.since+" a "+d.period.until+" · "+(d.period.timezone_verified?d.period.timezone:"fuso não confirmado"))+'</p>'+table(["Segmento","Impressões","Alcance","Cliques","CTR","Gasto","CPC","CPM"],d.rows.slice().sort((a,b)=>b.impressions-a.impressions).map(r=>metricRow(Object.values(r.segment||{}).join(" / "),r)));
 }catch(_){$("lab-breakdown-state").textContent="Consulta indisponível."}
 finally{busy=false;lockFilters(false)}
});
["lab-days","lab-campaign","lab-dimension"].forEach(id=>$(id).addEventListener("change",()=>{
 if(id==="lab-days"){comparisonData=null;$("lab-visuals").innerHTML="";$("lab-comparison").innerHTML="";$("lab-configs").innerHTML="";$("lab-state").textContent="Novo recorte · consulte novamente."}
 $("lab-segments").innerHTML="";$("lab-breakdown-state").textContent="";crossData=null;$("lab-cross-chart").innerHTML="";$("lab-cross-state").textContent="";
}));
})();
