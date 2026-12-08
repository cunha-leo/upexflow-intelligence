import assert from 'node:assert/strict';
import {once} from 'node:events';
import {PRODUCTS,resolveRoute,makeConfig,createCollector,createServer} from './server.mjs';
const [mapa,trade]=PRODUCTS;
const prefix=p=>'/v1/portfolios/'+p.portfolioId+'/products/'+p.productKey;
assert.equal(resolveRoute('/ingest').product,mapa);
assert.equal(resolveRoute(prefix(trade)+'/ingest').product,trade);
assert.equal(resolveRoute('/v1/portfolios/'+mapa.portfolioId+'/products/'+trade.productKey+'/ingest'),null);
const fake=(product)=>{
 const calls=[];
 const pool={query:async(sql,params)=>{calls.push({sql,params});return {rows:[]};},on(){},end:async()=>{}};
 const p=product.prefix;
 const env={[p+'_DB_PASSWORD']:'fixture-db',[p+'_INGEST_KEY']:product.productKey+'-ingest',[p+'_REPORT_KEY']:product.productKey+'-report'};
 const config=makeConfig(product,env);
 config.hotmartToken=product.productKey+'-hotmart';
 return {collector:createCollector(config,pool),calls,config,env};
};
const m=fake(mapa),t=fake(trade);
assert.throws(()=>makeConfig(trade,{...t.env,TRADE_ANALYTICS_DB_NAME:'mapa_analytics'}));
assert.throws(()=>makeConfig(trade,{...t.env,TRADE_ANALYTICS_DB_USER:'mapa_analytics_app'}));
const collectors=new Map([['mapa',m.collector],['trade-em-numeros',t.collector]]);
const server=createServer(collectors);
server.listen(0,'127.0.0.1');await once(server,'listening');
const base='http://127.0.0.1:'+server.address().port;
const visit={visit_id:'21c99cde-45ac-4e7c-9401-e1d41e3c5639',event:'page_view',campaign:'ads202',creative:'120252891242410548',scroll_percent:0,active_ms:100,channel:'qa',device:'mobile'};
async function send(path,key,body=visit,header='x-trade-collector-key'){
 return fetch(base+path,{method:'POST',headers:{[header]:key,'Content-Type':'application/json'},body:JSON.stringify(body)});
}
try{
 assert.equal((await send('/ingest',m.config.ingestKey,{...visit,campaign:'qa_mapa'},'x-mapa-collector-key')).status,204);
 assert.equal(m.calls.length,1);assert.equal(t.calls.length,0);
 assert.equal((await send(prefix(trade)+'/ingest',t.config.ingestKey)).status,204);
 assert.equal(t.calls.length,1);assert.equal(m.calls.length,1);
 assert.equal((await send(prefix(trade)+'/ingest',m.config.ingestKey)).status,403);
 assert.equal((await send('/ingest',t.config.ingestKey,visit,'x-mapa-collector-key')).status,403);
 assert.equal((await send(prefix(trade)+'/ingest',t.config.ingestKey,{...visit,creative:'wrong'})).status,400);
 assert.equal((await send(prefix(trade)+'/ingest',t.config.ingestKey,{...visit,event:'scroll_40',scroll_percent:40})).status,204);
 assert.equal((await send('/ingest',m.config.ingestKey,{...visit,event:'scroll_40'},'x-mapa-collector-key')).status,400);
 assert.equal((await send('/v1/portfolios/'+mapa.portfolioId+'/products/'+trade.productKey+'/ingest',t.config.ingestKey)).status,404);
 const hotmart=(id)=>({event:'PURCHASE_APPROVED',id:'fixture-event-12345',creation_date:Date.now(),data:{product:{id},purchase:{origin:{xcod:'fixture'},transaction:'fixture'}}});
 let r=await send(prefix(trade)+'/hotmart',t.config.hotmartToken,hotmart(mapa.hotmartProductId),'x-hotmart-hottok');
 assert.deepEqual(await r.json(),{ignored:true});assert.equal(t.calls.length,2);
 r=await send(prefix(trade)+'/hotmart',t.config.hotmartToken,hotmart(trade.hotmartProductId),'x-hotmart-hottok');
 assert.equal(r.status,200);assert.equal(t.calls.length,3);assert.equal(t.calls.at(-1).params[2],4083679);
 assert.equal((await send('/hotmart',t.config.hotmartToken,hotmart(mapa.hotmartProductId),'x-hotmart-hottok')).status,401);
 assert.equal((await fetch(base+prefix(trade)+'/report',{headers:{Authorization:'Bearer '+m.config.reportKey}})).status,403);
 assert.equal((await fetch(base+'/healthz')).status,200);
 assert.equal((await fetch(base+prefix(trade)+'/healthz')).status,200);
 collectors.delete('trade-em-numeros');
 assert.equal((await fetch(base+prefix(trade)+'/healthz')).status,503);
 assert.equal((await fetch(base+'/healthz')).status,200);
 console.log('PASS: legacy MAPA, Trade route, credentials, DB isolation, product webhook isolation, disabled product, 40% scroll');
}finally{server.close();await once(server,'close');}
