(() => {
'use strict';
const $ = id => document.getElementById(id);
const T02_START='2026-12-03T08:10';
const T04_START='2026-12-07T00:00';
const T04='mapa_criterio_t04_202612';
const T05_START='2026-12-10T17:40';
const T05_BR='mapa_criterio_t05_br_202612';
const T05_ES='mapa_criterio_t05_latam_202612';
const T03_START='2026-12-04T19:30';
const T03='mapa_criterio_t03_202612';
const T02='mapa_criterio_v2_202612';
const campaignAds={ [T02]:['120252960922250503','120252961125870503','120252961225530503','120252961190100503'],[T03]:['120252999997120503','120253000388110503'],[T04]:['120253025799700503','120253025774020503'],[T05_BR]:['120253103353010503','120253103343250503'],[T05_ES]:['120253103368230503','120253103375560503']};
const campaignStart=key=>key===T05_BR||key===T05_ES?T05_START:key===T04?T04_START:key===T03?T03_START:T02_START;
const CAMPAIGN_PREFERENCE_KEY='upexflow.intelligence.mapa.campaign.v1';
const persistedCampaigns=new Set([T02,T03,T04,T05_BR,T05_ES]);
// Store only a valid campaign key, never a cached metrics snapshot or arbitrary URL input.
function preferredCampaign(){
  try {
    const saved=localStorage.getItem(CAMPAIGN_PREFERENCE_KEY);
    if(persistedCampaigns.has(saved))return saved;
  } catch (_) { /* Private browsing/storage blocked: use deterministic default. */ }
  return T05_BR;
}
function rememberCampaign(campaign){
  if(!persistedCampaigns.has(campaign))return;
  try {localStorage.setItem(CAMPAIGN_PREFERENCE_KEY,campaign);}catch(_){}
}
const state = { data:null, scopeData:null, campaign:'mapa_criterio_v2_202612', since:'2026-12-03T08:10', group:'all', query:'', busy:false, loadedKey:null, scopeStale:false, scopeAsOf:null, metaAuthorization:null, retryPending:false };
const knownCampaigns = {
 'mapa_criterio_t04_202612':'T04 · Tráfego LPV · C12 / C13',
 [T05_BR]:'T05 · Brasil · LPV · Clayton / Apresentadora',
 [T05_ES]:'T05 · LATAM · Purchase · Clayton ES / Presentadora ES',
 '120252914026030503':'MAPA | Brasil | Vendas | C10+C10-B | T01',
 'mapa_criterio_v2_202612':'T02 · Vendas · V2-C / G / H / I',
 'mapa_criterio_t03_202612':'T03 · Alcance · Sofia / Skyo'
};
const knownAds = {
 '120253025799700503':'C12 · Carrossel MAPA V2',
 '120253025774020503':'C13 · Clayton',
 '120253103353010503':'T05 BR · Clayton',
 '120253103343250503':'T05 BR · Apresentadora',
 '120253103368230503':'T05 LATAM · Clayton ES',
 '120253103375560503':'T05 LATAM · Presentadora ES',
 '120252914026040503':'C10 — Escolha sua IA com critério',
 '120252960922250503':'V2-C · Mesmo Pedido',
 '120252961125870503':'V2-G · Clayton',
 '120252961225530503':'V2-H · Sofia',
 '120252961190100503':'V2-I · Skyo',
 '120252999997120503':'T03 · V2-H · Sofia',
 '120253000388110503':'T03 · V2-I · Skyo'
};
const eventLabels = {
 page_view:'Chegou à landing',
 section_view:'Visualizou seção',
 app_interest_click:'Clicou para conhecer o app',
 theme_view:'Tema inicial',
 scroll_100:'Chegou ao fim da página',
 scroll_start:'Iniciou rolagem (desde 08/12)',
 scroll_5:'Rolou 5% (desde 08/12)',
 scroll_10:'Rolou 10% (desde 08/12)',
 scroll_25:'Rolou 25%',
 scroll_50:'Rolou 50%',
 scroll_75:'Rolou 75%',
 scroll_90:'Rolou 90%',
 engaged_10:'Aba visível por 10 segundos',
 engaged_30:'Aba visível por 30 segundos',
 checkout_click:'Clicou para abrir o checkout',
 page_exit:'Saída da página observada'
};
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const numeric = value => Number(value || 0);
const fmt = value => numeric(value).toLocaleString('pt-BR',{maximumFractionDigits:0});
const money = value => numeric(value).toLocaleString('pt-BR',{style:'currency',currency:'BRL'});
const pct = value => numeric(value).toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2})+'%';
const duration = value => Math.round(numeric(value)/1000)+'s';
const shortId = value => String(value || '').slice(0,8);
const dateFormat = value => {
 if (!value) return '—';
 const t=new Date(value);
 return Number.isNaN(t.getTime())?'—':t.toLocaleString('pt-BR',{
  timeZone:'America/Sao_Paulo',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
};
const names = {
 campaign: code => knownCampaigns[String(code)] || (String(code || '').match(/^[0-9]{12,}$/) ? 'Campanha '+code+' · nome não validado' : (code || 'Não identificada')),
 ad: code => knownAds[String(code)] || (String(code || '').match(/^[0-9]{12,}$/) ? 'Criativo '+code+' · nome não validado' : (code || 'Não identificado'))
};
const channel = value => ({fb:'Facebook (etiqueta da URL)',facebook:'Facebook (etiqueta da URL)',th:'Threads (etiqueta da URL)',threads:'Threads (etiqueta da URL)',ig:'Instagram (etiqueta da URL)',wa:'WhatsApp (etiqueta da URL)',meta:'Meta (inferido)',direct:'Direto',direct_or_unknown:'Direto / desconhecido'}[String(value||'')] || String(value||'Origem não informada'));
const scoped = () => state.campaign!=='all';
const metrics = () => scoped()?state.scopeData:state.data?.analytics;
const getRows = () => metrics()?.recent_visits || [];
const getEvents = () => metrics()?.visit_events || [];
const getSummary = () => metrics()?.summary || {};
const getSources = () => metrics()?.by_source || [];
const getHotmartAttribution = () => metrics()?.hotmart_analytics_events || [];
function campaignSinceISO() { return state.since+':00-03:00'; }
function populateCampaignSelect(){
 const sel=$('campaign-scope'), current=state.campaign;
 const existing=new Set(Array.from(sel.options).map(x=>x.value));
 const sources=state.data?.analytics?.by_source||[];
 for(const row of sources){
  const key=String(row.campaign||'');
  if(!key || key.startsWith('qa_') || key==='unattributed' || key==='mapa_criterio_v2_202612' || existing.has(key))continue;
  if(!/^[a-zA-Z0-9_.-]{2,100}$/.test(key))continue;
  const opt=document.createElement('option');opt.value=key;
  opt.textContent='Histórico: '+names.campaign(key);
  const historic=sel.querySelector('option[value="all"]');
  sel.insertBefore(opt,historic);existing.add(key);
 }
 sel.value=current;
}
function renderScope(){
 const historical=state.campaign==='all';
 $('scope-panel').classList.toggle('is-historical',historical);
 $('since-wrap').hidden=historical; $('scope-reset').hidden=historical||!campaignAds[state.campaign];
 set('scope-message',historical?
  'Visão histórica explicitamente selecionada: campanhas de períodos diferentes podem aparecer. Não usar para avaliar o lançamento da T02.':
  'Escopo exato de '+names.campaign(state.campaign)+' · '+(state.campaign==='mapa_criterio_v2_202612'&&state.since!==T02_START?'RECORTE PERSONALIZADO: ':'Marco inicial: ')+state.since.replace('T',' ')+' BRT · janela móvel de '+$('period').value+' dia(s). Outras campanhas ficam excluídas.');
 const complete=state.scopeData?.complete_aggregates===true;
 set('scope-state',historical?'HISTÓRICO · sem isolamento':complete?
  (state.scopeStale?'DESATUALIZADO · última leitura válida '+dateFormat(state.scopeAsOf)+' · '+fmt(getSummary().visits)+' visitas atribuídas':'ISOLADO · '+fmt(getSummary().visits)+' visitas atribuídas'):
  'Dados da campanha indisponíveis');
}

const isGood = () => Boolean(state.data?.landing?.check_state==='pending' ||
 (state.data?.landing?.ok && state.data?.landing?.tracker_in_html && !state.data?.errors?.length));
function set(id,text) {const element=$(id);if(element)element.textContent=String(text);}
function tableEmpty(columns,message) {return '<tr><td colspan="'+columns+'" class="empty-cell">'+esc(message)+'</td></tr>';}
function setHTML(id,html){const element=$(id);if(element)element.innerHTML=html;}
function renderSystem(){
 const d=state.data||{}, connection=$('connection'),errors=d.errors||[];
 const okay=isGood();
 connection.textContent=state.scopeStale?'Dados desatualizados · última leitura válida':
  d.landing?.check_state==='pending'?'Landing em verificação':
  okay?'Analytics operacional':'Verificar Analytics/Hotmart';
 connection.className='connection '+(state.scopeStale?'error':okay?'online':'error');
 const alert=$('system-alert');
 if(state.scopeStale || errors.length || (!d.landing?.ok && d.landing?.check_state!=='pending')) {
  alert.classList.remove('hidden');
  const issues=[state.scopeStale?'Atualização remota pendente: último snapshot validado em '+dateFormat(state.scopeAsOf)+' (BRT); não são dados ao vivo':null,
    ...errors,!d.landing?.ok && d.landing?.check_state!=='pending'?'verificação da landing pública indisponível':null].filter(Boolean);
  alert.textContent=issues.join(' • ')+'. A campanha selecionada permanece isolada.';
 } else alert.classList.add('hidden');
 set('last-update',state.scopeStale?'Última leitura válida '+dateFormat(state.scopeAsOf)+' (BRT)':'Última leitura '+dateFormat(state.scopeAsOf||d.generated_at)+' (BRT)');
 set('analytics-timestamp',(scoped()?'Campanha isolada · ':'Eventos gerais · ')+dateFormat(metrics()?.generated_at||d.analytics?.generated_at)+(state.scopeStale?' · DESATUALIZADO':''));
}
function renderMeta(){
 const meta=state.data?.meta||{}, allRows=meta.rows||[];
 const rows=scoped()?allRows.filter(item=>{
  const n=String(item.name||'');
  if(meta.source_mode==='meta_api')return meta.campaign===state.campaign && (campaignAds[state.campaign]||[]).includes(String(item.ad_id));
  if(state.campaign===T02)return /(?:\bT02\b|\bV2-[CGHI]\b)/i.test(n) && !/\bT03\b/i.test(n);
  if(state.campaign===T03)return /\bT03\b/i.test(n);
  if(state.campaign===T04||state.campaign===T05_BR||state.campaign===T05_ES)return false;
  return n.includes(state.campaign);
 }):allRows;
 const summary=scoped()?{
  impressions:rows.reduce((s,r)=>s+numeric(r.impressions),0),
  link_clicks:rows.reduce((s,r)=>s+numeric(r.link_clicks),0),
  spend:rows.reduce((s,r)=>s+numeric(r.spend),0)
 }:(meta.summary||{});
 const snapshotMatched=!scoped()||rows.length>0;
 if(meta.available && snapshotMatched){
  const impressions=numeric(summary.impressions),clicks=numeric(summary.link_clicks);
  set('ad-impressions',fmt(impressions));
  set('ad-clicks',fmt(clicks));
  set('ad-ctr',impressions?pct(100*clicks/impressions):'—');
  set('ad-spend',money(summary.spend));
  set('ad-cpc',clicks?money(summary.spend/clicks):'—');
  set('ad-cpm',impressions?money(summary.spend*1000/impressions):'—');
  const reach=meta.source_mode==='meta_api' && meta.campaign===state.campaign && Number.isFinite(meta.campaign_reach)?meta.campaign_reach:null;
  set('ad-reach',reach===null?'N/D':fmt(reach));
  set('ad-frequency',reach>0?(impressions/reach).toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}):'—');
  const fileTime=meta.source_modified_at?dateFormat(meta.source_modified_at)+' (BRT)':'não informado';
  const windowText=meta.range_text||'período não informado';
  const origin=meta.source_mode==='meta_api'?'Meta Marketing API (leitura direta)':meta.source_mode==='download_detected'?'Excel detectado em Downloads':meta.source_mode==='campaign_local_archive'?'Exportação Meta arquivada':'Excel local importado';
  const campaignMode=meta.granularity==='campaigns';
  set('meta-name-header',campaignMode?'CAMPANHA':'ANÚNCIO');
  set('creative-section-title',campaignMode?'Como cada campanha está performando?':'Qual mensagem está atraindo cliques?');
  const isApi=meta.source_mode==='meta_api';
  set('meta-timestamp',state.scopeStale?'Meta · snapshot preservado':isApi?'Meta API · consulta automática (até 90s de cache)':'Meta Ads · arquivo local (sem API)');
  set('meta-notice',isApi?
   'Período: '+windowText+' · campanha isolada · '+origin+' · consulta de '+fileTime+' · Cliques = cliques no link (inline_link_clicks). A Meta pode atrasar a consolidação dos dados.':
   'Período: '+windowText+' · '+(scoped()?'Campanha selecionada · ':'')+numeric(rows.filter(r=>r.status==='active').length)+(campaignMode?' campanhas ativas':' anúncios ativos')+' no snapshot ('+rows.length+' com métricas) · '+origin+' · '+(meta.source_file||'não informado')+' · arquivo de '+fileTime+'. Atualizar recarrega o Excel, não consulta a Meta Ads.');
 }else{
  ['ad-impressions','ad-clicks','ad-ctr','ad-spend','ad-cpc','ad-cpm','ad-reach','ad-frequency'].forEach(id=>set(id,'N/D'));
  set('meta-timestamp',scoped()?'Meta · sem leitura validada da campanha':'Meta · sem leitura validada');
  set('meta-notice',scoped() && state.metaAuthorization==='authorization_required'?
   'Meta Marketing API ainda não autorizada nesta conta. Métricas aguardam permissão ads_read.':
   scoped() && state.metaAuthorization==='read_failed'?
   'A consulta Meta Marketing API falhou; nenhuma métrica foi inventada. Verifique a autorização ads_read.':
   meta.available && scoped()?
   'O Excel disponível não contém anúncios identificados da campanha selecionada ('+names.campaign(state.campaign)+'). Não misturar métricas de outras campanhas nem presumir gasto zero; importe exportação com janela correspondente.':
   (meta.warning||'Fonte Meta indisponível. Recarregue para tentar novamente.'));
 }
 const filtered=rows.filter(item=>state.group==='all'||(state.group==='sales'&&item.group!=='Alcance')||(state.group==='reach'&&item.group==='Alcance'));
 const sort=[...filtered].sort((a,b)=>numeric(b.ctr)-numeric(a.ctr));
 const table=sort.length?sort.map(item=>{
  const best=meta.granularity!=='campaigns' && numeric(item.ctr)>=3 && item.group!=='Alcance';
  const group=item.group==='Alcance'?'Alcance':item.group;
  return '<tr>'+
   '<td><div class="name-main">'+esc(item.name)+'</div><div class="name-sub"><span class="tag">'+esc(group)+'</span>'+([T04,T05_BR,T05_ES].includes(state.campaign)?' <span class="tag">LPV: '+(Number.isFinite(item.landing_page_views)?fmt(item.landing_page_views):'N/D')+'</span>':'')+'</div></td>'+
   '<td><span class="tag '+(item.status==='active'?'green':'')+'">'+esc(({active:'Ativo',paused:'Pausado',pending:'Preparando'}[item.status]||'Não consultada'))+'</span></td>'+
   '<td class="number">'+fmt(item.impressions)+'</td>'+
   '<td class="number">'+fmt(item.link_clicks)+'</td>'+
   '<td><div class="ctr-bar"><span class="ctr-mini"><i style="width:'+Math.min(100,Math.max(2,numeric(item.ctr)/8*100))+'%"></i></span><span class="'+(best?'ctr-high':'')+'">'+pct(item.ctr)+'</span></div></td>'+
   '<td class="number">'+(item.cpc===null?'—':money(item.cpc))+'</td>'+
   '<td class="number">'+money(item.spend)+'</td></tr>';
 }).join(''):tableEmpty(7,meta.granularity==='campaigns'?'Nenhuma campanha para o filtro.':'Nenhum anúncio para este filtro ou exportação ausente.');
 setHTML('campaign-table',table);
 const sales=rows.filter(r=>r.group!=='Alcance' && r.impressions>0).sort((a,b)=>b.ctr-a.ctr);
 if(meta.granularity==='campaigns'){
  set('creative-insight-title','Visão agregada por campanha, não por anúncio.');
  set('creative-insight-text','Este snapshot atualiza os totais de gasto, impressões e cliques da conta. Não identifica qual criativo gerou cada resultado. Para comparar C08, C09, C10 e C10-B, importe uma exportação por anúncio do mesmo período.');
  set('creative-insight-extra','A janela deste arquivo pode incluir campanhas históricas, inclusive inativas. Não comparar com indicadores de outro período.');
 }else if(sales.length){
  const best=sales[0];
  set('creative-insight-title',best.code+' está atraindo mais cliques por impressão.');
  set('creative-insight-text',best.name+' registrou CTR de '+pct(best.ctr)+', com '+fmt(best.link_clicks)+' cliques e '+fmt(best.impressions)+' impressões no snapshot. Compare somente anúncios com objetivo e públicos equivalentes.');
  set('creative-insight-extra','CTR isolado não comprova venda. Em especial, os anúncios de alcance não devem ser julgados apenas por cliques.');
 }else{
  set('creative-insight-title',rows.length?'Entrega e alcance da campanha':'Aguardando leitura da Meta.');
  set('creative-insight-text',rows.length?'Compare a entrega e os custos entre criativos de mesmo objetivo. Amostras pequenas ainda não sustentam decisões.':'A consulta automática da Meta é a fonte prioritária. O Excel permanece como alternativa.');
  set('creative-insight-extra','Evite comparar alcance com vendas como se tivessem o mesmo objetivo.');
 }
}
function renderTrafficQuality(){
 const rows=getRows(), events=getEvents();
 const visits=rows.map(r=>({id:String(r.visit_id||''),time:Date.parse(r.started_at||''),creative:String(r.creative||'')}))
  .filter(r=>Number.isFinite(r.time)).sort((a,b)=>a.time-b.time);
 let burst=[];
 for(let i=0;i<visits.length;i++){
  const subset=[];
  for(let j=i;j<visits.length&&visits[j].time-visits[i].time<120000;j++)subset.push(visits[j]);
  const creatives=new Set(subset.map(r=>r.creative).filter(id=>/^[0-9]{12,20}$/.test(id)));
  if(subset.length>=12&&creatives.size>=4&&subset.length>burst.length)burst=subset;
 }
 const suspectIds=new Set(burst.map(r=>r.id));
 const clickEvents=events.filter(e=>e.event==='checkout_click');
 const suspectClicks=clickEvents.filter(e=>suspectIds.has(String(e.visit_id||''))).length;
 const clickVisits=rows.filter(r=>Number(r.checkout_click)>0).length;
 const suspectClickVisits=rows.filter(r=>suspectIds.has(String(r.visit_id||''))&&Number(r.checkout_click)>0).length;
 const outside=scoped()?state.scopeData?.unattributed_context:null;
 const note=rows.length<numeric(getSummary().visits)?'A lista detalhada cobre apenas parte das visitas totais; os números abaixo referem-se a essa amostra.':'A lista detalhada cobre todas as visitas desta janela.';
 setHTML('traffic-quality',
  '<div class="subheader"><h3>Qualidade da medição · auditoria</h3><span>Lotes suspeitos não são apagados</span></div>'+
  '<p><strong>'+fmt(rows.length)+'</strong> carregamentos detalhados · <strong>'+fmt(clickVisits)+'</strong> visitas com CTA · <strong>'+fmt(clickEvents.length)+'</strong> eventos de clique no checkout. São três medidas distintas.</p>'+
  (burst.length?
   '<p><strong>Atenção:</strong> '+fmt(burst.length)+' carregamentos concentrados em menos de 2 minutos e pelo menos 4 IDs de criativos diferentes: <strong>possível lote de QA</strong>. Nesse lote, '+fmt(suspectClickVisits)+' visitas acionaram CTA, produzindo '+fmt(suspectClicks)+' eventos de clique.</p>' :
   '<p>Nenhum lote com o padrão de concentração definido para triagem foi encontrado nesta amostra.</p>')+
  '<p><strong>Fora do lote sinalizado:</strong> '+fmt(rows.length-burst.length)+' carregamentos, '+fmt(clickVisits-suspectClickVisits)+' visitas com CTA e '+fmt(clickEvents.length-suspectClicks)+' eventos de checkout. Isso NÃO certifica que essas visitas sejam reais ou pagas.</p>'+
  (outside&&Number.isSafeInteger(outside.visits)?'<p><strong>Fora da campanha selecionada:</strong> '+fmt(outside.visits)+' carregamento(s) sem etiqueta de campanha, com '+fmt(outside.checkout_visits)+' visita(s) que acionaram o checkout. Esses eventos EXISTEM na medição própria, mas não pertencem à atribuição da '+esc(names.campaign(state.campaign))+'.</p>':'')+
  '<p class="footnote">'+note+' Os indicadores originais acima continuam brutos. Sem venda validada pela Hotmart não existe ROAS ou conversão atribuída comprovada. O painel não pausa campanhas.</p>'
 );
}
const sectionNames={topo:'Hero',aplicativo:'Meu Mapa de IA',app_percurso:'App · percurso 7 + 31',app_recursos:'App · recursos',app_mockups:'App · mockups',app_acesso:'App · acesso',app_cta:'App · CTA final',dor:'Dor',personagens:'Personagens',faixa_presente:'Faixa do presente',metodo:'Método MAPA',primeiros_passos:'Primeiros passos',leva:'Pacote completo',antes_depois:'Antes e depois',objecoes:'Objeções',oferta:'Oferta',autor:'Autor',faq:'FAQ',chamada_final:'Chamada final',rodape:'Rodapé',perfis_ilustrativos:'Perfis ilustrativos',autor_link:'Link do autor',metodo_pacote:'Método → pacote',pacote_oferta:'Pacote → oferta',cabecalho:'Cabeçalho',primeira_dobra:'Hero',conteudo:'Final do app',barra_fixa:'Barra fixa',menu:'Menu',light:'Claro',dark:'Escuro'};
function versionName(v){return v==='mapa-r5102-20261208-scroll-r1'?'R5.10.2 · scroll inicial / CTA estável':v==='mapa-r5101-20261204-telemetry-r1'?'R5.10.1 · medição corrigida':v==='mapa-personas-20261203-r4a'?'R4a / R5.10.1 antes da correção (etiqueta compartilhada)':v==='mapa-personas-20261203-r4'?'R4 · inicial':v==='r4-attribution-20261201'?'Anterior à R4 (tracker de 01/12)':v||'Não identificada';}
function renderTelemetry(){
 const m=metrics()||{}, vs=m.by_version||[], es=m.event_breakdown||[];
 const fmtv=(n,v,k)=>{if(['scroll_100','app_interest_click'].includes(k)&&!['mapa-personas-20261203-r4a','mapa-r5101-20261204-telemetry-r1'].includes(v.landing_version))return '—';if(k==='visits')return fmt(n);return fmt(n)+' ('+(v.visits?Math.round(1000*numeric(n)/v.visits)/10:0).toLocaleString('pt-BR')+'%)';};
 setHTML('version-breakdown',vs.length?'<div class="table-scroll"><table class="data-table"><thead><tr><th>Versão</th><th>Visitas</th><th>25%</th><th>50%</th><th>75%</th><th>90%</th><th>100%</th><th>Conhecer app</th><th>Checkout</th></tr></thead><tbody>'+vs.map(v=>'<tr><td>'+esc(versionName(v.landing_version))+'</td>'+['visits','scroll_25','scroll_50','scroll_75','scroll_90','scroll_100','app_interest_click','checkout_click'].map(k=>'<td class="number">'+fmtv(v[k],v,k)+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>':'<p class="footnote">Aguardando leitura por versão na campanha.</p>');
 setHTML('event-breakdown',es.length?'<div class="table-scroll"><table class="data-table"><thead><tr><th>Evento</th><th>Seção / botão</th><th>Versão</th><th>Visitas</th><th>Eventos</th></tr></thead><tbody>'+es.map(e=>'<tr><td>'+esc(eventLabels[e.event]||e.event)+'</td><td>'+esc(sectionNames[e.slot]||e.slot)+'</td><td>'+esc(versionName(e.landing_version))+'</td><td class="number">'+fmt(e.visits)+'</td><td class="number">'+fmt(e.events)+'</td></tr>').join('')+'</tbody></table></div>':'<p class="footnote">Aguardando eventos detalhados.</p>');
}

const RADAR_NUMERIC_FIELDS=['visits','app_interest_visits','checkout_visits','after_exploration','without_prior_signal','unclassified','app_before_checkout','section_before_checkout'];
function clearConversionRadar(message='Aguardando dados validados da campanha'){
 set('radar-state',message);
 for(const id of ['radar-visits','radar-app','radar-after','radar-early','radar-hotmart-events','radar-hotmart-approved','radar-purchases'])set(id,'—');
 set('radar-uncertain','Sem classificação validada para a campanha e a janela selecionadas.');
 set('radar-hotmart-note','Nenhuma conclusão comercial sem dados válidos.');
 setHTML('radar-funnel','<p class="footnote">Sem dados completos para o período selecionado.</p>');
 setHTML('radar-versions','<p class="footnote">Sem dados válidos por versão.</p>');
}
function renderConversionRadar(){
 const data=state.scopeData,radar=data?.conversion_radar;
 const correctScope=Boolean(scoped()&&data?.complete_aggregates===true&&data?.scope==='exact_campaign'&&
     data.campaign===state.campaign&&data.since?.slice(0,16)===state.since&&
     Number(data.window_days)===Number($('period').value)&&state.loadedKey===scopeRequestKey());
 const counts=radar?.counts||{};
 const numericOk=RADAR_NUMERIC_FIELDS.every(k=>Number.isSafeInteger(counts[k])&&counts[k]>=0);
 const totalsOk=counts.after_exploration+counts.without_prior_signal+counts.unclassified===counts.checkout_visits&&
     counts.checkout_visits<=counts.visits&&counts.app_interest_visits<=counts.visits;
 const hotmart=radar?.hotmart||{};
 const hotmartOk=Number.isSafeInteger(hotmart.matched_notifications)&&hotmart.matched_notifications>=0&&
     Number.isSafeInteger(hotmart.approved_notifications)&&hotmart.approved_notifications>=0&&
     hotmart.approved_notifications<=hotmart.matched_notifications&&hotmart.approved_unique_purchases===null;
 if(!correctScope||radar?.schema_version!==1||!numericOk||!totalsOk||!hotmartOk){
   clearConversionRadar(correctScope?'Radar não disponível neste snapshot · aguardando nova leitura':'Sem leitura validada para esta campanha');
   return;
 }
 const snapshotTime=dateFormat(state.scopeAsOf||data.generated_at);
 set('radar-state',(state.scopeStale?'SNAPSHOT DESATUALIZADO':'Analytics validado')+' · '+snapshotTime);
 const ids={'radar-visits':'visits','radar-app':'app_interest_visits','radar-after':'after_exploration','radar-early':'without_prior_signal'};
 for(const [id,key] of Object.entries(ids))set(id,fmt(counts[key]));
 set('radar-hotmart-events',fmt(hotmart.matched_notifications));
 set('radar-hotmart-approved',fmt(hotmart.approved_notifications));
 // No verified unique transaction ID means that this is unknown, never 0.
 set('radar-purchases','—');
 set('radar-uncertain','Total de visitas com clique no checkout: '+fmt(counts.checkout_visits)+
     ' · cronologia não classificável: '+fmt(counts.unclassified)+
     ' · viram interesse no app antes do checkout: '+fmt(counts.app_before_checkout)+
     ' · viram seção antes do checkout: '+fmt(counts.section_before_checkout)+'.');
 set('radar-hotmart-note',hotmart.matched_notifications?
   'Notificações vinculadas por origem de anúncio; eventuais repetições, reembolsos e aprovações ainda exigem reconciliação transacional.':
   'Nenhuma notificação vinculada por xcod exclusivo nesta consulta. Isso não prova ausência de vendas ou visitas ao checkout.');
 const totals=[
  ['Visitas observadas',counts.visits],
  ['Interesse no app · em qualquer momento',counts.app_interest_visits],
  ['Checkout após sinal de exploração',counts.after_exploration],
  ['Checkout sem sinal anterior registrado',counts.without_prior_signal],
  ['Checkout com cronologia insuficiente',counts.unclassified],
 ];
 setHTML('radar-funnel',totals.map(([label,v])=>{
  const share=counts.visits?Math.min(100,Math.max(0,100*v/counts.visits)):0;
  return '<div class="funnel-row"><label>'+esc(label)+'</label><div class="funnel-track"><div class="funnel-fill" style="width:'+share.toFixed(2)+'%"></div></div><strong>'+fmt(v)+'</strong></div>';
 }).join(''));
 const rows=Array.isArray(radar.by_version)?radar.by_version:[];
 setHTML('radar-versions',rows.length?
   '<div class="table-scroll"><table class="data-table"><thead><tr><th>Versão da landing</th><th>Visitas</th><th>Interesse no app</th><th>Checkout após exploração</th><th>Checkout sem sinal prévio</th><th>Não classificável</th></tr></thead><tbody>'+
   rows.map(v=>'<tr><td>'+esc(versionName(v.landing_version))+'</td>'+
    ['visits','app_interest_visits','after_exploration','without_prior_signal','unclassified']
     .map(k=>'<td class="number">'+(Number.isSafeInteger(v[k])&&v[k]>=0?fmt(v[k]):'—')+'</td>').join('')+'</tr>').join('')+
   '</tbody></table></div>':
   '<p class="footnote">Nenhuma versão registrada na janela consultada.</p>');
}

function renderLanding(){
 const s=getSummary(),visits=numeric(s.visits);
 set('lp-visits',fmt(visits));
 set('lp-engagement',fmt(s.engaged_10));
 set('lp-scroll',fmt(s.scroll_50));
 set('lp-checkout',fmt(s.checkout_click));
 renderTrafficQuality();
 const lines=[
 ['Carregaram',s.visits],['Aba visível ≥10s',s.engaged_10],
 ['Iniciou rolagem · desde 08/12',s.scroll_start],['Scroll ≥5% · desde 08/12',s.scroll_5],['Scroll ≥10% · desde 08/12',s.scroll_10],['Scroll ≥25%',s.scroll_25],
 ['Scroll ≥50%',s.scroll_50],['Scroll ≥75%',s.scroll_75],['Scroll ≥90%',s.scroll_90],['Scroll 100%',s.scroll_100],['Conhecer app',s.app_interest_click],['Clique checkout',s.checkout_click]
 ];
 setHTML('landing-funnel',lines.map(([label,value])=>{
   const share=visits?100*numeric(value)/visits:0;
   return '<div class="funnel-row"><label>'+esc(label)+'</label><div class="funnel-track"><div class="funnel-fill" style="width:'+share.toFixed(2)+'%"></div></div><strong>'+fmt(value)+'</strong></div>';
 }).join(''));
 renderTelemetry();
 const signals=[];
 if(visits<20) signals.push(['Amostra pequena','gold','Apenas '+fmt(visits)+' carregamentos. Ainda é cedo para apontar vencedores ou descartar a landing.']);
 if(numeric(s.engaged_10)>0) signals.push(['Atenção observada','green',fmt(s.engaged_10)+' visita(s) permaneceram com a aba visível por pelo menos 10 segundos.']);
 if(numeric(s.scroll_25)===0&&visits>0) signals.push(['Sem avanço de scroll','', 'Nenhum evento de rolagem de 25% foi recebido. Isso pode indicar leitura da primeira dobra ou encerramento, mas não comprova abandono.']);
 if(numeric(s.checkout_click)===0&&visits>0) {
  const outside=numeric(state.scopeData?.unattributed_context?.checkout_visits);
  signals.push(outside>0?['Sem clique atribuído à campanha','gold','Foram capturadas '+fmt(outside)+' visita(s) com clique no checkout fora do filtro desta campanha. Veja o painel de rastreamento próprio.']:
    ['Sem clique atribuído à campanha','gold','Nenhum CTA da campanha foi registrado nesta janela. O número não representa necessariamente todos os acessos ao site.']);
 }
 if(numeric(s.quick_exit_observed)>0) signals.push(['Saídas rápidas observadas','',fmt(s.quick_exit_observed)+' encerramentos detectados em menos de cinco segundos. Nem toda saída é capturada.']);
 if(!signals.length) signals.push(['Coleta iniciada','', 'Os eventos de navegação aparecerão aqui conforme a landing receber visitas.']);
 setHTML('diagnosis',signals.map(([title,color,body])=>'<div class="diagnosis-item"><span class="flag '+color+'">●</span><div><strong>'+esc(title)+'</strong><p>'+esc(body)+'</p></div></div>').join(''));
}
function renderSources(){
 const rows=getSources();
 setHTML('source-table',rows.length?rows.map(item=>{
 const channelName=channel(item.channel);
 return '<tr><td><span class="tag">'+esc(item.channel||'—')+'</span><div class="name-sub">'+esc(channelName)+'</div></td>'+
  '<td><div class="name-main">'+esc(names.campaign(item.campaign))+'</div><div class="source-micro">'+esc(item.campaign||'')+'</div></td>'+
  '<td><div class="name-main">'+esc(names.ad(item.creative))+'</div><div class="source-micro">'+esc(item.creative||'')+'</div></td>'+
  '<td class="number">'+fmt(item.visits)+'</td><td class="number">'+fmt(item.scroll_50)+'</td><td class="number">'+fmt(item.checkout_click)+'</td></tr>';
 }).join(''):tableEmpty(6,'Nenhuma origem registrada nesta janela.'));
}
function findDevice(id){const found=getEvents().find(event=>event.visit_id===id);return found?.device||'desconhecido';}
function renderVisits(){
 const q=state.query.trim().toLowerCase();
 const entries=getRows().filter(row=>[
  row.visit_id,row.channel,row.campaign,row.creative,
  names.campaign(row.campaign),names.ad(row.creative)
 ].join(' ').toLowerCase().includes(q));
 set('visit-count',fmt(entries.length)+' de '+fmt(getRows().length)+' visitas');
 setHTML('session-table',entries.length?entries.map(row=>{
  const milestone=Number(row.checkout_click)?'<span class="tag green">Checkout clicado</span>':
   Number(row.app_interest_click)?'<span class="tag green">Conheceu o app</span>':
   Number(row.quick_exit)?'<span class="tag gold">Saída rápida observada</span>':
   Number(row.engaged_10)?'<span class="tag green">10s engajado</span>':'<span class="tag">Entrada registrada</span>';
  const device=findDevice(row.visit_id);
  return '<tr><td>'+esc(dateFormat(row.started_at))+'</td>'+
   '<td><div class="name-main">'+esc(names.ad(row.creative))+'</div><div class="name-sub">'+esc(channel(row.channel))+' · <span class="source-micro">'+esc(shortId(row.visit_id))+'</span></div></td>'+
   '<td>'+esc(({mobile:'Celular',tablet:'Tablet',desktop:'Desktop'}[device]||'Outro'))+'</td>'+
   '<td class="number">'+duration(row.max_active_ms)+'</td>'+
   '<td class="number">'+fmt(row.max_scroll)+'%</td>'+
   '<td>'+milestone+'</td><td><button class="session-action" data-journey="'+esc(row.visit_id)+'">Ver trilha</button></td></tr>';
 }).join(''):tableEmpty(7,'Nenhuma visita encontrada para o filtro.'));
}
function renderCommerce(){
 const hotmart=state.data?.hotmart||{};
 if(scoped()){
  ['sales-window','sales-all','sales-webhooks'].forEach(id=>set(id,'—'));
  set('scope-commercial-note','Totais da API comercial não incluem identificação confiável da campanha. Ocultados para evitar misturar vendas antigas ou testes com a campanha selecionada.');
 }else{
  set('sales-window',hotmart.approved_window===undefined?'—':fmt(hotmart.approved_window));
  set('sales-all',hotmart.approved_total===undefined?'—':fmt(hotmart.approved_total));
  set('sales-webhooks',hotmart.webhook_events_total===undefined?'—':fmt(hotmart.webhook_events_total));
  set('scope-commercial-note','Totais históricos gerais, sem atribuição individual a campanhas.');
 }
 const list=getHotmartAttribution();
 if(list.length) setHTML('commercial-events',list.map(ev=>
  '<div><strong>'+esc(ev.event_type)+'</strong> · '+fmt(ev.events)+' notificação(ões) · origem '+esc(ev.origin_code||'desconhecida')+'</div>').join(''));
 else setHTML('commercial-events',scoped()?
  'Nenhum evento Hotmart associado ao xcod exclusivo dos anúncios desta campanha. Isso não prova que não houve vendas; a atribuição depende do xcod chegar corretamente.':
  'Nenhuma notificação de compra real do MAPA recebida pelo novo coletor até esta consulta. As dez notificações do teste oficial usaram produto fictício e foram descartadas por segurança.');
}
function renderPulse(){
 const s=getSummary(),ready=!!metrics()?.summary && (scoped()?state.scopeData?.complete_aggregates===true:true);
 set('pulse-visits',ready?fmt(s.visits):'—');
 set('pulse-engaged',ready?fmt(s.engaged_10):'—');
 set('pulse-checkout',ready?fmt(s.checkout_click):'—');
 set('pulse-scroll',ready?fmt(s.scroll_50):'—');
 set('pulse-read-state',!ready?'Sem leitura para os filtros':state.scopeStale?'DESATUALIZADO · último snapshot':'Leitura da campanha atual');
 set('pulse-read-time',ready?'Leitura '+dateFormat(state.scopeAsOf||metrics()?.generated_at)+' (BRT)':'Última atualização: —');
 set('pulse-landing-availability',ready?(state.scopeStale?'Snapshot validado · não é tempo real':'Eventos coletados · dados disponíveis'):'Sem resposta validada');
 const meta=state.data?.meta||{},matching=(meta.rows||[]).some(r=>meta.source_mode==='meta_api' ? meta.campaign===state.campaign && (campaignAds[state.campaign]||[]).includes(String(r.ad_id)) : state.campaign===T04?false:state.campaign===T03?/\bT03\b/i.test(String(r.name||'')):/\bT02\b|\bV2-[CGHI]\b/i.test(String(r.name||'')) && !/\bT03\b/i.test(String(r.name||'')));
 set('pulse-meta-availability',matching?(meta.source_mode==='meta_api'?'Meta API · dados automáticos':'Excel da campanha carregado'):(state.metaAuthorization==='authorization_required'?'Meta API · aguardando autorização ads_read':'Métricas Meta ainda indisponíveis'));
 set('pulse-hotmart-availability',!ready?'Sem consulta validada':getHotmartAttribution().length?'Eventos vinculados por origem (conferir status)':'Nenhuma notificação vinculada pelo xcod');
}

function renderOutsideCampaign(){
 const container=$('unattributed-telemetry');
 if(!container)return;
 const snapshot=scoped()?state.scopeData:null;
 if(!snapshot?.complete_aggregates || snapshot.campaign!==state.campaign){
  container.innerHTML='<h3>Rastreamento próprio · outros acessos</h3><p class="footnote">Consulta em atualização. Sem dados validados, não mostramos zero.</p>';
  return;
 }
 const rows=Array.isArray(snapshot.unattributed_by_variant)?snapshot.unattributed_by_variant:[];
 const summary=snapshot.unattributed_context||{};
 const labels={previsualizacao:'Prévia compacta (/mapa/compacta/)',oficial_compacta:'Landing oficial · App First',outras_versoes:'Landing anterior ou outras versões'};
 const count=value=>Number.isSafeInteger(value)&&value>=0?fmt(value):'—';
 const panels=rows.map(row=>
  '<div class="untracked-row"><strong>'+esc(labels[row.page_group]||'Versão não identificada')+'</strong>'+
  '<span>'+count(row.visits)+' carregamento(s) da página</span>'+
  '<span>'+count(row.checkout_visits)+' visita(s) com CTA · '+count(row.checkout_events)+' clique(s)</span>'+
  '<span>Rolagens: 25% '+count(row.scroll_25)+' · 50% '+count(row.scroll_50)+' · 75% '+count(row.scroll_75)+' · 100% '+count(row.scroll_100)+'</span>'+
  (row.last_checkout_brt?'<span>Último checkout clicado: '+esc(row.last_checkout_brt)+' BRT · '+count(row.checkout_last_hour)+' evento(s) na última hora</span>':'')+
  '</div>').join('');
 container.innerHTML=
  '<div class="subheader"><h3>Rastreamento próprio · acessos sem campanha</h3><span>Separado da atribuição de '+esc(names.campaign(state.campaign))+'</span></div>'+
  '<p class="outside-summary">O banco registrou <strong>'+count(summary.visits)+' visita(s) sem campanha</strong>, com <strong>'+count(summary.checkout_visits)+' visita(s) que acionaram o checkout</strong>. Estes eventos não aparecem no funil dos anúncios, mas estão preservados na nossa API.</p>'+
  (panels?'<div class="untracked-grid">'+panels+'</div>':'<p class="footnote">Não foram encontrados eventos sem campanha na janela selecionada.</p>')+
  '<p class="footnote">A prévia é separada da página oficial. Cliques não comprovam compra e visitas não são pessoas únicas. Não atribuir acessos sem UTM à T04.</p>';
}

function renderAcquisition(){
 const meta=state.data?.meta||{},valid=meta.available===true&&meta.source_mode==='meta_api'&&meta.campaign===state.campaign;
 const series=valid&&Array.isArray(meta.daily_impressions)?meta.daily_impressions.filter(r=>/^\d{4}-\d{2}-\d{2}$/.test(r.date)&&Number.isFinite(r.impressions)&&r.impressions>=0):[];
 set('daily-caption',series.length?(state.scopeStale?'Meta · snapshot preservado':'Meta · desde o início da campanha'):'Série indisponível');
 if(series.length){
  const bottom=138,top=15,left=44,right=484,max=Math.max(2,...series.map(r=>r.impressions));
  const first=Date.parse(series[0].date),last=Date.parse(series[series.length-1].date);
  const points=series.map(r=>[last===first?(left+right)/2:left+(Date.parse(r.date)-first)*(right-left)/(last-first),bottom-r.impressions/max*(bottom-top)]);
  const line=points.map(p=>p.join(',')).join(' '), labels=series.map((r,i)=>i===0||i===series.length-1||i%Math.max(1,Math.ceil(series.length/5))===0?'<text x="'+points[i][0]+'" y="158" text-anchor="middle" fill="#ada59c" font-size="10">'+esc(r.date.slice(8,10)+'/'+r.date.slice(5,7))+'</text>':'').join('');
  setHTML('daily-chart','<svg viewBox="0 0 500 170" role="img" aria-label="Impressões diárias informadas pela Meta">'+[0,.5,1].map(f=>'<path d="M'+left+' '+(bottom-f*(bottom-top))+'H'+right+'" stroke="#393c35" stroke-dasharray="3 4"/><text x="35" y="'+(bottom-f*(bottom-top)+4)+'" fill="#ada59c" text-anchor="end" font-size="10">'+fmt(max*f)+'</text>').join('')+(series.length>1?'<polygon points="'+left+','+bottom+' '+line+' '+right+','+bottom+'" fill="#c67a53" opacity=".12"/>':'')+'<polyline points="'+line+'" fill="none" stroke="#c67a53" stroke-width="2.5"/>'+points.map((p,i)=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="3.6" fill="#c67a53"><title>'+esc(series[i].date)+': '+fmt(series[i].impressions)+'</title></circle>').join('')+labels+'</svg>');
 }else setHTML('daily-chart','<p class="footnote">A série diária ainda não está disponível para esta campanha. Nenhum valor foi estimado.</p>');
 const s=getSummary(),ready=Boolean(state.scopeData?.complete_aggregates),rows=valid?meta.rows||[]:[];
 const impressions=valid?rows.reduce((a,r)=>a+numeric(r.impressions),0):null,clicks=valid?rows.reduce((a,r)=>a+numeric(r.link_clicks),0):null;
 const lpv=valid&&Number.isFinite(meta.summary?.landing_page_views)?meta.summary.landing_page_views:null;
 const stages=[['Impressões',impressions],['Cliques no link',clicks],...([T04,T05_BR,T05_ES].includes(state.campaign)?[['Visualizações da landing (Meta LPV)',lpv]]:[]),['Chegadas à landing',ready?numeric(s.visits):null],['Visitas com clique no checkout',ready?numeric(s.checkout_click):null]];
 renderOutsideCampaign();
 renderCampaignVersionMonitor();
 setHTML('acquisition-funnel',stages.map(([label,v])=>'<div class="acq-row"><span>'+esc(label)+'</span><strong>'+(v===null?'—':fmt(v))+'</strong><div class="acq-track"><i style="width:'+(v!==null&&impressions>0?Math.min(100,v/impressions*100):0)+'%"></i></div></div>').join('')+'<div class="footnote">Compras atribuídas: consulte os eventos Hotmart vinculados. Notificações não equivalem automaticamente a transações únicas.</div>');
}

function renderCampaignVersionMonitor(){
 const el=$('campaign-version-monitor');if(!el)return;
 const d=state.scopeData;
 const valid=Boolean(scoped()&&d?.complete_aggregates&&d.campaign===state.campaign&&Number(d.window_days)===Number($('period').value)&&state.loadedKey===scopeRequestKey());
 if(!valid){el.innerHTML='<p class="footnote">Aguardando leitura válida da campanha selecionada.</p>';return;}
 const versions=Array.isArray(d.by_version)?d.by_version:[];
 if(!versions.length){el.innerHTML='<p class="footnote">Nenhuma versão registrada na janela consultada.</p>';return;}
 const table=versions.map(v=>{
   const old=String(v.landing_version||'').startsWith('mapa-r510');
   const compact=String(v.landing_version||'').startsWith('mapa-appfirst-');
   const label=compact?'Nova compacta · App First':old?'Landing longa anterior':versionName(v.landing_version);
   const pct=Number(v.visits)>0?((Number(v.checkout_click)||0)/Number(v.visits)*100).toFixed(1).replace('.',',')+'%':'—';
   return '<tr><td><strong>'+esc(label)+'</strong></td><td class="number">'+fmt(v.visits)+'</td><td class="number">'+fmt(v.scroll_25)+'</td><td class="number">'+fmt(v.checkout_click)+'</td><td class="number">'+pct+'</td></tr>';
 }).join('');
 el.innerHTML='<div class="table-scroll"><table class="data-table"><thead><tr><th>Versão</th><th>Chegadas</th><th>Scroll 25%</th><th>CTA</th><th>CTA/visitas</th></tr></thead><tbody>'+table+'</tbody></table></div>'+
 '<p class="footnote">Contagens apenas da campanha '+esc(names.campaign(state.campaign))+'. Eventos não são retroativos; as versões usam alturas diferentes. Isso não é uma coorte de visitantes da Hotmart. Atualização: '+esc(dateFormat(d.generated_at))+' BRT.</p>';
}

function renderAll(){
 renderScope();
 renderSystem();
 renderPulse();
 renderMeta();
 renderAcquisition();
 renderLanding();
 renderSources();
 renderVisits();
 renderCommerce();
 renderConversionRadar();
}
function clearWhileLoading(){
 renderScope();
 ['pulse-visits','pulse-engaged','pulse-checkout','pulse-scroll'].forEach(id=>set(id,'—'));
 set('pulse-read-state','Aguardando leitura');set('pulse-read-time','Última atualização: —');
 ['lp-visits','lp-engagement','lp-scroll','lp-checkout','ad-impressions','ad-clicks','ad-ctr','ad-spend','ad-cpc','ad-cpm','ad-reach','ad-frequency',
 'sales-window','sales-all','sales-webhooks'].forEach(id=>set(id,'—'));
 set('scope-state','Atualizando dados isolados...');
 set('connection','Consultando fontes…');$('connection').className='connection';set('analytics-timestamp','Analytics · aguardando consulta');set('last-update','Aguardando leitura');
 set('visit-count','— sessões');
 setHTML('campaign-table',tableEmpty(7,'Aguardando consulta da campanha selecionada.'));
 set('meta-timestamp','Meta · aguardando consulta');set('meta-notice','Aguardando consulta da campanha selecionada.');
 set('daily-caption','Aguardando Meta');setHTML('daily-chart','<p class="footnote">Aguardando série diária da Meta.</p>');setHTML('acquisition-funnel','');
 ['pulse-landing-availability','pulse-meta-availability','pulse-hotmart-availability'].forEach(id=>set(id,'Aguardando consulta'));
 setHTML('source-table',tableEmpty(6,'Aguardando consulta da campanha selecionada.'));
 setHTML('session-table',tableEmpty(7,'Aguardando consulta da campanha selecionada.'));
 setHTML('landing-funnel','');
 setHTML('diagnosis','');
 setHTML('traffic-quality','');
 setHTML('commercial-events','');set('scope-commercial-note','Aguardando consulta comercial.');$('system-alert').classList.add('hidden');
 setHTML('version-breakdown','');setHTML('event-breakdown','');
 clearConversionRadar();
}
// A single browser snapshot never crosses campaigns, dates or reporting windows.
const LAST_GOOD_KEY='mapa_intelligence_v32_last_good';
const scopeRequestKey=()=>JSON.stringify([state.campaign,state.since,$('period').value]);
function saveLocalSnapshot(key,overview,filtered){
 if(!filtered || filtered.scope!=='exact_campaign' || filtered.complete_aggregates!==true || filtered._freshness?.state==='stale')return;
 try{
  const doc=JSON.stringify({key,overview,filtered});
  if(doc.length<3500000)localStorage.setItem(LAST_GOOD_KEY,doc);
 }catch(_){}
}
function readLocalSnapshot(key){
 try{
  const item=JSON.parse(localStorage.getItem(LAST_GOOD_KEY)||'null');
  if(!item || item.key!==key || item.filtered?.scope!=='exact_campaign' || item.filtered?.complete_aggregates!==true)return null;
  if(item.filtered.campaign!==state.campaign || item.filtered.since?.slice(0,16)!==state.since)return null;
  return item;
 }catch(_){return null;}
}
function scheduleStaleRetry(){
 if(state.retryPending)return;
 state.retryPending=true;
 setTimeout(()=>{
  state.retryPending=false;
  if(document.visibilityState==='visible'&&!state.busy)load();
 },12000);
}
async function load(){
 if(state.busy)return;
 state.busy=true;
 $('refresh').disabled=true;
 const key=scopeRequestKey();
 if(state.loadedKey!==key){
  // Never leave a previous campaign's data visible while changing filters.
  state.data=null;state.scopeData=null;state.scopeStale=false;state.scopeAsOf=null;state.loadedKey=null;
  const saved=scoped()?readLocalSnapshot(key):null;
  if(saved){
   state.data=saved.overview;state.scopeData=saved.filtered;state.scopeStale=true;
   state.scopeAsOf=saved.filtered.generated_at;state.loadedKey=key;
   renderAll();
  }else clearWhileLoading();
 }else if(state.scopeData){
  set('connection','Atualizando · última leitura preservada');
  set('scope-state','Consultando · mantendo a última leitura de '+dateFormat(state.scopeAsOf));
 }
 try{
  const days=$('period').value;
  const requestJSON=async(url,label)=>{const res=await fetch(url,{cache:'no-store'});if(!res.ok)throw new Error(label+' HTTP '+res.status);return res.json();};
  const metaRequest=scoped()&&campaignAds[state.campaign]?requestJSON('/api/meta-live?campaign='+encodeURIComponent(state.campaign),'Meta').catch(()=>({available:false,source_mode:'meta_api',reason:'read_failed'})):Promise.resolve(null);
  const query=new URLSearchParams({campaign:state.campaign,since:campaignSinceISO(),days});
  const scopeRequest=scoped()?requestJSON('/api/campaign-scope?'+query.toString(),'Consulta da campanha'):Promise.resolve(null);
  const overviewRequest=requestJSON('/api/overview?days='+encodeURIComponent(days)+(scoped()?'&scope=campaign':''),'Resumo');
  const [overviewResult,metaResponse,scopeResponse]=await Promise.allSettled([overviewRequest,metaRequest,scopeRequest]);
  const metaResult=metaResponse.status==='fulfilled'?metaResponse.value:null;
  state.metaAuthorization=metaResult?.reason||null;
  const matchingMeta=metaResult?.available===true&&metaResult.source_mode==='meta_api'&&metaResult.campaign===state.campaign;
  const filtered=scopeResponse.status==='fulfilled'?scopeResponse.value:null;
  const overview=overviewResult.status==='fulfilled'?overviewResult.value:{errors:['Resumo indisponível']};
  const manual=state.manualMetaKey===key&&overview.meta?.available===true&&overview.meta.source_mode==='imported_local'&&overview.meta.report_start&&overview.meta.report_end;
  if(matchingMeta)overview.meta=metaResult;
  else if(scoped()&&!manual)overview.meta={available:false,source_mode:'meta_api',reason:state.metaAuthorization||'read_failed'};
  const scopeValid=!scoped()||(filtered?.scope==='exact_campaign'&&filtered.campaign===state.campaign&&filtered.since?.slice(0,16)===state.since&&Number(filtered.window_days)===Number(days)&&filtered.complete_aggregates===true);
  if(!scopeValid){
   if(state.loadedKey===key&&state.scopeData?.complete_aggregates===true&&state.data)throw new Error('Analytics isolado indisponível');
   state.data=overview;state.scopeData=null;state.scopeStale=false;state.scopeAsOf=null;state.loadedKey=null;
   clearWhileLoading();renderMeta();renderAcquisition();
   set('scope-state','Analytics indisponível · campanha preservada');
   set('pulse-read-state','Sem leitura validada de Analytics');
   set('pulse-landing-availability','Indisponível');set('pulse-meta-availability',matchingMeta?'Meta API · dados disponíveis':'Indisponível');set('pulse-hotmart-availability','Sem consulta validada');
   const alert=$('system-alert');alert.classList.remove('hidden');alert.textContent='Analytics/Hotmart sem leitura validada. '+(matchingMeta?'Os indicadores da Meta permanecem disponíveis para a campanha selecionada.':'A Meta também está indisponível. Nenhum valor foi estimado.');
   $('connection').className='connection error';set('connection','Leitura parcial · verifique as fontes');set('last-update','Analytics indisponível');
   scheduleStaleRetry();return;
  }
  if(overviewResult.status==='rejected'&&!scoped())throw new Error('Resumo indisponível');
  state.data=overview;state.scopeData=filtered;
  state.scopeStale=Boolean(filtered?._freshness?.state==='stale');
  state.scopeAsOf=filtered?.generated_at || overview.generated_at;
  state.loadedKey=key;
  if(scoped())saveLocalSnapshot(key,overview,filtered);
  populateCampaignSelect();
  renderAll();
  if(state.scopeStale || filtered?._freshness?.refreshing) scheduleStaleRetry();
 }catch(error){
  // A stale snapshot is never presented as live data and only if the exact filter matches.
  if(state.loadedKey===key && state.scopeData?.complete_aggregates===true && state.data){
   state.scopeStale=true;
   renderAll();
   const alert=$('system-alert'); alert.classList.remove('hidden');
   alert.textContent='ATENÇÃO: consulta indisponível ('+String(error.message||error)+'). Exibindo somente a última leitura validada em '+dateFormat(state.scopeAsOf)+' (BRT). Não são dados ao vivo.';
   scheduleStaleRetry();
  }else{
   state.scopeData=null;state.data=null;state.loadedKey=null;
   clearWhileLoading();
   set('scope-state','INDISPONÍVEL · nenhum dado histórico substitui esta campanha');
   const alert=$('system-alert'); alert.classList.remove('hidden');
   alert.textContent='Não há leitura válida para estes filtros: '+String(error.message||error)+'. O histórico não foi apagado; verifique a conexão privada.';
   $('connection').textContent='Leitura indisponível';
   $('connection').className='connection error';
  }
 }finally{
  state.busy=false;$('refresh').disabled=false;
 }
}
function showJourney(id){
 const row=getRows().find(x=>x.visit_id===id);
 if(!row) return;
 const items=getEvents().filter(x=>x.visit_id===id).sort((a,b)=>new Date(a.happened_at)-new Date(b.happened_at));
 set('drawer-title','Visita '+shortId(id));
 const device=findDevice(id);
 setHTML('drawer-summary','<strong>'+esc(names.ad(row.creative))+'</strong>'+
  '<div>Canal: '+esc(channel(row.channel))+'</div>'+
  '<div>Chegada: '+esc(dateFormat(row.started_at))+' (BRT)</div>'+
  '<div>Dispositivo: '+esc(device)+' · Tempo visível: '+duration(row.max_active_ms)+' · Tempo decorrido: '+duration(row.elapsed_ms)+'</div>'+
  '<div>Scroll máximo: '+fmt(row.max_scroll)+'% · Checkout clicado: '+(Number(row.checkout_click)?'sim':'não')+'</div>'+
  '<div>Campanha: <span class="source-micro">'+esc(row.campaign||'não identificada')+'</span></div>');
 const first=items[0]?new Date(items[0].happened_at).getTime():0;
 setHTML('drawer-timeline',items.length?items.map(item=>{
  const delta=first?Math.max(0,Math.round((new Date(item.happened_at).getTime()-first)/1000)):0;
  return '<div class="timeline-item"><strong>+'+delta+'s · '+esc(eventLabels[item.event]||item.event)+
   (item.slot?' · '+esc(sectionNames[item.slot]||item.slot):'')+'</strong><small>Tempo visível: '+duration(item.active_ms)+' · Scroll: '+fmt(item.scroll_percent)+'%</small></div>';
 }).join(''):'<p>Nenhum evento detalhado recebido.</p>');
 $('drawer-backdrop').hidden=false;
 $('drawer').classList.add('open');
 $('drawer').setAttribute('aria-hidden','false');
 $('drawer-close').focus();
}
function closeJourney(){
 $('drawer').classList.remove('open');
 $('drawer').setAttribute('aria-hidden','true');
 $('drawer-backdrop').hidden=true;
}
function downloadVisits(){
 const rows=getRows().filter(row=>[row.visit_id,row.channel,row.campaign,row.creative,
 names.campaign(row.campaign),names.ad(row.creative)].join(' ').toLowerCase().includes(state.query.trim().toLowerCase()));
 const csvRows=[['Horário BRT','ID de visita','Canal','Campanha','Criativo','Tempo visível ms','Tempo decorrido ms','Scroll %','Checkout clicado','Saída observada']];
 for(const row of rows)csvRows.push([dateFormat(row.started_at),row.visit_id,row.channel,names.campaign(row.campaign),names.ad(row.creative),row.max_active_ms,row.elapsed_ms,row.max_scroll,row.checkout_click,row.exit_seen]);
 const csv='\ufeff'+csvRows.map(cols=>cols.map(value=>'"'+String(value??'').replaceAll('"','""')+'"').join(';')).join('\r\n');
 const blob=new Blob([csv],{type:'text/csv;charset=utf-8'});
 const url=URL.createObjectURL(blob),link=document.createElement('a');
 link.href=url;link.download='MAPA-visitas-'+new Date().toISOString().slice(0,10)+'.csv';
 document.body.append(link);link.click();link.remove();URL.revokeObjectURL(url);
}
async function importMeta(file){
 const upload=$('upload-status');
 if(!file) return;
 if(state.busy){upload.textContent='Aguarde a leitura atual antes de importar.';$('meta-file').value='';return;}
 if(!file.name.toLowerCase().endsWith('.xlsx')) {upload.textContent='Escolha um arquivo .xlsx';return;}
 if(file.size>8*1024*1024){upload.textContent='Limite de 8 MB';return;}
 upload.textContent='Importando...';
 try{
  const res=await fetch('/api/import-meta',{method:'POST',body:await file.arrayBuffer(),headers:{'Content-Type':'application/octet-stream'}});
  if(!res.ok)throw new Error('O arquivo não tem o formato esperado de exportação da Meta.');
  state.manualMetaKey=scopeRequestKey();
  upload.textContent='Importado. A Meta API continua prioritária; o arquivo só é usado como alternativa identificada para este recorte.';
  await load();
 }catch(error){upload.textContent=String(error.message||error);}
 finally{$('meta-file').value='';}
}
document.querySelectorAll('[data-group]').forEach(button=>button.addEventListener('click',()=>{
 state.group=button.dataset.group;
 document.querySelectorAll('[data-group]').forEach(other=>other.classList.toggle('selected',other===button));
 renderMeta();
}));
$('campaign-scope').addEventListener('change',event=>{
 if(state.busy){event.target.value=state.campaign;return;}
 state.campaign=event.target.value;
 rememberCampaign(state.campaign);
 state.since=campaignStart(state.campaign);
 if(state.campaign===T03){$('period').value='7';state.requestedPeriod='7';}else if(state.campaign===T04){$('period').value='3';state.requestedPeriod='3';}
 state.query='';$('visit-search').value='';
 $('scope-since').value=state.since;
 load();
});
$('scope-since').addEventListener('change',event=>{
 if(state.busy){event.target.value=state.since;return;}
 const value=event.target.value;
 if(!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(value))return;
 state.since=value;
 // Custom scope is deliberate for this page session only; no stale filter persistence.
 load();
});
$('scope-reset').addEventListener('click',()=>{if(state.busy)return;state.since=campaignStart(state.campaign);$('scope-since').value=state.since;$('period').value=state.campaign===T03?'7':'3';state.requestedPeriod=$('period').value;load();});
$('refresh').addEventListener('click',load);
$('period').addEventListener('change',event=>{
 if(state.busy){event.target.value=state.requestedPeriod||'3';return;}
 state.requestedPeriod=event.target.value;
 load();
});
$('meta-file').addEventListener('change',event=>importMeta(event.target.files?.[0]));
$('visit-search').addEventListener('input',event=>{state.query=event.target.value;renderVisits();});
$('session-table').addEventListener('click',event=>{
 const button=event.target.closest('[data-journey]');
 if(button)showJourney(button.dataset.journey);
});
$('drawer-close').addEventListener('click',closeJourney);
$('drawer-backdrop').addEventListener('click',closeJourney);
document.addEventListener('keydown',event=>{if(event.key==='Escape')closeJourney();});
$('export-visits').addEventListener('click',downloadVisits);
// Module routing is managed by workspace.js; data and filter state stay in this module.
window.intelligenceScopeContext=()=>{
 const meta=state.data?.meta;
 const valid=Boolean(meta?.available&&state.campaign===meta.campaign);
 const scope=state.scopeData;
 const scopedValid=Boolean(scope?.complete_aggregates&&scope.campaign===state.campaign&&state.loadedKey===scopeRequestKey());
 const pick=(obj,keys)=>Object.fromEntries(keys.filter(k=>typeof obj?.[k]==='number'&&Number.isFinite(obj[k])).map(k=>[k,obj[k]]));
 return {product_key:"mapa",campaign:state.campaign,analytics_since:state.since,analytics_days:$("period").value,
   meta:valid?{source:meta.source_mode,state:state.scopeStale?"snapshot_preserved":"reported",period:meta.range_text,observed_at:meta.source_modified_at,metrics:pick(meta.summary,["impressions","link_clicks","spend","landing_page_views"]),reach:meta.campaign_reach??null,daily_impressions:Array.isArray(meta.daily_impressions)?meta.daily_impressions.map(r=>({date:r.date,impressions:r.impressions})):null}:null,
   analytics:scopedValid?{state:state.scopeStale?"stale":"verified",observed_at:scope.generated_at,metrics:pick(scope.summary,["visits","engaged_10","engaged_30","scroll_25","scroll_50","scroll_75","scroll_90","scroll_100","checkout_click","app_interest_click"]),
     conversion_radar:scope.conversion_radar?.schema_version===1?{
      counts:pick(scope.conversion_radar.counts,RADAR_NUMERIC_FIELDS),
      approved_notifications:scope.conversion_radar.hotmart?.approved_notifications??null,
      approved_unique_purchases:null,warning:"Notificações Hotmart não são vendas únicas; cliques não comprovam intenção."
     }:null}:null};
};
const requestedDays=new URLSearchParams(location.search).get('days');
if(['1','3','7','14'].includes(requestedDays))$('period').value=requestedDays;
state.requestedPeriod=$('period').value;
// Restore only the selected campaign; campaign dates and metrics are always recalculated.
state.campaign=preferredCampaign();
state.since=campaignStart(state.campaign);
$('scope-since').value=state.since;
$('campaign-scope').value=state.campaign;
if(!requestedDays){
 const days=state.campaign===T03?'7':'3';
 $('period').value=days;
 state.requestedPeriod=days;
}
load();
setInterval(()=>{if(document.visibilityState==='visible')load();},60000);
document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')load();});
})();
