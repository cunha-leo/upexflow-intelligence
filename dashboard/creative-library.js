(()=>{
"use strict";
const $=id=>document.getElementById(id),esc=v=>String(v??"N/D").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const formats={INSTAGRAM_REELS:"Instagram Reels",INSTAGRAM_STORY:"Instagram Stories",INSTAGRAM_STANDARD:"Instagram Feed",MOBILE_FEED_STANDARD:"Facebook Feed mobile",FACEBOOK_REELS_MOBILE:"Facebook Reels"};
const fmt=v=>v==null?"N/D":Number(v).toLocaleString("pt-BR",{maximumFractionDigits:2});
let data=null,selected=null,sequence=0,previewSequence=0;
const campaign=()=>$("campaign-scope").value;
window.intelligenceCreativeContext=()=>data?.campaign===campaign()?{product_key:"mapa",campaign:data.campaign,period:data.metric_period,selected:selected?data.rows.find(r=>r.ad_id===selected)||null:null,rows:data.rows}:null;
function closePreview(){previewSequence++;$("creative-preview-panel").hidden=true;$("creative-preview-frame").hidden=true;$("creative-preview-frame").removeAttribute("src");$("creative-preview-link").hidden=true;$("creative-preview-link").removeAttribute("href");selected=null;}
$("creative-preview-close").addEventListener("click",closePreview);
function card(r){
 const q=new URLSearchParams({campaign:campaign(),ad:r.ad_id});
 const m=r.metrics||{};
 const image=r.thumbnail_available?'<img loading="lazy" alt="Miniatura oficial do anúncio" src="/api/creative-thumbnail?'+esc(q.toString())+'">':'<span>Miniatura indisponível</span>';
 return '<article class="creative-card"><div class="creative-image">'+image+'</div><div class="creative-body"><small>'+esc(r.format==="video"?"VÍDEO CONFIRMADO":r.format==="image"?"IMAGEM CONFIRMADA":"FORMATO N/D")+'</small><h3>'+esc(r.name)+'</h3><p class="footnote">Estado: '+esc(r.effective_status)+'</p><div class="creative-kpis">'+[["Impressões",fmt(m.impressions)],["CTR",m.ctr==null?"N/D":fmt(m.ctr)+"%"],["Cliques",fmt(m.link_clicks)],["CPC",m.cpc==null?"N/D":"R$ "+fmt(m.cpc)]].map(([k,v])=>'<div><span>'+esc(k)+'</span><strong>'+esc(v)+'</strong></div>').join("")+'</div>'+(r.copy||r.title?'<details><summary>Mensagem retornada pela Meta</summary><p>'+esc(r.title||"")+'</p><p>'+esc(r.copy||"")+'</p></details>':'<p class="footnote">Copy não retornada pela API.</p>')+'<label>Posicionamento<select class="creative-format">'+Object.entries(formats).map(([k,v])=>'<option value="'+k+'">'+esc(v)+'</option>').join("")+'</select></label><button class="outline-button" type="button" data-preview-ad="'+esc(r.ad_id)+'">Ver prévia oficial</button><button type="button" class="context-chart-action" data-creative-context="'+esc(r.ad_id)+'">✦ Analisar criativo</button></div></article>';
}
async function load(){
 const seq=++sequence,key=campaign();closePreview();data=null;
 $("creative-gallery").replaceChildren();$("creative-state").textContent="Consultando criativos na Meta…";$("creative-refresh").disabled=true;
 try{
  const res=await fetch("/api/creative-library?"+new URLSearchParams({campaign:key}),{cache:"no-store"});
  if(!res.ok)throw Error("http");
  const d=await res.json();
  if(seq!==sequence||key!==campaign())return;
  if(d.product_key!=="mapa"||d.campaign!==key||d.state!=="ok")throw Error("scope");
  data=d;$("creative-gallery").innerHTML=d.rows.map(card).join("");
  $("creative-state").textContent=d.rows.length+" anúncios · "+(d.metric_period||"Métricas indisponíveis");
 }catch(_){if(seq===sequence)$("creative-state").textContent="Biblioteca indisponível. Nenhum criativo fictício exibido."}
 finally{if(seq===sequence)$("creative-refresh").disabled=false}
}
async function openPreview(ad,placement){
 const seq=++previewSequence,key=campaign();selected=ad;
 const row=data?.rows.find(r=>r.ad_id===ad);if(!row)return;
 $("creative-preview-panel").hidden=false;$("creative-preview-title").textContent=row.name+" · "+formats[placement];
 $("creative-preview-state").textContent="Gerando prévia oficial…";$("creative-preview-frame").hidden=true;$("creative-preview-frame").removeAttribute("src");$("creative-preview-link").hidden=true;$("creative-preview-link").removeAttribute("href");
 $("creative-preview-panel").scrollIntoView({block:"nearest"});
 try{
  const res=await fetch("/api/creative-preview?"+new URLSearchParams({campaign:key,ad,placement}),{cache:"no-store"});
  if(!res.ok)throw Error("http");
  const d=await res.json();if(seq!==previewSequence||key!==campaign())return;
  const u=new URL(d.url);if(d.state!=="ok"||u.protocol!=="https:"||!["business.facebook.com","www.facebook.com"].includes(u.hostname)||u.pathname!=="/ads/api/preview_iframe.php"||u.username||u.password||u.port)throw Error("url");
  $("creative-preview-frame").src=u.href;$("creative-preview-frame").hidden=false;$("creative-preview-link").href=u.href;$("creative-preview-link").hidden=false;
  $("creative-preview-state").textContent="Prévia oficial temporária. Não comprova veiculação; se o navegador bloquear a incorporação, use o link abaixo.";
 }catch(_){if(seq===previewSequence)$("creative-preview-state").textContent="Prévia indisponível neste posicionamento."}
}
$("creative-refresh").addEventListener("click",load);
$("creative-gallery").addEventListener("click",e=>{
 const b=e.target.closest("[data-preview-ad],[data-creative-context]");if(!b)return;
 if(b.dataset.previewAd)openPreview(b.dataset.previewAd,b.closest(".creative-card").querySelector("select").value);
 else{selected=b.dataset.creativeContext;$("creative-state").textContent="Criativo selecionado para análise · "+(data?.rows.find(r=>r.ad_id===selected)?.name||"");window.dispatchEvent(new Event("intelligence-open-agent"))}
});
$("creative-gallery").addEventListener("error",e=>{if(e.target.tagName==="IMG"){const s=document.createElement("span");s.textContent="Miniatura indisponível";e.target.replaceWith(s)}},true);
$("campaign-scope").addEventListener("change",()=>{if(location.hash==="#creatives")load();else{sequence++;data=null;closePreview();$("creative-gallery").replaceChildren();$("creative-refresh").disabled=false}});
window.addEventListener("hashchange",()=>{if(location.hash==="#creatives"&&data?.campaign!==campaign())load();else if(location.hash!=="#creatives")closePreview()});
if(location.hash==="#creatives")load();
})();
