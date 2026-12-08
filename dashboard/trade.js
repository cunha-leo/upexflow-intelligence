'use strict';
const $=id=>document.getElementById(id), fmt=x=>Number.isFinite(x)?x.toLocaleString('pt-BR'):'—', brl=x=>Number.isFinite(x)?x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'—', pct=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?(100*a/b).toLocaleString('pt-BR',{maximumFractionDigits:2})+'%':'—';
const ratio=(a,b,k=1)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?k*a/b:null;
let generation=0;
function metric(root,label,value){const b=document.createElement('div');b.className='metric';const s=document.createElement('span'),v=document.createElement('strong');s.textContent=label;v.textContent=value;b.append(s,v);root.append(b);}
function unavailable(el){el.replaceChildren();const p=document.createElement('p');p.className='warn';p.textContent='Fonte indisponível ou não conectada.';el.append(p);}
function table(id,rows,cols){const body=$(id);body.replaceChildren();for(const values of rows){const tr=document.createElement('tr');for(const value of values){const td=document.createElement('td');td.textContent=value??'—';tr.append(td);}body.append(tr);}if(!rows.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=cols;td.textContent='Nenhum registro disponível nesta janela.';tr.append(td);body.append(tr);}}
async function refresh(){
 const g=++generation;$('status').textContent='Consultando fontes...';
 for(const id of ['meta','arrivals','journey','scroll','cta','radar','hotmart','sources','daily','visits'])$(id).replaceChildren();
 $('meta-note').textContent='';
 const params=new URLSearchParams({portfolio:'350666871461151',account:'1664444068796205',product:'trade-em-numeros',campaign:'ads202',since:'2026-12-08T00:00:00-03:00',days:$('days').value});
 try{
  const response=await fetch('/api/trade-scope?'+params,{cache:'no-store'});
  if(!response.ok)throw Error('Unavailable');
  const r=await response.json();if(g!==generation)return;
  if(r.portfolio_id!=='350666871461151'||r.campaign!=='ads202')throw Error('Wrong scope');
  const m=r.meta;
  if(m?.available===true&&m.campaign==='ads202'&&m.summary){
   const s=m.summary;
   for(const [label,value] of [['Investimento',brl(s.spend)],['Impressões',fmt(s.impressions)],['Alcance',fmt(m.campaign_reach)],['Cliques no link',fmt(s.link_clicks)],['LPV Meta',fmt(s.landing_page_views)],['CTR',pct(s.link_clicks,s.impressions)],['CPC',brl(ratio(s.spend,s.link_clicks))],['CPM',brl(ratio(s.spend,s.impressions,1000))],['Frequência',Number.isFinite(ratio(s.impressions,m.campaign_reach))?ratio(s.impressions,m.campaign_reach).toFixed(2):'—']])metric($('meta'),label,value);
   $('meta-note').textContent='Meta · '+m.range_text+' · cliques no link (não necessariamente cliques de saída). Janela distinta do Analytics.';
  }else{unavailable($('meta'));$('meta-note').textContent='Aguardando autorização de leitura da conta Trade na Meta.';}
  const ar=r.arrivals;
  if(ar?.available===true){
   for(const [label,key] of [['Requisições totais','total_requests'],['Histórico recuperado','historical_requests'],['Novas requisições','live_requests']])metric($('arrivals'),label,fmt(ar[key]));
  }else unavailable($('arrivals'));
  const a=r.analytics;
  if(a?.complete_aggregates===true&&a.portfolio_id==='350666871461151'&&a.campaign==='ads202'){
   const s=a.summary;
   for(const [label,key] of [['Visitas com medição','visits'],['Ativo ≥10s','engaged_10'],['Ativo ≥30s','engaged_30'],['CTA oferta','offer_click'],['Clique checkout','checkout_click'],['Saída observada sem checkout','exit_without_checkout_observed'],['Saída rápida observada','quick_exit_observed'],['Sem clique no checkout','without_checkout_click']])metric($('journey'),label,fmt(s[key]));
   metric($('journey'),'Taxa de clique no checkout',pct(s.checkout_click,s.visits));
   for(const n of [5,10,25,30,40,50,75,90,100]){
    const v=s['scroll_'+n],r=document.createElement('div'),l=document.createElement('span'),q=document.createElement('span'),b=document.createElement('div'),fill=document.createElement('div');
    r.className='row';l.textContent='Rolagem '+n+'%';q.textContent=fmt(v)+' / '+fmt(s.visits)+' · '+pct(v,s.visits);r.append(l,q);b.className='bar';fill.style.width=(s.visits>0&&Number.isFinite(v)?Math.min(100,100*v/s.visits):0)+'%';b.append(fill);$('scroll').append(r,b);
   }
   table('cta',(a.event_breakdown||[]).map(e=>[e.event,e.slot||'—',fmt(e.visits)]),3);
   const rd=a.conversion_radar?.counts||a.conversion_radar?.summary||a.conversion_radar||{};
   for(const [label,key] of [['Checkout após exploração','after_exploration'],['Checkout sem sinal prévio','without_prior_signal'],['Não classificado','unclassified'],['Seção antes do checkout','section_before_checkout']])metric($('radar'),label,fmt(rd[key]));
   table('sources',(a.by_source||[]).map(e=>[e.channel,e.creative,fmt(e.visits),fmt(e.checkout_click)]),4);
   table('daily',(a.by_day||[]).map(e=>[e.day,fmt(e.visits),fmt(e.checkout_click)]),3);
   table('visits',(a.recent_visits||[]).map(e=>[new Date(e.started_at).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}),e.device,Number.isFinite(e.max_active_ms)?(e.max_active_ms/1000).toFixed(1)+'s':'—',fmt(e.max_scroll)+'%',e.checkout_click?'Sim':'Não']),5);
   for(const e of a.hotmart_analytics_events||[]){const p=document.createElement('p');p.textContent=e.event_type+' · '+fmt(e.events)+' notificações';$('hotmart').append(p);}
   if(!(a.hotmart_analytics_events||[]).length)$('hotmart').textContent='Nenhuma notificação atribuída nesta janela. Status do webhook requer homologação.';
  }else{for(const id of ['journey','scroll','radar','hotmart'])unavailable($(id));for(const [id,n] of [['cta',3],['sources',4],['daily',3],['visits',5]])table(id,[],n);}
  $('status').textContent='Consulta concluída · '+new Date().toLocaleString('pt-BR');
 }catch(e){if(g!==generation)return;$('status').textContent='Consulta indisponível; nenhuma métrica presumida.';for(const id of ['meta','arrivals','journey','radar','hotmart'])unavailable($(id));}
}
$('portfolio').addEventListener('change',e=>{if(e.target.value==='mapa')location.href='/';});$('days').addEventListener('change',refresh);$('refresh').addEventListener('click',refresh);refresh();