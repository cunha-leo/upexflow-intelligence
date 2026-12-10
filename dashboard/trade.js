'use strict';
const $=id=>document.getElementById(id), fmt=x=>Number.isFinite(x)?x.toLocaleString('pt-BR'):'—', brl=x=>Number.isFinite(x)?x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'—', pct=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?(100*a/b).toLocaleString('pt-BR',{maximumFractionDigits:2})+'%':'—';
const ratio=(a,b,k=1)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?k*a/b:null;
let generation=0,catalogGeneration=0, catalog=null;
function metric(root,label,value){const b=document.createElement('div');b.className='metric';const s=document.createElement('span'),v=document.createElement('strong');s.textContent=label;v.textContent=value;b.append(s,v);root.append(b);}
function updateJourneyView(){
 const trade=catalog?.product_key==='trade-em-numeros';
 $('journey-view-controls').hidden=!trade;
 const showOutside=trade&&$('journey-view').value!=='campaign';
 $('site-diagnostics').hidden=!showOutside;
 $('campaign-journey').hidden=showOutside;
}
function unavailable(el){el.replaceChildren();const p=document.createElement('p');p.className='warn';p.textContent='Fonte indisponível ou não conectada.';el.append(p);}
function table(id,rows,cols){const body=$(id);body.replaceChildren();for(const values of rows){const tr=document.createElement('tr');for(const value of values){const td=document.createElement('td');td.textContent=value??'—';tr.append(td);}body.append(tr);}if(!rows.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=cols;td.textContent='Nenhum registro disponível nesta janela.';tr.append(td);body.append(tr);}}
async function refresh(){
 const g=++generation;$('status').textContent='Consultando fontes...';
 for(const id of ['meta','arrivals','journey','scroll','cta','radar','hotmart','hotmart-product','sources','daily','visits','site-metrics','site-scroll','site-recent','campaign-coverage'])$(id).replaceChildren();
 $('meta-note').textContent='';
 $('hotmart-product-note').textContent='';
 $('campaign-coverage-note').textContent='';
 const selected=catalog?.campaigns.find(c=>c.id===$('campaign').value);
 if(!selected||!catalog){$('status').textContent='Selecione uma campanha vinculada.';return;}
 const portfolio=catalog.portfolio_id,account=catalog.account_id,product=catalog.product_key,campaign=selected.id;
  updateJourneyView();
 const params=new URLSearchParams({portfolio,account,product,campaign,days:$('days').value});
 try{
  const response=await fetch('/api/catalog-scope?'+params,{cache:'no-store'});
  if(!response.ok)throw Error('Unavailable');
  const r=await response.json();if(g!==generation)return;
  if(r.portfolio_id!==portfolio||r.account_id!==account||r.product_key!==product||r.campaign!==campaign)throw Error('Wrong scope');
  const m=r.meta;
  if(m?.available===true&&m.campaign_id===campaign&&m.summary){
   const s=m.summary;
   for(const [label,value] of [['Investimento',brl(s.spend)],['Impressões',fmt(s.impressions)],['Alcance',fmt(m.campaign_reach)],['Cliques no link',fmt(s.link_clicks)],['LPV Meta',fmt(s.landing_page_views)],['CTR',pct(s.link_clicks,s.impressions)],['CPC',brl(ratio(s.spend,s.link_clicks))],['CPM',brl(ratio(s.spend,s.impressions,1000))],['Frequência',Number.isFinite(ratio(s.impressions,m.campaign_reach))?ratio(s.impressions,m.campaign_reach).toFixed(2):'—']])metric($('meta'),label,value);
   $('meta-note').textContent='Meta · '+m.range_text+' · cliques no link (não necessariamente cliques de saída). Janela distinta do Analytics.'+(m.summary_scope==='campaign'&&m.ad_breakdown_complete===false?' Total histórico da campanha, incluindo anúncios excluídos; detalhamento por criativo incompleto.':'');
  }else{unavailable($('meta'));$('meta-note').textContent='Consulta Meta indisponível para esta conta ou campanha.';}
  const ar=r.arrivals;
  if(ar?.available===true){
   for(const [label,key] of [['Requisições totais','total_requests'],['Histórico recuperado','historical_requests'],['Novas requisições','live_requests']])metric($('arrivals'),label,fmt(ar[key]));
  }else unavailable($('arrivals'));
     const productOverview=r.trade_product_overview;
     if(product==='trade-em-numeros'&&productOverview?.available===true&&productOverview.scope==='trade_product_all_origins'&&productOverview.independent_of_paid_campaign===true){
       const hm=productOverview.hotmart||{};
       for(const [label,value] of [['Compras aprovadas recebidas',fmt(hm.approved_transactions)],['Aprovações sem xcod',fmt(hm.approved_without_xcod)],['Última aprovação BRT',hm.last_approved_brt||'—']])metric($('hotmart-product'),label,value);
       $('hotmart-product-note').textContent='Todas as origens do Trade. Notificações da Hotmart; não comprovam acesso do comprador nem permitem atribuir uma venda sem xcod ao anúncio selecionado.';
     }else{
       unavailable($('hotmart-product'));
       $('hotmart-product-note').textContent='Sem confirmação comercial independente nesta janela.';
     }
     const showOrganic=product==='trade-em-numeros'&&$('journey-view').value==='organic';
     const site=showOrganic?productOverview?.organic:r.site_diagnostics;
     $('site-diagnostics-note').textContent=showOrganic?
       'Vitrine orgânica tn_vitrine: visitas com essa UTM, independentes dos anúncios pagos. O percurso não comprova quem concluiu a compra.':
       'Visitas com medição própria e sem UTM de campanha, incluindo acessos diretos e testes. Fora das métricas dos anúncios.';
     $('site-recent-heading').textContent=showOrganic?'Últimas visitas da vitrine orgânica':'Últimas visitas sem campanha';
   if(site?.available===true&&site.scope===(showOrganic?'organic_vitrine_only':'unattributed_site_only')&&site.independent_of_paid_campaign===true){
    const ss=site.summary||{};
    for(const [label,value] of [
     [showOrganic?'Visitas medidas da vitrine':'Visitas medidas sem campanha',fmt(ss.visits)],
     ['CTA Ver oferta',fmt(ss.offer_click)],
     ['Via barra fixa',fmt(ss.fixed_offer_click)],
     ['Visitas com checkout',fmt(ss.checkout_click)],
     ['Profundidade média',Number.isFinite(ss.avg_scroll)?ss.avg_scroll.toLocaleString('pt-BR',{maximumFractionDigits:1})+'%':'—'],
     ['Profundidade máxima',Number.isFinite(ss.max_scroll)?ss.max_scroll+'%':'—'],
     ['Barra fixa + rolagem ≥50%',fmt(ss.fixed_reached_50)],
     ['Último checkout observado',ss.last_checkout_brt||'—']
    ])metric($('site-metrics'),label,value);
    for(const n of [5,10,25,30,40,50,75,90,100]){
     const v=ss['scroll_'+n],line=document.createElement('div'),title=document.createElement('span'),value=document.createElement('span'),bar=document.createElement('div'),fill=document.createElement('div');
     line.className='row';title.textContent='Rolagem '+n+'%';value.textContent=fmt(v)+' / '+fmt(ss.visits)+' · '+pct(v,ss.visits);line.append(title,value);
     bar.className='bar';fill.style.width=ss.visits>0&&Number.isFinite(v)?Math.min(100,100*v/ss.visits)+'%':'0%';bar.append(fill);$('site-scroll').append(line,bar);
    }
    table('site-recent',(site.recent||[]).map(v=>[v.time_brt||'—',v.channel||'direto',fmt(v.max_scroll)+'%',v.fixed_offer_click?'Sim':'Não',v.checkout_click?'Sim':'Não']),5);
   }else{
    unavailable($('site-metrics'));table('site-recent',[],5);
   }
const cover=r.ads_coverage;
 if(cover?.available===true&&cover.scope==='selected_campaign'&&cover.event_counts_not_people===true){
  const cs=cover.summary||{};
  for(const [label,value] of [['Identificadores com eventos da campanha',fmt(cs.event_ids)],['Com entrada (page_view)',fmt(cs.page_views)],['Saída sem entrada correspondente',fmt(cs.orphan_exits)],['Com clique checkout',fmt(cs.checkout_ids)]])metric($('campaign-coverage'),label,value);
  $('campaign-coverage-note').textContent='Eventos de saída sem entrada indicam medição incompleta. Identificadores não equivalem a pessoas; não é possível reconstruir rolagem ou cliques que não foram registrados.';
 }else{
  $('campaign-coverage-note').textContent='Cobertura detalhada dos eventos da campanha indisponível nesta janela.';
 }
 const a=r.analytics;
  if(a?.complete_aggregates===true&&a.portfolio_id===portfolio&&a.campaign===campaign){
   const s=a.summary;
   for(const [label,key] of [['Visitas com medição','visits'],['Ativo ≥10s','engaged_10'],['Ativo ≥30s','engaged_30'],['CTA oferta','offer_click'],['Clique checkout','checkout_click'],['Saída observada sem checkout','exit_without_checkout_observed'],['Saída rápida observada','quick_exit_observed'],['Sem clique no checkout','without_checkout_click']])metric($('journey'),label,fmt(s[key]));
   metric($('journey'),'Taxa de clique no checkout',pct(s.checkout_click,s.visits));
   if(product==='trade-em-numeros'){
    metric($('journey'),'Iniciaram a rolagem',fmt(s.scroll_start)+' / '+fmt(s.visits));
    metric($('journey'),'Maior profundidade observada',s.visits>0&&Number.isFinite(s.max_scroll_percent)?s.max_scroll_percent+'%':'—');
    metric($('journey'),'Profundidade média observada',s.visits>0&&Number.isFinite(s.avg_scroll_percent)?s.avg_scroll_percent.toLocaleString('pt-BR',{maximumFractionDigits:1})+'%':'—');
   }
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
function option(text,value){const o=document.createElement('option');o.textContent=text;o.value=value;return o;}
async function syncCatalog({keep=true}={}){
 const g=++catalogGeneration;const previous=keep?$('campaign').value:'';
 const portfolio=$('portfolio').value;
 $('catalog-refresh').disabled=true;$('catalog-status').textContent='Sincronizando com a Meta...';
 try{
  const response=await fetch('/api/catalog?'+new URLSearchParams({portfolio}),{cache:'no-store'});
  if(!response.ok)throw Error('catalog');
  const result=await response.json();
  if(g!==catalogGeneration||$('portfolio').value!==portfolio)return;
  if(result.portfolio_id!==portfolio)throw Error('scope');
  catalog=result;
  $('context-name').textContent=result.portfolio_name+' / '+result.product_name;
  $('product-title').textContent=result.product_name;
  $('product').replaceChildren(option(result.product_name,result.product_key));
  const status={current:'Sincronizado',stale:'Última leitura válida · atualização indisponível',authorization_required:'Meta sem autorização · catálogo histórico',unavailable:'Meta indisponível · catálogo histórico'};
  $('catalog-status').textContent=(status[result.status]||result.status)+(result.synced_at?' · '+new Date(result.synced_at).toLocaleString('pt-BR'):'');
  $('campaign').replaceChildren(...result.campaigns.map(c=>option(c.name+' · '+c.status+(c.catalog_presence==='not_returned'?' · histórico':''),c.id)));
  const query=new URLSearchParams(location.search).get('campaign');
  const candidate=previous||query;
  if(result.campaigns.some(c=>c.id===candidate))$('campaign').value=candidate;
  $('campaign').disabled=!result.campaigns.length;
  $('unassigned').textContent=result.unassigned.length?'Campanhas aguardando vínculo de produto: '+result.unassigned.map(c=>c.name+' ('+c.id+')').join(' · '):'';
  const chosen=result.campaigns.find(c=>c.id===$('campaign').value);
  $('campaign-stamp').textContent=chosen?chosen.name:'Sem campanha';
  await refresh();
 }catch(e){if(g===catalogGeneration){catalog=null;$('campaign').replaceChildren();$('campaign').disabled=true;$('catalog-status').textContent='Catálogo indisponível.';await refresh();}}
 finally{if(g===catalogGeneration)$('catalog-refresh').disabled=false;}
}
$('portfolio').addEventListener('change',()=>{catalog=null;++generation;$('campaign').replaceChildren();$('campaign').disabled=true;refresh();syncCatalog({keep:false});});
$('campaign').addEventListener('change',()=>{const chosen=catalog?.campaigns.find(c=>c.id===$('campaign').value);$('campaign-stamp').textContent=chosen?.name||'Sem campanha';refresh();});
$('journey-view').addEventListener('change',()=>{updateJourneyView();refresh();});
$('days').addEventListener('change',refresh);$('refresh').addEventListener('click',()=>syncCatalog());$('catalog-refresh').addEventListener('click',()=>syncCatalog());
const initial=new URLSearchParams(location.search).get('portfolio');if(initial==='1626300369207995')$('portfolio').value=initial;
syncCatalog();setInterval(()=>{if(document.visibilityState==='visible'&&!$('catalog-refresh').disabled)syncCatalog();},120000);
