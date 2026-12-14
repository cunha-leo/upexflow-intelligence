/* MAPA Analytics R2 unified BR/LATAM: first-party measurement without cookies, localStorage, fingerprinting, or user identity. */
(() => {
  'use strict';
  const qs = new URLSearchParams(location.search);
  // One canonical client for BR and LATAM; the page URL selects the market.
  const isLatam = location.pathname.startsWith('/mapa-es/');
  if (isLatam && document.documentElement.dataset.latamLive !== '1') return;
  // Anonymous per-visit UUID; older in-app browsers may lack randomUUID().
  // Never use cookies, fingerprinting, persistent identity or Math.random().
  function newVisitId() {
    const c = window.crypto;
    if (!c) return '';
    try {
      if (typeof c.randomUUID === 'function') return c.randomUUID();
      if (typeof c.getRandomValues !== 'function') return '';
      const bytes = new Uint8Array(16);
      c.getRandomValues(bytes);
      bytes[6] = (bytes[6] & 15) | 64;
      bytes[8] = (bytes[8] & 63) | 128;
      const hex = Array.prototype.map.call(bytes, v => v.toString(16).padStart(2, '0')).join('');
      return hex.slice(0, 8) + '-' + hex.slice(8, 12) + '-' + hex.slice(12, 16) +
        '-' + hex.slice(16, 20) + '-' + hex.slice(20);
    } catch (_) { return ''; }
  }
  if (navigator.globalPrivacyControl === true || qs.get('mapa_analytics_test') === '1' || qs.get('mapa_analytics_off') === '1') return;
  const visitId = newVisitId();
  if (!visitId) return;
  const landingVersion = isLatam ? 'mapa-latam-appfirst-r5-20261210' : 'mapa-appfirst-r8-20261208';
  const startTime = performance.now();
  let visibleFrom = document.visibilityState === 'visible' ? startTime : null;
  let visibleMs = 0, maxScroll = 0, sentExit = false;
  const thresholds = [5, 10, 25, 50, 75, 90, 100];
  const sent = new Set();
  const clean = (v,max) => String(v || '').replace(/[^a-zA-Z0-9_\-./ ]/g,'').slice(0,max);
  let channel = clean(qs.get('utm_source'),40).toLowerCase();
  if (!channel) {
    if (qs.has('fbclid')) channel = 'meta';
    else if (qs.has('gclid')) channel = 'google';
    else {
      let host = '';
      try { host = new URL(document.referrer).hostname.toLowerCase(); } catch (_) {}
      channel = /(^|\.)facebook\.com$|(^|\.)instagram\.com$/.test(host) ? 'meta' :
        /(^|\.)google\./.test(host) ? 'google' : host ? 'referral' : 'direct';
    }
  }
  const campaign = clean(qs.get('utm_campaign'),100);
  const creative = clean(qs.get('utm_content'),100);
  const device = /iPad|Tablet/i.test(navigator.userAgent) ? 'tablet' :
    /Android|iPhone|Mobile/i.test(navigator.userAgent) ? 'mobile' : 'desktop';
  const activeTime = () => Math.round(visibleMs + (visibleFrom === null ? 0 : performance.now() - visibleFrom));
  function emit(event, extra = {}) {
    const payload = JSON.stringify(Object.assign({
      visit_id: visitId, event, channel, campaign, creative, device,
      landing_version: landingVersion, scroll_percent: maxScroll, active_ms: activeTime()
    }, extra));
    try {
      const blob = new Blob([payload],{type:'application/json'});
      if (navigator.sendBeacon && navigator.sendBeacon('/mapa/__analytics',blob)) return;
      fetch('/mapa/__analytics',{method:'POST',body:payload,headers:{'Content-Type':'application/json'},
        keepalive:true,credentials:'omit'}).catch(()=>{});
    } catch (_) {}
  }
  function once(event,extra) {
    if (sent.has(event)) return;
    sent.add(event);
    emit(event,extra);
  }
  function scrollDepth() {
    const root = document.documentElement;
    const y = Math.max(window.scrollY || 0, document.scrollingElement ? document.scrollingElement.scrollTop : 0);
    const possible = Math.max(root.scrollHeight,document.body.scrollHeight) - innerHeight;
    const pct = possible > 0 ? (possible-y<=2 ? 100 : Math.min(99,Math.floor(100 * y / possible))) : 100;
    // Early-scroll signal: old 25% gate is too high for this long landing.
    if (y >= 40) once('scroll_start');
    maxScroll = Math.max(maxScroll,Math.max(0,Math.min(100,pct)));
    for (const limit of thresholds) if (maxScroll >= limit) once('scroll_' + limit);
  }
  const ctaLinks = Array.from(document.querySelectorAll('a[href*="pay.hotmart.com"]'));
  // Slot labels follow the link's actual location, not source order.
  const ctaSlot=(link,index)=>link.closest('.sticky-buy')?'barra_fixa':
    link.closest('header')?'menu':
    link.closest('.hero')?'hero':
    link.closest('#aplicativo')?'aplicativo':
    link.closest('#oferta')?'oferta':'cta_'+(index+1);
  // Offer scroll and checkout navigation are distinct events.
  document.querySelectorAll('a[href="#oferta"]').forEach((link,index)=>{
    const slot=link.closest('.sticky-buy')?'barra_fixa':
      link.closest('header')?'menu':
      link.closest('.hero')?'hero':
      link.closest('#aplicativo')?'aplicativo':
      link.closest('#oferta')?'oferta':'cta_'+(index+1);
    link.dataset.mapaOfferSlot=slot;
  });
  ctaLinks.forEach((link,index) => {
    link.dataset.mapaAnalyticsSlot = ctaSlot(link,index);
    try {
      const url = new URL(link.href);
      // Attribution is by ad or channel, NOT by visitor or personal identity.
      const adId = /^\d{12,20}$/.test(creative) ? creative : '';
      const prefix = isLatam ? 'ml' : 'ma';
      const sourceCode = adId ? prefix + adId : prefix + (channel || 'direct').replace(/[^a-z0-9]/g,'').slice(0,22);
      url.searchParams.set('xcod',sourceCode.slice(0,30));
      if (channel) url.searchParams.set('utm_source',channel);
      if (campaign) url.searchParams.set('utm_campaign',campaign);
      if (creative) url.searchParams.set('utm_content',creative);
      for (const name of ['utm_medium','utm_term','utm_id']) {
        const value = clean(qs.get(name),100);
        if (value) url.searchParams.set(name,value);
      }
      link.href = url.toString();
    } catch (_) {}
  });
  document.addEventListener('click', e => {
    scrollDepth();
    const offer=e.target instanceof Element?e.target.closest('a[href="#oferta"]'):null;
    if(offer){
      emit('offer_click',{slot:offer.dataset.mapaOfferSlot||'oferta'});
      // Anchor navigation changes depth after click; measure the resulting scroll.
      requestAnimationFrame(()=>requestAnimationFrame(scrollDepth));
    }
    const appLink = e.target instanceof Element ? e.target.closest('[data-mapa-app-cta]') : null;
    if (appLink) { emit('app_interest_click',{slot:appLink.dataset.mapaAppCta}); return; }
    const anchor = e.target instanceof Element ? e.target.closest('a[href*="pay.hotmart.com"]') : null;
    if (!anchor) return;
    emit('checkout_click',{slot:anchor.dataset.mapaAnalyticsSlot || 'cta_unknown'});
  },true);
  // Stable section labels independent of document position and viewport size.
  const aliases={'t-dor':'dor','t-quem':'personagens','t-presente':'faixa_presente','t-metodo':'metodo','t-semana':'primeiros_passos','t-ad':'antes_depois','t-obj':'objecoes','t-autor':'autor','t-faq':'faq','t-final':'chamada_final'};
  const observed=[...document.querySelectorAll('main>section, [data-mapa-section], footer')];
  const seenSections=new Set();
  let framePending=false;
  function measureSections(){
    framePending=false;
    scrollDepth();
    if(document.visibilityState!=='visible')return;
    const vh=innerHeight;
    const header=document.querySelector('header.top');
    const top=header?Math.max(0,header.getBoundingClientRect().bottom):0;
    const available=Math.max(1,vh-top);
    for(const el of observed){
      const name=el.dataset.mapaSection||el.id||aliases[el.getAttribute('aria-labelledby')]||(el.tagName==='FOOTER'?'rodape':'');
      if(!name||seenSections.has(name))continue;
      const r=el.getBoundingClientRect();
      const visible=Math.max(0,Math.min(r.bottom,vh)-Math.max(r.top,top));
      if(r.height>0&&visible>=.4*Math.min(r.height,available)){
        seenSections.add(name);
        emit('section_view',{slot:name});
      }
    }
  }
  function schedule(){if(!framePending){framePending=true;requestAnimationFrame(measureSections);}}
  window.addEventListener('scroll',schedule,{passive:true});
  window.addEventListener('resize',schedule,{passive:true});
  window.addEventListener('load',schedule,{once:true});
  document.addEventListener('visibilitychange',schedule);
  document.addEventListener('visibilitychange',()=>{
    if (document.visibilityState === 'hidden' && visibleFrom !== null) {
      visibleMs += performance.now() - visibleFrom;
      visibleFrom = null;
    } else if (document.visibilityState === 'visible' && visibleFrom === null) {
      visibleFrom = performance.now();
    }
  });
  const interval = setInterval(()=>{
    if (document.visibilityState !== 'visible') return;
    const ms = activeTime();
    if (ms >= 10000) once('engaged_10');
    if (ms >= 30000) {once('engaged_30');clearInterval(interval);}
  },2000);
  window.addEventListener('pagehide',()=>{
    if (sentExit) return;
    sentExit = true;
    scrollDepth();
    emit('page_exit');
    clearInterval(interval);
  },{once:true});
  emit('page_view');
  const root=document.documentElement;
  emit('theme_view',{slot:root.dataset.theme==='dark'?'dark':'light'});
  schedule();
})();


[executed on device: cunha (fd7c928d-84d1-4ac8-abca-44aea8651eea)]