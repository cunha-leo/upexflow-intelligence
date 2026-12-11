/* First-party Trade analytics. Independent of Meta; start only under a disclosed
 * valid measurement policy; stop on opt-out. No persistent visitor identifier. */
(() => {
'use strict';
const marks=[5,10,25,30,40,50,75,90,100], p=new URLSearchParams(location.search);
const clean=(v,n=100)=>String(v||'').replace(/[^a-zA-Z0-9_.-]/g,'').slice(0,n);
const campaign=clean(p.get('utm_campaign')), ad=clean(p.get('ad_id')||p.get('utm_content'));
const channel=clean(p.get('utm_source'),40)||(p.has('fbclid')?'meta':'direct');
const currentTradeAds=Object.freeze({c02:'120252908021240548',c03:'120252908022580548'});
const christmasBroadTradeAds=Object.freeze({c01:'120252934841990548',c02:'120252934843270548'});
// Both maps are bound to verified ads in the same authorized Meta account.
const activeAdMap=campaign==='ads202'?currentTradeAds:campaign==='ads203'?christmasBroadTradeAds:null;
const creative=/^\d{10,24}$/.test(ad)?ad:
  (channel==='facebook'&&!p.has('ad_id')&&activeAdMap?(activeAdMap[ad.toLowerCase()]||''):'');
const device=/iPad|Tablet/i.test(navigator.userAgent)?'tablet':/Android|iPhone|Mobile/i.test(navigator.userAgent)?'mobile':'desktop';
let active=false,id='',visibleFrom=null,visibleMs=0,maxScroll=0,timer=null;
const seen=new Set(),sections=new Set();
const elapsed=()=>Math.round(visibleMs+(visibleFrom===null?0:performance.now()-visibleFrom));
function emit(event,slot=''){
 if(!active)return;
 const body=JSON.stringify({visit_id:id,event,channel,campaign,creative,slot:clean(slot,60),device,scroll_percent:maxScroll,active_ms:elapsed(),landing_version:'trade-analytics-r3'});
 try{if(navigator.sendBeacon?.('/__analytics',new Blob([body],{type:'application/json'})))return;
 fetch('/__analytics',{method:'POST',headers:{'Content-Type':'application/json'},body,keepalive:true,credentials:'omit'}).catch(()=>{});}catch(_){}
}
function once(event){if(active&&!seen.has(event)){seen.add(event);emit(event);}}
function measure(){
 if(!active||document.visibilityState!=='visible')return;
 const limit=Math.max(document.documentElement.scrollHeight,document.body.scrollHeight)-innerHeight;
 const pct=limit>0?(limit-scrollY<=2?100:Math.floor(100*scrollY/limit)):0;
 maxScroll=Math.max(maxScroll,Math.max(0,Math.min(100,pct)));
 if(scrollY>=40)once('scroll_start');
 for(const n of marks)if(maxScroll>=n)once('scroll_'+n);
 for(const el of document.querySelectorAll('section[id],[data-trade-section]')){
  const name=el.dataset.tradeSection||el.id;if(!name||sections.has(name))continue;
  const r=el.getBoundingClientRect();
  if(r.height>0&&Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.top,0))>=.4*Math.min(r.height,innerHeight)){sections.add(name);emit('section_view',name);}
 }
}
function tick(){if(active){if(elapsed()>=10000)once('engaged_10');if(elapsed()>=30000)once('engaged_30');}}
function start(){
 if(active||p.get('trade_analytics_off')==='1'||p.get('trade_analytics_test')==='1'||!crypto.randomUUID)return false;
 id=crypto.randomUUID();visibleMs=0;maxScroll=0;visibleFrom=document.visibilityState==='visible'?performance.now():null;
 seen.clear();sections.clear();active=true;emit('page_view');measure();timer=setInterval(tick,1000);return true;
}
function stop(){active=false;if(timer!==null)clearInterval(timer);timer=null;visibleFrom=null;}
function checkoutURL(raw){
 const u=new URL(raw);if(u.protocol!=='https:'||u.hostname!=='pay.hotmart.com')return raw;
 if(active&&creative&&campaign)u.searchParams.set('xcod','tn'+creative);return u.toString();
}
document.addEventListener('visibilitychange',()=>{
 if(!active)return;
 if(document.visibilityState==='hidden'&&visibleFrom!==null){visibleMs+=performance.now()-visibleFrom;visibleFrom=null;}
 else if(document.visibilityState==='visible'&&visibleFrom===null)visibleFrom=performance.now();
});
addEventListener('scroll',measure,{passive:true});addEventListener('resize',measure,{passive:true});
document.addEventListener('click',e=>{
 if(!active)return;
 const el=e.target?.closest?.('#buy,a[href*="pay.hotmart.com"],a[href="#oferta"],[data-trade-cta]');if(!el)return;
 measure();const slot=el.dataset.tradeCta||el.id||'cta_unknown';
 emit(el.id==='buy'||el.matches('a[href*="pay.hotmart.com"]')?'checkout_click':'offer_click',slot);
},true);
addEventListener('pagehide',()=>{if(active){measure();tick();once('page_exit');stop();}});
window.tradeAnalytics=Object.freeze({start,stop,checkoutURL});
})();