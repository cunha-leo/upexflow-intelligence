/* HUB07 · Central de Diagnósticos — module of the existing Intelligence. */
(()=>{
 "use strict";
 const root=document.getElementById("diagnostics");
 if(!root)return;
 const $=id=>document.getElementById(id);
 const keys={
  total:"total",analyzed:"analyzed",pdfs:"pdfs",emailed:"emailed",
  desk:"desk",pending:"pending",booked:"booked",demos:"demos"
 };
 const state=$("diagnostics-state");
 const count=$("diagnostics-count");
 const rows=$("diagnostics-rows");
 const refresh=$("diagnostics-refresh");
 const days=$("diagnostics-days");
 let controller=null;
 function reset(message){
  Object.keys(keys).forEach(key=>{$("diagnostics-"+key).textContent="—";});
  rows.replaceChildren();
  const tr=rows.insertRow(),td=tr.insertCell();td.colSpan=6;
  td.className="empty-cell";td.textContent=message;
  count.textContent="Fonte não disponível";
 }
 function render(data){
  if(!data||data.state!=="ok"||!data.totals||!Array.isArray(data.recent))throw Error("invalid_contract");
  for(const [key,field] of Object.entries(keys)){
   const value=data.totals[field];
   if(!Number.isInteger(value)||value<0)throw Error("invalid_metric");
   $("diagnostics-"+key).textContent=value.toLocaleString("pt-BR");
  }
  rows.replaceChildren();
  const records=data.recent;
  count.textContent=records.length+" registro(s) mais recente(s)";
  if(!records.length){
   const cell=rows.insertRow().insertCell();cell.colSpan=6;cell.className="empty-cell";
   cell.textContent="Nenhum diagnóstico registrado para o período selecionado.";
  }
  for(const item of records){
   const tr=rows.insertRow();
   const date=item.created_at?new Date(item.created_at):null;
   const time=date&&!Number.isNaN(date.valueOf())
    ?date.toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo",day:"2-digit",month:"2-digit",year:"numeric",hour:"2-digit",minute:"2-digit"})
    :"—";
   const values=[
    time,item.contact_name||"—",item.front||"—",item.status||"—",
    item.email_state||"—",item.desk_state||"—"
   ];
   for(const text of values)tr.insertCell().textContent=String(text);
  }
  state.textContent="Consulta confirmada · dados do PostgreSQL";
 }
 async function load(){
  if(location.hash!=="#diagnostics")return;
  controller?.abort();controller=new AbortController();
  const active=controller;
  const windowDays=days.value;
  if(!["7","30","90"].includes(windowDays))return;
  refresh.disabled=true;state.textContent="Consultando diagnósticos...";
  try{
   const response=await fetch("/api/diagnostics-summary?days="+windowDays,{cache:"no-store",credentials:"same-origin",signal:active.signal});
   if(!response.ok)throw Error("unavailable");
   const json=await response.json();
   if(active!==controller)return;
   render(json);
  }catch(error){
   if(error.name==="AbortError")return;
   reset("Não há fonte de diagnósticos homologada ou ela está indisponível. Nenhum número foi presumido.");
   state.textContent="Integração ainda não habilitada ou temporariamente indisponível";
  }finally{
   if(active===controller)refresh.disabled=false;
  }
 }
 refresh.addEventListener("click",load);
 days.addEventListener("change",load);
 window.addEventListener("hashchange",load);
 if(location.hash==="#diagnostics")load();
})();
