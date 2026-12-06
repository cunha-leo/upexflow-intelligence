(()=>{
"use strict";
const $=id=>document.getElementById(id),esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const categories={decision:"Decisão",hypothesis:"Hipótese",campaign:"Campanha",targeting:"Segmentação",budget:"Orçamento",creative:"Criativo",landing:"Landing page",checkout:"Checkout",correction:"Correção"};
let current=null,seq=0;
window.intelligenceJournalContext=()=>current?{product_key:"mapa",filter:$("journal-filter").value,total:current.total,rows:current.rows.slice(0,20)}:null;
const date=v=>v?new Date(v).toLocaleString("pt-BR",{timeZone:"America/Sao_Paulo"}):"—";
const campaign=v=>v==="mapa_criterio_v2_202612"?"T02":v==="mapa_criterio_t03_202612"?"T03":v==="mapa_criterio_t04_202612"?"T04":"Produto MAPA";
function render(d){
 $("journal-list").innerHTML=d.rows.length?d.rows.map(r=>'<article class="surface journal-entry"><span class="mini-eyebrow">'+esc(categories[r.category]||r.category)+' · '+esc(campaign(r.campaign))+'</span><h3>'+esc(r.title)+'</h3><p class="footnote">Ocorrência: '+esc(date(r.occurred_at))+' · Registrado: '+esc(date(r.recorded_at))+' (BRT)</p><dl>'+[["Antes",r.before],["Mudança / hipótese",r.after],["Justificativa",r.hypothesis],["Critério",r.criterion],["Reavaliar",r.review_at?date(r.review_at):""],["Referência",r.source],["Registro relacionado",r.related_id]].filter(x=>x[1]).map(([k,v])=>'<dt>'+esc(k)+'</dt><dd>'+esc(v)+'</dd>').join("")+'</dl><p class="footnote">ID: '+esc(r.id)+'</p></article>').join(""):'<div class="surface agent-intro"><h3>Nenhum registro neste filtro</h3><p>Adicione uma mudança ou hipótese confirmada. Nenhum histórico será inventado.</p></div>';
}
async function load(){
 const run=++seq,filter=$("journal-filter").value;current=null;$("journal-list").replaceChildren();$("journal-state").textContent="Consultando histórico…";
 try{const res=await fetch("/api/experiment-journal?"+new URLSearchParams({campaign:filter}),{cache:"no-store"});if(!res.ok)throw Error("http");const d=await res.json();if(run!==seq)return;if(d.product_key!=="mapa"||d.state!=="ok")throw Error("scope");current=d;render(d);$("journal-state").textContent=d.total+" registros · exibidos "+d.rows.length}
 catch(_){if(run===seq)$("journal-state").textContent="Histórico indisponível."}
}
$("journal-refresh").addEventListener("click",load);$("journal-filter").addEventListener("change",load);
$("journal-form").addEventListener("submit",async e=>{
 e.preventDefault();const b=$("journal-submit");if(b.disabled)return;
 const occurred=$("journal-occurred").value,review=$("journal-review").value;
 const entry={product_key:"mapa",campaign:$("journal-campaign").value,category:$("journal-category").value,occurred_at:occurred+"-03:00",review_at:review?review+"-03:00":"",title:$("journal-title").value,before:$("journal-before").value,after:$("journal-after").value,hypothesis:$("journal-hypothesis").value,criterion:$("journal-criterion").value,source:$("journal-source").value,related_id:$("journal-related").value};
 b.disabled=true;$("journal-save-state").textContent="Salvando…";
 try{const res=await fetch("/api/experiment-journal",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(entry)});const d=await res.json();if(res.status!==201||d.state!=="saved")throw Error("save");$("journal-form").reset();$("journal-save-state").textContent="Registro salvo. Histórico anterior preservado.";$("journal-filter").value="";await load()}
 catch(_){$("journal-save-state").textContent="Não foi possível confirmar o registro. Confira o histórico antes de tentar novamente."}
 finally{b.disabled=false}
});
window.addEventListener("hashchange",()=>{if(location.hash==="#journal")load()});if(location.hash==="#journal")load();
})();
