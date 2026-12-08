'use strict';
const $=id=>document.getElementById(id), fmt=x=>Number.isFinite(x)?x.toLocaleString('pt-BR'):'Indisponível', brl=x=>Number.isFinite(x)?x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'Indisponível';
let generation=0;
function metric(root,label,value){const b=document.createElement('div');b.className='metric';const s=document.createElement('span'),v=document.createElement('strong');s.textContent=label;v.textContent=value;b.append(s,v);root.append(b);}
function unavailable(el){el.replaceChildren();const p=document.createElement('p');p.className='warn';p.textContent='Fonte indisponível ou não conectada.';el.append(p);}
async function refresh(){
 const g=++generation;
 $('status').textContent='Consultando fontes...';
 for(const id of ['meta','arrivals','journey','scroll','cta','hotmart'])$(id).replaceChildren();
 $('meta-note').textContent='';
 const params=new URLSearchParams({portfolio:'350666871461151',account:'1664444068796205',product:'trade-em-numeros',campaign:'ads202',since:'2026-12-08T00:00:00-03:00',days:$('days').value});
 try{
  const response=await fetch('/api/trade-scope?'+params,{cache:'no-store'});
  if(!response.ok)throw Error('Unavailable');
  const r=await response.json();if(g!==generation)return;
  if(r.portfolio_id!=='350666871461151'||r.campaign!=='ads202')throw Error('Wrong scope');
  const m=r.meta;
  if(m?.available===true&&m.campaign==='ads202'){
   for(const [label,value] of [['Investimento',brl(m.summary.spend)],['Impressões',fmt(m.summary.impressions)],['Alcance',fmt(m.campaign_reach)],['Cliques no link',fmt(m.summary.link_clicks)],['LPV Meta',fmt(m.summary.landing_page_views)]])metric($('meta'),label,value);
   $('meta-note').textContent='Meta · '+m.range_text+' · cliques no link (não necessariamente cliques de saída). Janela distinta do Analytics.';
  }else unavailable($('meta'));
  const ar=r.arrivals;
  if(ar?.available===true){
   for(const [label,key] of [['Requisições totais','total_requests'],['Histórico recuperado','historical_requests'],['Novas requisições','live_requests']])metric($('arrivals'),label,fmt(ar[key]));
  }else unavailable($('arrivals'));
  const a=r.analytics;
  if(a?.complete_aggregates===true&&a.portfolio_id==='350666871461151'&&a.campaign==='ads202'){
   const s=a.summary;
   for(const [label,key] of [['Visitas com medição','visits'],['Ativo ≥10s','engaged_10'],['Ativo ≥30s','engaged_30'],['CTA oferta','offer_click'],['Clique checkout','checkout_click'],['Saída observada sem checkout','exit_without_checkout_observed']])metric($('journey'),label,fmt(s[key]));
   for(const n of [5,10,25,30,40,50,75,90,100]){
    const v=s['scroll_'+n],r=document.createElement('div'),l=document.createElement('span'),q=document.createElement('span'),b=document.createElement('div'),fill=document.createElement('div');
    r.className='row';l.textContent='Rolagem '+n+'%';q.textContent=fmt(v)+' / '+fmt(s.visits);r.append(l,q);b.className='bar';fill.style.width=(s.visits>0&&Number.isFinite(v)?Math.min(100,100*v/s.visits):0)+'%';b.append(fill);$('scroll').append(r,b);
   }
   for(const e of a.event_breakdown||[]){const tr=document.createElement('tr');for(const value of [e.event,e.slot,fmt(e.visits)]){const td=document.createElement('td');td.textContent=value;tr.append(td);} $('cta').append(tr);}
   if(!(a.event_breakdown||[]).length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=3;td.textContent='Nenhum evento registrado nesta janela.';tr.append(td);$('cta').append(tr);}
   for(const e of a.hotmart_analytics_events||[]){const p=document.createElement('p');p.textContent=e.event_type+' · '+fmt(e.events)+' notificações';$('hotmart').append(p);}
   if(!(a.hotmart_analytics_events||[]).length)$('hotmart').textContent='Nenhuma notificação atribuída nesta janela. Status do webhook requer homologação.';
  }else{unavailable($('journey'));unavailable($('hotmart'));}
  $('status').textContent='Consulta concluída · '+new Date().toLocaleString('pt-BR');
 }catch(e){if(g!==generation)return;$('status').textContent='Consulta indisponível; nenhuma métrica presumida.';unavailable($('meta'));unavailable($('arrivals'));unavailable($('journey'));unavailable($('hotmart'));}
}
$('portfolio').addEventListener('change',e=>{if(e.target.value==='mapa')location.href='/';});$('days').addEventListener('change',refresh);$('refresh').addEventListener('click',refresh);refresh();