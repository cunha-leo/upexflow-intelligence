'use strict';
const $=id=>document.getElementById(id), fmt=x=>Number.isFinite(x)?x.toLocaleString('pt-BR'):'—', brl=x=>Number.isFinite(x)?x.toLocaleString('pt-BR',{style:'currency',currency:'BRL'}):'—', pct=(a,b)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?(100*a/b).toLocaleString('pt-BR',{maximumFractionDigits:2})+'%':'—';
const ratio=(a,b,k=1)=>Number.isFinite(a)&&Number.isFinite(b)&&b>0?k*a/b:null;
let generation=0,catalogGeneration=0, catalog=null;
function metric(root,label,value){const b=document.createElement('div');b.className='metric';const s=document.createElement('span'),v=document.createElement('strong');s.textContent=label;v.textContent=value;b.append(s,v);root.append(b);}
function updateJourneyView(){
 const trade=catalog?.product_key==='trade-em-numeros';
 $('journey-view-controls').hidden=!trade;
 // One consistent journey visualization serves product-wide, paid, organic and direct.
 $('campaign-journey').hidden=false;
}
function unavailable(el){el.replaceChildren();const p=document.createElement('p');p.className='warn';p.textContent='Fonte indisponível ou não conectada.';el.append(p);}
function table(id,rows,cols){const body=$(id);body.replaceChildren();for(const values of rows){const tr=document.createElement('tr');for(const value of values){const td=document.createElement('td');td.textContent=value??'—';tr.append(td);}body.append(tr);}if(!rows.length){const tr=document.createElement('tr'),td=document.createElement('td');td.colSpan=cols;td.textContent='Nenhum registro disponível nesta janela.';tr.append(td);body.append(tr);}}
async function refresh(){
 const g=++generation;$('status').textContent='Consultando fontes...';
 for(const id of ['meta','arrivals','journey','scroll','cta','radar','hotmart','hotmart-product','commerce-funnel','sources','daily','visits','campaign-coverage'])$(id).replaceChildren();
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
  if(product==='travessas-que-encantam'){renderPressopen(r,selected);return;}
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
const cover=r.ads_coverage;
 if(cover?.available===true&&cover.scope==='selected_campaign'&&cover.event_counts_not_people===true){
  const cs=cover.summary||{};
  for(const [label,value] of [['Identificadores com eventos da campanha',fmt(cs.event_ids)],['Com entrada (page_view)',fmt(cs.page_views)],['Saída sem entrada correspondente',fmt(cs.orphan_exits)],['Com clique checkout',fmt(cs.checkout_ids)]])metric($('campaign-coverage'),label,value);
  $('campaign-coverage-note').textContent='Eventos de saída sem entrada indicam medição incompleta. Identificadores não equivalem a pessoas; não é possível reconstruir rolagem ou cliques que não foram registrados.';
 }else{
  $('campaign-coverage-note').textContent='Cobertura detalhada dos eventos da campanha indisponível nesta janela.';
 }
 const viewMode=product==='trade-em-numeros' ? $('journey-view').value : 'campaign';
  const sourceTitle=viewMode==='all'?'Todos os acessos medidos do Trade':
    viewMode==='organic'?'Vitrine orgânica · tn_vitrine':
    viewMode==='unattributed'?'Acessos diretos / sem UTM':
    'Anúncios · '+selected.name;
  const note='Origem: '+sourceTitle+'. Checkout é clique observado na landing, não confirmação de compra.';
  $('conversion-mode-note').textContent=note;
  $('details-mode-note').textContent=note;
  $('commerce-mode-note').textContent='Aprovações Hotmart acima: produto inteiro. Checkout abaixo: origem em análise. Uma venda sem xcod não pode ser atribuída a visita ou anúncio.';
  const a=viewMode==='all' ? productOverview?.all_analytics :
          viewMode==='organic' ? productOverview?.organic_analytics :
          viewMode==='unattributed' ? productOverview?.direct_analytics : r.analytics;
  const targetCampaign=viewMode==='all'?'__trade_all__':
                      viewMode==='organic'?'tn_vitrine':
                      viewMode==='unattributed'?'':campaign;
  const targetScope=viewMode==='all'?'trade_product_all_measured':
                   viewMode==='organic'?'organic_vitrine_only':'unattributed_site_only';
  const authorized=a?.complete_aggregates===true&&(
    viewMode==='campaign' ? a.portfolio_id===portfolio&&a.campaign===campaign :
    product==='trade-em-numeros'&&productOverview?.scope==='trade_product_all_origins'&&
    productOverview.independent_of_paid_campaign===true&&
    a.independent_of_paid_campaign===true&&a.source_scope===targetScope&&a.campaign===targetCampaign
  );
  if(authorized){
   const s=a.summary;
   for(const [label,key] of [['Visitas com medição','visits'],['Ativo ≥10s','engaged_10'],['Ativo ≥30s','engaged_30'],['CTA oferta','offer_click'],['Com clique no checkout','checkout_click'],['Saída observada sem checkout','exit_without_checkout_observed'],['Saída rápida observada','quick_exit_observed'],['Sem clique no checkout','without_checkout_click']])metric($('journey'),label,fmt(s[key]));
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
   table('sources',(a.by_source||[]).map(e=>[e.channel,e.campaign||'(sem UTM)',e.creative,fmt(e.visits),fmt(e.checkout_click)]),5);
   table('daily',(a.by_day||[]).map(e=>[e.day,fmt(e.visits),fmt(e.checkout_click)]),3);
   table('visits',(a.recent_visits||[]).map(e=>[new Date(e.started_at).toLocaleString('pt-BR',{timeZone:'America/Sao_Paulo'}),e.device,Number.isFinite(e.max_active_ms)?(e.max_active_ms/1000).toFixed(1)+'s':'—',fmt(e.max_scroll)+'%',e.checkout_click?'Sim':'Não']),5);
   for(const [label,value] of [
     ['Visitas medidas',fmt(s.visits)],
     ['Com clique no checkout',fmt(s.checkout_click)],
     ['Taxa de clique no checkout',pct(s.checkout_click,s.visits)],
     ['Checkout após exploração',fmt(rd.after_exploration)],
     ['Checkout sem sinal prévio',fmt(rd.without_prior_signal)]
   ])metric($('commerce-funnel'),label,value);
   for(const e of a.hotmart_analytics_events||[]){const p=document.createElement('p');p.textContent=e.event_type+' · '+fmt(e.events)+' notificações';$('hotmart').append(p);}
   if(!(a.hotmart_analytics_events||[]).length)$('hotmart').textContent=
     'Sem notificação com xcod associado à origem analisada. A aprovação do Trade recebida pela Hotmart permanece registrada acima, sem atribuição individual.';
  }else{for(const id of ['journey','scroll','radar','hotmart','commerce-funnel'])unavailable($(id));for(const [id,n] of [['cta',3],['sources',5],['daily',3],['visits',5]])table(id,[],n);}
  $('status').textContent='Consulta concluída · '+new Date().toLocaleString('pt-BR');
 }catch(e){if(g!==generation)return;$('status').textContent='Consulta indisponível; nenhuma métrica presumida.';for(const id of ['meta','arrivals','journey','radar','hotmart'])unavailable($(id));}
}

/* PressOpen has a product-specific, read-only database. Shared Meta pixel/account
   are acquisition infrastructure, not product identifiers. */
function renderPressopen(r,selected){
 const p=r.pressopen;
 const ids=['arrivals','journey','scroll','cta','radar','hotmart','hotmart-product','commerce-funnel','sources','daily','visits','campaign-coverage'];
 if(!p||p.state!=='ok'||p.product_key!=='travessas-que-encantam'||p.campaign_id!==selected.id){
  for(const id of ['arrivals','journey','scroll','radar','hotmart','hotmart-product','commerce-funnel','campaign-coverage'])unavailable($(id));
  for(const [id,n] of [['cta',3],['sources',5],['daily',3],['visits',5]])table(id,[],n);
  $('status').textContent='PressOpen sem leitura confiável. Nunca misturar os números do Trade.';
  $('hotmart-product-note').textContent='Base comercial PressOpen indisponível.';
  return;
 }
 $('arrivals').textContent='Chegadas HTTP independentes do consentimento ainda não homologadas para PressOpen.';
 const creatives=Object.entries(p.analytics||{});
 const labels={a_emocional:'A · Emocional',b_pratico:'B · Prático',c_escolha:'C · Escolha',d_valor:'D · Valor'};
 const src=[],ctas=[];
 for(const [code,a] of creatives){
  const label=labels[code]||code;
  metric($('journey'),label+' · Visitas medidas',fmt(a.visits));
  metric($('journey'),label+' · Cliques de checkout',fmt(a.checkout_click));
  metric($('journey'),label+' · Eventos sem page_view',fmt(a.events_without_page_view));
  for(const depth of [25,50,75,100]){
   const el=document.createElement('p');el.className='trade-note';
   el.textContent=label+' · Rolagem '+depth+'%: '+fmt(a['scroll_'+depth])+' sessões medidas';
   $('scroll').append(el);
  }
  src.push(['Meta (UTM)',p.campaign_utm,code,fmt(a.visits),fmt(a.checkout_click)]);
  ctas.push(['Clique de compra',label,fmt(a.checkout_click)]);
 }
 table('sources',src,5);table('cta',ctas,3);table('daily',[],3);table('visits',[],5);
 $('campaign-coverage-note').textContent='Somente eventos enviados ao coletor PressOpen com origem exata e consentimento. Não equivalem aos cliques Meta.';
 $('conversion-mode-note').textContent='T01 e T03 são campanhas distintas. O Pixel PressOpen é compartilhado, não uma fonte de vendas por produto.';
 $('details-mode-note').textContent='Identificação por utm_campaign e utm_content; visitas sem consentimento podem não aparecer.';
 $('commerce-mode-note').textContent='Notificações Hotmart do produto Travessas (9229361) e bump Copinho (9229513). Só há atribuição com origem validada.';
 $('hotmart-product-note').textContent='Nenhuma venda sem origem comprovada será creditada a C ou D.';
 if(p.hotmart_state==='available'&&p.commerce){
  for(const [code,c] of Object.entries(p.commerce)){
   const label=labels[code]||code;
   metric($('hotmart-product'),label+' · Compras principais',fmt(c.approved_products));
   metric($('hotmart-product'),label+' · Order bumps',fmt(c.approved_bumps));
   metric($('hotmart-product'),label+' · Reembolsos',fmt(c.refund_products+c.refund_bumps));
   metric($('commerce-funnel'),label+' · Abandonos notificados',fmt(c.abandon_events));
  }
  $('hotmart').textContent='Compra e bump independentes. Receita indisponível até homologar o valor por item no webhook.';
 }else{
  for(const id of ['hotmart-product','commerce-funnel'])unavailable($(id));
  $('hotmart').textContent='Origem comercial indisponível. Validar migração src/sck/xcod, read-only DB e webhook real.';
 }
 $('radar').textContent='Comparação por comportamento observado; não extrapolar intenção ou venda a partir de um clique.';
 metric($('meta'),'Teto total da campanha',brl(p.budget_limit_brl));
 const note=$('meta-note');
 const title=document.createElement('p');title.textContent='Custos por criativo (opcionais, informados manualmente; não são gastos confirmados pela API):';
 note.append(title);
 for(const [code] of creatives){
  const label=document.createElement('label');label.className='period-label';label.textContent=' '+(labels[code]||code)+' · R$ ';
  const inp=document.createElement('input');inp.type='number';inp.step='0.01';inp.min='0';
  inp.style.maxWidth='88px';inp.style.margin='0 12px 0 5px';
  const key='pressopen-meta-cost-'+selected.id+'-'+code;
  inp.value=localStorage.getItem(key)||'';inp.placeholder='—';
  inp.addEventListener('change',()=>{
   if(inp.value===''||!Number.isFinite(Number(inp.value))||Number(inp.value)<0) localStorage.removeItem(key);
   else localStorage.setItem(key,inp.value);
  });
  label.append(inp);note.append(label);
 }
 $('status').textContent='Portfólio Leonardo Cunha · '+p.campaign_name+' · consulta '+new Date(p.generated_at).toLocaleString('pt-BR');
}

function option(text,value){const o=document.createElement('option');o.textContent=text;o.value=value;return o;}
let currentPortfolioInfo=null;
async function syncCatalog({keep=true}={}){
 const g=++catalogGeneration;
 const portfolio=$('portfolio').value;
 const previousProduct=keep?$('product').value:(new URLSearchParams(location.search).get('product')||'');
 const previousCampaign=keep?$('campaign').value:(new URLSearchParams(location.search).get('campaign')||'');
 $('catalog-refresh').disabled=true;
 $('catalog-status').textContent='Consultando produtos do portfólio…';
 try{
  const pres=await fetch('/api/portfolio-products?'+new URLSearchParams({portfolio}),{cache:'no-store'});
  if(!pres.ok)throw Error('portfolio');
  const p=await pres.json();
  if(g!==catalogGeneration||$('portfolio').value!==portfolio)return;
  if(p.portfolio_id!==portfolio||!Array.isArray(p.products))throw Error('portfolio-scope');
  currentPortfolioInfo=p;
  const title='Portfólio '+p.portfolio_name;
  $('context-name').textContent=title;
  $('product-title').textContent=title;
  document.title='Intelligence · '+title;
  $('product').replaceChildren(option('Selecione um produto',''),
   ...p.products.map(product=>option(product.product_name+(product.brand&&product.brand!==product.product_name?' · '+product.brand:''),product.product_key)));
  $('product').disabled=false;
  $('product').value=p.products.some(product=>product.product_key===previousProduct)?previousProduct:'';
  const selectedProduct=p.products.find(product=>product.product_key===$('product').value);
  $('product-context').textContent=selectedProduct
   ? 'Produto: '+selectedProduct.product_name+(selectedProduct.brand?' · '+selectedProduct.brand:'')
   : 'Selecione um produto para consultar suas campanhas sem misturar dados.';
  const shared=p.shared_pixel;
  $('portfolio-meta').textContent=shared?'Infraestrutura publicitária compartilhada: '+shared.name+' · produtos e vendas permanecem separados.':
     'Campanhas e produtos segregados dentro do portfólio.';
  if(!selectedProduct){
   catalog=null;++generation;
   $('campaign').replaceChildren(option('Selecione primeiro um produto',''));
   $('campaign').disabled=true;$('campaign-stamp').textContent='Portfólio · sem produto selecionado';
   $('unassigned').textContent='';
   $('catalog-status').textContent='Portfólio carregado · selecione um produto.';
   await refresh();return;
  }
  $('catalog-status').textContent='Sincronizando campanhas de '+selectedProduct.product_name+'…';
  const res=await fetch('/api/catalog?'+new URLSearchParams({portfolio,product:selectedProduct.product_key}),{cache:'no-store'});
  if(!res.ok)throw Error('catalog');
  const result=await res.json();
  if(g!==catalogGeneration||$('portfolio').value!==portfolio||$('product').value!==selectedProduct.product_key)return;
  if(result.portfolio_id!==portfolio||result.product_key!==selectedProduct.product_key||result.account_id!==selectedProduct.account_id)throw Error('product-scope');
  catalog=result;
  const names={current:'Sincronizado',stale:'Última leitura válida',authorization_required:'Meta sem autorização · histórico',unavailable:'Meta indisponível · histórico'};
  $('catalog-status').textContent=(names[result.status]||result.status)+(result.synced_at?' · '+new Date(result.synced_at).toLocaleString('pt-BR'):'');
  $('campaign').replaceChildren(...result.campaigns.map(c=>option(c.name+' · '+c.status+(c.catalog_presence==='not_returned'?' · histórico':''),c.id)));
  const want=previousCampaign;
  const preferred=selectedProduct.product_key==='travessas-que-encantam'?'120252974321800548':'';
  if(result.campaigns.some(c=>c.id===want))$('campaign').value=want;
  else if(result.campaigns.some(c=>c.id===preferred))$('campaign').value=preferred;
  $('campaign').disabled=!result.campaigns.length;
  $('unassigned').textContent=result.unassigned.length?'Campanhas ainda não vinculadas a produtos: '+result.unassigned.map(c=>c.name+' ('+c.id+')').join(' · '):'';
  const chosen=result.campaigns.find(c=>c.id===$('campaign').value);
  $('campaign-stamp').textContent=chosen?chosen.name:'Sem campanha';
  await refresh();
 }catch(e){
  if(g===catalogGeneration){
   catalog=null;++generation;$('campaign').replaceChildren();$('campaign').disabled=true;
   $('catalog-status').textContent='Catálogo do portfólio/produto indisponível.';
   await refresh();
  }
 }finally{
  if(g===catalogGeneration)$('catalog-refresh').disabled=false;
 }
}
$('portfolio').addEventListener('change',()=>{
 catalog=null;currentPortfolioInfo=null;++generation;
 $('product').value='';$('campaign').replaceChildren();$('campaign').disabled=true;
 syncCatalog({keep:false});
});
$('product').addEventListener('change',()=>{
 catalog=null;++generation;$('campaign').replaceChildren();$('campaign').disabled=true;
 syncCatalog({keep:true});
});
$('campaign').addEventListener('change',()=>{
 const chosen=catalog?.campaigns.find(c=>c.id===$('campaign').value);
 $('campaign-stamp').textContent=chosen?.name||'Sem campanha';refresh();
});
$('journey-view').addEventListener('change',()=>{
 const u=new URL(location.href);u.searchParams.set('journey',$('journey-view').value);
 history.replaceState(null,'',u);updateJourneyView();refresh();
});
$('days').addEventListener('change',refresh);
$('refresh').addEventListener('click',()=>syncCatalog());
$('catalog-refresh').addEventListener('click',()=>syncCatalog());
const query=new URLSearchParams(location.search);
const initial=query.get('portfolio');
if(['1626300369207995','350666871461151'].includes(initial))$('portfolio').value=initial;
const initialJourney=query.get('journey');
if(['all','campaign','organic','unattributed'].includes(initialJourney))$('journey-view').value=initialJourney;
syncCatalog({keep:false});
setInterval(()=>{if(document.visibilityState==='visible'&&!$('catalog-refresh').disabled)syncCatalog();},120000);
