import http from 'node:http';
import { readFileSync } from 'node:fs';
import { timingSafeEqual, createHash } from 'node:crypto';
import pg from 'pg';

const { Pool } = pg;
const RETENTION_DAYS = Math.max(1, Math.min(30, Number(process.env.RETENTION_DAYS || 14)));
const ID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const BASE_EVENTS = Object.freeze(['offer_click','cta_click','page_view','engaged_10','engaged_30','scroll_25','scroll_50','scroll_75','scroll_90','section_view','checkout_click','page_exit','app_interest_click','scroll_100','theme_view','scroll_start','scroll_5','scroll_10']);
export const PRODUCTS=Object.freeze([
 Object.freeze({portfolioId:'1626300369207995',productKey:'mapa',hotmartProductId:9097865,prefix:'MAPA_ANALYTICS',db:'mapa_analytics',role:'mapa_analytics_app',ingestHeader:'x-mapa-collector-key',legacyName:'mapa-analytics'}),
 Object.freeze({portfolioId:'350666871461151',productKey:'trade-em-numeros',hotmartProductId:4083679,prefix:'TRADE_ANALYTICS',db:'trade_analytics',role:'trade_analytics_app',ingestHeader:'x-trade-collector-key',legacyName:'trade-analytics'})
]);
export function resolveRoute(path){
 const legacy=['/healthz','/ingest','/report','/hotmart'];
 if(legacy.includes(path))return {product:PRODUCTS[0],path,legacy:true};
 const m=/^\/v1\/portfolios\/(\d+)\/products\/([a-z0-9-]+)\/(healthz|ingest|report|hotmart)$/.exec(path);
 if(!m)return null;
 const product=PRODUCTS.find(p=>p.portfolioId===m[1]&&p.productKey===m[2]);
 return product?{product,path:'/'+m[3],legacy:false}:null;
}
function secret(name,env,optional=false){
 const file=env[name+'_FILE'];
 if(file)return readFileSync(file,'utf8').trim();
 if(optional)return '';
 if(env.NODE_ENV!=='production')return env[name]||'';
 throw new Error('Required secret file missing: '+name+'_FILE');
}
export function makeConfig(product,env=process.env){
 const prefix=product.prefix;
 const config={...product,
  events:new Set([...BASE_EVENTS,...(product.productKey==='trade-em-numeros'?['scroll_30','scroll_40','offer_click','cta_click']:[])]),
  arrivalLog:env.TRADE_ANALYTICS_ARRIVAL_LOG||'/var/log/trade-analytics/trade_arrivals.log',
  dbPassword:secret(prefix+'_DB_PASSWORD',env),ingestKey:secret(prefix+'_INGEST_KEY',env),reportKey:secret(prefix+'_REPORT_KEY',env),
  hotmartToken:secret(prefix+'_HOTTOK',env,true),
  host:env[prefix+'_DB_HOST']||'products-db',port:Number(env[prefix+'_DB_PORT']||5432)
 };
 if(!config.dbPassword||!config.ingestKey||!config.reportKey)throw new Error('Missing analytics secrets for '+product.productKey);
 if((env[prefix+'_DB_NAME']||product.db)!==product.db||(env[prefix+'_DB_USER']||product.role)!==product.role)throw new Error('Cross-product DB override rejected');
 return config;
}
function tokenOK(got,expected) {
  if (typeof got !== 'string') return false;
  const a=Buffer.from(got), b=Buffer.from(expected);
  return a.length === b.length && timingSafeEqual(a,b);
}
function clean(value,max=100) {
  return typeof value === 'string' ? value.replace(/[^\w\p{L} .:@/-]/gu,'').slice(0,max) : '';
}
function validEvent(v,config) {
  if (!v || typeof v !== 'object' || Array.isArray(v)) return null;
  if (!ID_RE.test(v.visit_id) || !config.events.has(v.event)) return null;
  if (config.productKey==='trade-em-numeros' && v.creative && !/^[0-9]{10,24}$/.test(v.creative)) return null;
  // The event is an untrusted attribution claim. The dashboard only attributes
  // it after matching the account-scoped catalog, campaign aliases and ad IDs.

  const scroll=Number(v.scroll_percent), active=Number(v.active_ms);
  return [
    v.visit_id.toLowerCase(),v.event,clean(v.channel,40),clean(v.campaign,100),
    clean(v.creative,100),clean(v.slot,60),
    ['mobile','desktop','tablet'].includes(v.device)?v.device:'other',
    Number.isFinite(scroll)?Math.max(0,Math.min(100,Math.floor(scroll))):0,
    Number.isFinite(active)?Math.max(0,Math.min(900000,Math.floor(active))):0,
    clean(v.landing_version,35),
    config.productKey==='mapa' && String(v.landing_version||'').startsWith('mapa-latam-') ? 'LATAM' : 'BR'
  ];
}
function send(res,status,body='',type='text/plain; charset=utf-8') {
  res.writeHead(status,{'Content-Type':type,'Cache-Control':'no-store',
    'X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer'});
  res.end(body);
}
async function readJSON(req,maxBytes=2400) {
  return new Promise((resolve,reject)=>{
    let raw='',bytes=0,tooLarge=false;
    req.setEncoding('utf8');
    req.on('data',c=>{
      bytes+=Buffer.byteLength(c);
      if(bytes>maxBytes) {tooLarge=true;return;}
      if(!tooLarge) raw+=c;
    });
    req.on('end',()=>{
      if(tooLarge) return reject(new Error('Too large'));
      try {resolve(JSON.parse(raw));} catch {reject(new Error('Bad JSON'));}
    });
    req.on('error',reject);
  });
}
export function createCollector(config,pool=new Pool({host:config.host,port:config.port,database:config.db,user:config.role,password:config.dbPassword,max:4,connectionTimeoutMillis:3000,idleTimeoutMillis:10000})){
 const {ingestKey,reportKey,hotmartToken}=config;
 pool.on?.('error',err=>console.error('Analytics pool error',config.productKey,err.code||err.message));
async function syncArrivals() {
  let raw;
  try { raw=readFileSync(config.arrivalLog,'utf8'); }
  catch(e) { if(e.code==='ENOENT')return; throw e; }
  const counts=new Map();
  const cutoff=Date.now()-14*86400000;
  for(const line of raw.split('\n')){
    const parts=line.trim().split('|');
    const [ts,status]=parts;
    // Existing two-column log rows are from the original ADS202-only filter.
    const campaign=parts.length===2?'ads202':parts[2];
    const adId=parts.length===2?'120252891242410548':parts[3];
    if(!/^[A-Za-z0-9_.-]{1,100}$/.test(campaign||'')||!(/^[0-9]{10,24}$/.test(adId||'')))continue;
    const ms=Date.parse(ts);
    if(status!=='200'||!Number.isFinite(ms)||ms<cutoff)continue;
    const hour=new Date(Math.floor(ms/3600000)*3600000).toISOString();
    const key=JSON.stringify([hour,campaign,adId]);
    counts.set(key,(counts.get(key)||0)+1);
  }
  for(const [key,n] of counts){
    const [hour,campaign,adId]=JSON.parse(key);
    await pool.query("INSERT INTO analytics_arrival_hourly(hour,campaign,ad_id,source,requests) VALUES ($1,$2,$3,'server_live',$4) ON CONFLICT(hour,campaign,ad_id,source) DO UPDATE SET requests=GREATEST(analytics_arrival_hourly.requests,EXCLUDED.requests)",[hour,campaign,adId,n]);
  }
}
const createSQL = [
  'CREATE TABLE IF NOT EXISTS analytics_events (',
  'id BIGSERIAL PRIMARY KEY, happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),',
  'visit_id UUID NOT NULL, event TEXT NOT NULL,',
  "channel VARCHAR(40) NOT NULL DEFAULT '', campaign VARCHAR(100) NOT NULL DEFAULT '',",
  "creative VARCHAR(100) NOT NULL DEFAULT '', slot VARCHAR(60) NOT NULL DEFAULT '',",
  "device VARCHAR(12) NOT NULL DEFAULT 'other', scroll_percent SMALLINT NOT NULL DEFAULT 0,",
  "active_ms INTEGER NOT NULL DEFAULT 0, landing_version VARCHAR(35) NOT NULL DEFAULT '', market VARCHAR(8) NOT NULL DEFAULT 'BR')"
].join(' ');
async function init() {
  await pool.query(createSQL);
  await pool.query("ALTER TABLE analytics_events ADD COLUMN IF NOT EXISTS market VARCHAR(8) NOT NULL DEFAULT 'BR'");
  await pool.query('CREATE INDEX IF NOT EXISTS analytics_events_market_time_idx ON analytics_events(market,happened_at)');
  if(config.productKey==='trade-em-numeros')await pool.query("CREATE TABLE IF NOT EXISTS analytics_arrival_hourly (hour TIMESTAMPTZ NOT NULL, campaign TEXT NOT NULL, ad_id TEXT NOT NULL, source TEXT NOT NULL, requests INTEGER NOT NULL CHECK(requests>=0), PRIMARY KEY(hour,campaign,ad_id,source))");
  await pool.query('CREATE INDEX IF NOT EXISTS analytics_events_time_idx ON analytics_events (happened_at)');
  await pool.query('CREATE INDEX IF NOT EXISTS analytics_events_visit_idx ON analytics_events (visit_id,happened_at)');
  await pool.query("CREATE TABLE IF NOT EXISTS analytics_hotmart_events (event_id VARCHAR(100) PRIMARY KEY, event_type VARCHAR(45) NOT NULL, product_id BIGINT NOT NULL, xcod VARCHAR(35) NOT NULL DEFAULT '', transaction_hash CHAR(64), occurred_at TIMESTAMPTZ NOT NULL, received_at TIMESTAMPTZ NOT NULL DEFAULT NOW())");
  await pool.query('CREATE INDEX IF NOT EXISTS analytics_hotmart_time_idx ON analytics_hotmart_events (occurred_at)');
}
async function cleanup() {
  if(config.productKey==='trade-em-numeros')await pool.query("DELETE FROM analytics_arrival_hourly WHERE hour < NOW() - interval '14 days'");
  await pool.query("DELETE FROM analytics_events WHERE happened_at < NOW() - ($1::int * interval '1 day')",[RETENTION_DAYS]);
  await pool.query("DELETE FROM analytics_hotmart_events WHERE received_at < NOW() - interval '90 days'");
}
const perVisit = [
  'SELECT visit_id,',
  "MAX(CASE WHEN event='page_view' THEN 1 ELSE 0 END) AS arrived,",
  "MAX(CASE WHEN event='engaged_10' THEN 1 ELSE 0 END) AS engaged_10,",
  "MAX(CASE WHEN event='engaged_30' THEN 1 ELSE 0 END) AS engaged_30,",
  "MAX(CASE WHEN event='scroll_start' THEN 1 ELSE 0 END) AS scroll_start,",
  "MAX(CASE WHEN event='scroll_5' THEN 1 ELSE 0 END) AS scroll_5,",
  "MAX(CASE WHEN event='scroll_10' THEN 1 ELSE 0 END) AS scroll_10,",
  "MAX(CASE WHEN event='scroll_25' THEN 1 ELSE 0 END) AS scroll_25,",
  "MAX(CASE WHEN event='scroll_50' THEN 1 ELSE 0 END) AS scroll_50,",
  "MAX(CASE WHEN event='scroll_75' THEN 1 ELSE 0 END) AS scroll_75,",
  "MAX(CASE WHEN event='scroll_90' THEN 1 ELSE 0 END) AS scroll_90,",
  "MAX(CASE WHEN event='checkout_click' THEN 1 ELSE 0 END) AS checkout_click,",
  "MAX(CASE WHEN event='app_interest_click' THEN 1 ELSE 0 END) AS app_interest_click,",
  "MAX(CASE WHEN event='scroll_100' THEN 1 ELSE 0 END) AS scroll_100,",
  "MAX(CASE WHEN event='page_exit' THEN 1 ELSE 0 END) AS exit_seen,",
  "MAX(CASE WHEN event='page_exit' THEN active_ms ELSE NULL END) AS exit_active_ms,",
  'MAX(scroll_percent) AS max_scroll, MAX(active_ms) AS max_active_ms,',
  'MAX(channel) AS channel, MAX(campaign) AS campaign, MAX(creative) AS creative, MAX(landing_version) AS landing_version,',
  "MAX(CASE WHEN event='page_exit' THEN happened_at END) AS exited_at,",
  'MIN(happened_at) AS started_at',
  'FROM analytics_events',
  "WHERE happened_at >= NOW() - ($1::int * interval '1 day') AND market=$2",
  'GROUP BY visit_id'
].join(' ');
async function report(days,market='BR') {
  const cte = 'WITH visits AS (' + perVisit + ')';
  const sumSQL = [
    cte,'SELECT',
    'COALESCE(SUM(arrived),0)::int AS visits,',
    'COALESCE(SUM(engaged_10),0)::int AS engaged_10,',
    'COALESCE(SUM(engaged_30),0)::int AS engaged_30,',
    'COALESCE(SUM(scroll_start),0)::int AS scroll_start,',
    'COALESCE(SUM(scroll_5),0)::int AS scroll_5,',
    'COALESCE(SUM(scroll_10),0)::int AS scroll_10,',
    'COALESCE(SUM(scroll_25),0)::int AS scroll_25,',
    'COALESCE(SUM(scroll_50),0)::int AS scroll_50,',
    'COALESCE(SUM(scroll_75),0)::int AS scroll_75,',
    'COALESCE(SUM(scroll_90),0)::int AS scroll_90,',
    'COALESCE(SUM(checkout_click),0)::int AS checkout_click,',
    'COALESCE(SUM(app_interest_click),0)::int AS app_interest_click,',
    'COALESCE(SUM(scroll_100),0)::int AS scroll_100,',
    'COALESCE(SUM(exit_seen),0)::int AS exit_seen,',
    "COALESCE(SUM(CASE WHEN exit_seen=1 AND exit_active_ms<5000 AND (exited_at - started_at) < interval '5 seconds' AND max_scroll<25 AND checkout_click=0 THEN 1 ELSE 0 END),0)::int AS quick_exit_observed",
    'FROM visits WHERE arrived=1'
  ].join(' ');
  const bySourceSQL = [
    cte, "SELECT COALESCE(NULLIF(channel,''),'direct_or_unknown') AS channel,",
    "COALESCE(NULLIF(campaign,''),'unattributed') AS campaign,",
    "COALESCE(NULLIF(creative,''),'unattributed') AS creative,",
    'COUNT(*)::int AS visits, SUM(checkout_click)::int AS checkout_click, SUM(scroll_50)::int AS scroll_50',
    'FROM visits WHERE arrived=1 GROUP BY 1,2,3 ORDER BY visits DESC LIMIT 40'
  ].join(' ');
  const byDaySQL = [
    cte, "SELECT TO_CHAR(started_at AT TIME ZONE 'America/Sao_Paulo','YYYY-MM-DD') AS day,",
    'COUNT(*)::int AS visits, SUM(checkout_click)::int AS checkout_click',
    'FROM visits WHERE arrived=1 GROUP BY day ORDER BY day DESC'
  ].join(' ');
  const bySectionSQL = "SELECT slot,COUNT(DISTINCT visit_id)::int AS visits FROM analytics_events WHERE event='section_view' AND slot<>'' AND happened_at >= NOW() - ($1::int * interval '1 day') AND market=$2 GROUP BY slot ORDER BY visits DESC LIMIT 30";
  const byCTASQL = "SELECT slot,COUNT(DISTINCT visit_id)::int AS visits FROM analytics_events WHERE event='checkout_click' AND happened_at >= NOW() - ($1::int * interval '1 day') AND market=$2 GROUP BY slot ORDER BY visits DESC LIMIT 20";
  const recentSQL = [
    cte, 'SELECT visit_id::text AS visit_id, started_at, channel, campaign, creative, landing_version, app_interest_click, scroll_100,',
    'max_scroll, max_active_ms, checkout_click, exit_seen, engaged_10, engaged_30,',
    "EXTRACT(EPOCH FROM (COALESCE(exited_at, started_at) - started_at))*1000 AS elapsed_ms,",
    'scroll_25, scroll_50, scroll_75, scroll_90,',
    "CASE WHEN exit_seen=1 AND exit_active_ms<5000 AND (exited_at - started_at) < interval '5 seconds' AND max_scroll<25 AND checkout_click=0 THEN 1 ELSE 0 END AS quick_exit",
    'FROM visits WHERE arrived=1 ORDER BY started_at DESC LIMIT 100'
  ].join(' ');
  const [summary,sources,daysResult,sections,ctas,recent] = await Promise.all([
    pool.query(sumSQL,[days,market]),pool.query(bySourceSQL,[days,market]),pool.query(byDaySQL,[days,market]),
    pool.query(bySectionSQL,[days,market]),pool.query(byCTASQL,[days,market]),pool.query(recentSQL,[days,market])
  ]);
  const ids=recent.rows.map(r=>r.visit_id);
  const timeline=ids.length ? await pool.query(
    'SELECT visit_id::text AS visit_id, happened_at, event, slot, scroll_percent, active_ms, device, landing_version FROM analytics_events WHERE visit_id=ANY($1::uuid[]) ORDER BY happened_at ASC,id ASC LIMIT 1600',
    [ids]
  ) : {rows:[]};
  const hotmart=await pool.query(
    "SELECT event_type, COALESCE(NULLIF(xcod,''),'unattributed') AS origin_code, COUNT(*)::int AS events FROM analytics_hotmart_events WHERE occurred_at >= NOW() - ($1::int * interval '1 day') AND product_id=ANY($2::bigint[]) GROUP BY 1,2 ORDER BY events DESC LIMIT 40",
    [days,market==='LATAM'?[9205660]:(config.productKey==='trade-em-numeros'?[4083679,9217099,9217282]:[config.hotmartProductId])]
  );
  return {
    generated_at:new Date().toISOString(),window_days:days,retention_days:RETENTION_DAYS,market,product_id:market==='LATAM'?9205660:config.hotmartProductId,
    summary:summary.rows[0],by_source:sources.rows,by_day:daysResult.rows,
    by_section:sections.rows,by_cta:ctas.rows,
    recent_visits:recent.rows,visit_events:timeline.rows,
    hotmart_analytics_events:hotmart.rows,
    note:'Visits count page loads, not unique people. Quick exits are only observed closures. Checkout clicks are not payments. No IP, email, or cross-session ID stored.'
  };
}
async function handle(req,res,u){
  try {
    if(u.pathname === '/healthz' && req.method === 'GET') {
      await pool.query('SELECT 1');
      return send(res,200,JSON.stringify({ok:true,service:config.legacyName,version:'0.1.0'}),'application/json');
    }
    if(u.pathname === '/ingest' && req.method === 'POST') {
      if(!tokenOK(req.headers[config.ingestHeader],ingestKey)) return send(res,403,'Forbidden');
      if(!String(req.headers['content-type']||'').startsWith('application/json')) return send(res,415,'JSON required');
      let raw;
      try {raw=await readJSON(req);} catch {return send(res,400,'Invalid JSON');}
      const e=validEvent(raw,config);
      if(!e) return send(res,400,'Invalid event');
      await pool.query('INSERT INTO analytics_events (visit_id,event,channel,campaign,creative,slot,device,scroll_percent,active_ms,landing_version,market) VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11)',e);
      return send(res,204);
    }
    if(u.pathname === '/hotmart' && req.method === 'POST') {
      if(!hotmartToken) return send(res,503,'Hotmart integration unavailable');
      if(!tokenOK(req.headers['x-hotmart-hottok'],hotmartToken))return send(res,401,'Unauthorized');
      if(!String(req.headers['content-type']||'').startsWith('application/json'))return send(res,415,'JSON required');
      let payload;
      try{payload=await readJSON(req,131072);}catch{return send(res,400,'Invalid JSON');}
      const allowed=new Set(['PURCHASE_APPROVED','PURCHASE_COMPLETE','PURCHASE_CANCELED',
        'PURCHASE_BILLET_PRINTED','PURCHASE_PROTEST','PURCHASE_REFUNDED',
        'PURCHASE_CHARGEBACK','PURCHASE_EXPIRED','PURCHASE_DELAYED',
        'PURCHASE_OUT_OF_SHOPPING_CART']);
      const event=String(payload?.event||'');
      const productId=Number(payload?.data?.product?.id);
      if(!([config.hotmartProductId,...(config.productKey==='mapa'?[9205660]:[]),...(config.productKey==='trade-em-numeros'?[9217099,9217282]:[])].includes(productId)) || !allowed.has(event))return send(res,200,'{"ignored":true}','application/json');
      const eid=String(payload?.id||'');
      if(!/^[a-zA-Z0-9-]{12,100}$/.test(eid))return send(res,422,'Invalid event ID');
      const millis=Number(payload?.creation_date);
      const occurredAt=Number.isFinite(millis)&&millis>946684800000&&millis<4102444800000
        ? new Date(millis):new Date();
      const origin=payload?.data?.purchase?.origin;
      const xcod=clean(origin?.xcod,35).replace(/[^a-zA-Z0-9]/g,'');
      const transaction=String(payload?.data?.purchase?.transaction||'');
      const transactionHash=transaction?createHash('sha256').update(transaction).digest('hex'):null;
      await pool.query(
        'INSERT INTO analytics_hotmart_events (event_id,event_type,product_id,xcod,transaction_hash,occurred_at) VALUES ($1,$2,$3,$4,$5,$6) ON CONFLICT(event_id) DO NOTHING',
        [eid,event,productId,xcod,transactionHash,occurredAt]
      );
      return send(res,200,'{"ok":true}','application/json');
    }
    if(u.pathname === '/report' && req.method === 'GET') {
      const got=String(req.headers.authorization||'').replace(/^Bearer /,'');
      if(!tokenOK(got,reportKey)) return send(res,403,'Forbidden');
      const days=Math.max(1,Math.min(14,Number(u.searchParams.get('days'))||3));
      const market=config.productKey==='mapa'&&u.searchParams.get('market')==='LATAM'?'LATAM':'BR';
      return send(res,200,JSON.stringify(await report(Math.floor(days),market)),'application/json');
    }
    return send(res,404,'Not found');
  } catch(e) {
    console.error('Analytics request failure:',e.code||e.message);
    return send(res,503,'Unavailable');
  }
}
return {handle,init,cleanup,syncArrivals:config.productKey==='trade-em-numeros'?syncArrivals:async()=>{},close:()=>pool.end()};
}
export function createServer(collectors){
 return http.createServer(async(req,res)=>{
  const u=new URL(req.url||'/','http://localhost');
  const scope=resolveRoute(u.pathname);
  if(!scope)return send(res,404,'Not found');
  const collector=collectors.get(scope.product.productKey);
  if(!collector)return send(res,503,'Product unavailable');
  u.pathname=scope.path;
  return collector.handle(req,res,u);
 });
}
export async function start(env=process.env){
 const collectors=new Map();
 const timers=[];
 for(const product of PRODUCTS){
  if(product.productKey!=='mapa'&&env[product.prefix+'_ENABLED']!=='1')continue;
  let collector;
  try{
   collector=createCollector(makeConfig(product,env));
   await collector.init();
   await collector.cleanup();
   await collector.syncArrivals();
   collectors.set(product.productKey,collector);
   timers.push(setInterval(()=>collector.cleanup().catch(e=>console.error('Cleanup error',product.productKey,e.code||e.message)),6*3600*1000).unref());
   if(product.productKey==='trade-em-numeros')timers.push(setInterval(()=>collector.syncArrivals().catch(e=>console.error('Arrival sync failed',e.code||e.message)),30000).unref());
  }catch(e){
   if(collector)await collector.close().catch(()=>{});
   if(product.productKey==='mapa')throw e;
   console.error('Product unavailable',product.productKey,e.code||e.message);
  }
 }
 const server=createServer(collectors);
 const port=Number(env.PORT||3000),host=env.HOST||'0.0.0.0';
 server.listen(port,host,()=>console.log('Analytics Central listening',port,'products',Array.from(collectors.keys()).join(',')));
 return {server,collectors,timers};
}
