"""Read-only Meta discovery, scoped by verified account and landing destination.
Runtime catalog is private, atomic and retains campaigns not returned by a later sync.
No marketing API writes; no raw creative payload or token is persisted.
"""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, urlopen
from threading import RLock
import json, os, re, time
from portfolio_scope import SCOPES, UPEXFLOW, LEONARDO
from meta_insights import API_VERSION

PRODUCTS=(
 dict(portfolio_id=UPEXFLOW,portfolio_name="UpexFlow",account_id="1778865116534003",product_key="mapa",product_name="Método MAPA",prefix="MAPA",hotmart_product_id=9097865,xcod_prefix="ma",host="upexflow.com",path="/mapa/"),
 dict(portfolio_id=LEONARDO,portfolio_name="Leonardo Cunha",account_id="1664444068796205",product_key="trade-em-numeros",product_name="Trade em Números",brand="Trade em Números",prefix="TRADE",hotmart_product_id=4083679,xcod_prefix="tn",host="trade.pressopen.digital",path="/"),
 # Shared account credentials/PressOpen pixel do not change product ownership.
 dict(portfolio_id=LEONARDO,portfolio_name="Leonardo Cunha",account_id="1664444068796205",product_key="travessas-que-encantam",product_name="Travessas que Encantam",brand="PressOpen",prefix="TRADE",hotmart_product_id=9229361,xcod_prefix="pt",host="pressopen.digital",path="/travessas/"),
)
PORTFOLIO_PIXELS={LEONARDO:dict(name="PressOpen | Pixel",pixel_id="1691842322739274")}

def portfolio_products(portfolio):
    entries=[p for p in PRODUCTS if p["portfolio_id"]==portfolio]
    if not entries:raise ValueError("invalid_portfolio")
    return dict(portfolio_id=portfolio,portfolio_name=entries[0]["portfolio_name"],
                shared_pixel=PORTFOLIO_PIXELS.get(portfolio),
                products=[dict(product_key=p["product_key"],product_name=p["product_name"],
                               brand=p.get("brand",p["portfolio_name"]),account_id=p["account_id"])
                          for p in entries])

ID=re.compile(r"^[0-9]{10,24}$")
TAG=re.compile(r"^[A-Za-z0-9_.-]{1,100}$")
LOCK=RLock()
TTL=120
STATE={}
def utc(): return datetime.now(timezone.utc).isoformat()
def path_for(product,root):
    # Preserve existing MAPA/Trade cache paths; isolated PressOpen catalog shares
    # the Meta account but never the product-level persisted campaign mapping.
    suffix=("-"+product["product_key"]) if product["product_key"]=="travessas-que-encantam" else ""
    return Path(root)/("catalog-"+product["account_id"]+suffix+".json")
def seed(product):
    from meta_insights import CAMPAIGNS
    rows=[]
    for s in SCOPES.values():
        if s.account_id!=product["account_id"] or s.product_key!=product["product_key"]:continue
        names=CAMPAIGNS.get(s.campaign_key)
        pressopen_names={"pressopen_travessas_t01":"PRESSOPEN | Travessas | T01 | Vendas | Histórico",
                         "pressopen_travessas_t03":"PRESSOPEN | Travessas | T03 | Tráfego | C+D"}
        pressopen_ads={"120252955737470548":"A · Emocional","120252955737530548":"B · Prático",
                       "120252974380270548":"C · Escolha","120252974380260548":"D · Valor"}
        market=("latam" if s.hotmart_product_id==9205660 else "br") if s.product_key=="mapa" else ("br" if s.product_key=="travessas-que-encantam" else "trade")
        rows.append(dict(id=s.campaign_id,account_id=s.account_id,product_key=s.product_key,market=market,
            name=(pressopen_names.get(s.campaign_key) or (names[3] if names else "ADS202 · Vendas")),status="UNKNOWN",start=(names[2] if names else ("2026-12-13" if s.campaign_key=="pressopen_travessas_t03" else "2026-12-11")),
            aliases=[s.campaign_key,s.campaign_id],ads=[dict(id=a,name=(pressopen_ads.get(a) or (names[1].get(a,a) if names else "C01 · Controle do trade"))) for a in s.ad_ids],association="legacy_verified",observed_at=None))
    return rows
def load(product,root):
    rows={r["id"]:r for r in seed(product)}
    other_products={s.campaign_id for s in SCOPES.values()
                    if s.account_id==product["account_id"] and s.product_key!=product["product_key"]}
    try:
        d=json.loads(path_for(product,root).read_text(encoding="utf-8"))
        if d["account_id"]!=product["account_id"]:raise ValueError("scope")
        for r in d["rows"]:
            if (r.get("account_id")==product["account_id"] and
                r.get("product_key") in (None,product["product_key"]) and
                r.get("id") not in other_products and
                ID.fullmatch(str(r.get("id","")))):
                rows[r["id"]]=r
        return list(rows.values()),d.get("synced_at")
    except (OSError,ValueError,KeyError,TypeError):return list(rows.values()),None
def save(product,root,rows,synced_at):
    path=path_for(product,root);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"account_id":product["account_id"],"rows":rows,"synced_at":synced_at},ensure_ascii=False),encoding="utf-8")
    os.replace(tmp,path)
def token_for(product):
    prefix=product["prefix"]+"_META"
    token=os.environ.get(prefix+"_ACCESS_TOKEN","").strip()
    if not token:
        p=os.environ.get(prefix+"_TOKEN_FILE","").strip()
        if not p:return None
        f=Path(p)
        if not f.is_file() or f.stat().st_size>4096:return None
        token=f.read_text(encoding="utf-8").strip()
    return token if len(token)>=30 and not any(c.isspace() for c in token) else None
def pages(product,edge,fields,token,fetch=urlopen):
    # Construct every URL ourselves. Never follow paging.next (may contain access tokens).
    account=product["account_id"];after=None;seen=set()
    for _ in range(50):
        q={"fields":fields,"limit":"100"}
        if after:q["after"]=after
        url="https://graph.facebook.com/"+API_VERSION+"/act_"+account+"/"+edge+"?"+urlencode(q)
        req=Request(url,headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
        with fetch(req,timeout=12) as response:doc=json.loads(response.read(2000000))
        if not isinstance(doc.get("data"),list):raise ValueError("invalid Meta page")
        yield from doc["data"]
        paging=doc.get("paging") or {}
        if not paging.get("next"):return
        after=(paging.get("cursors") or {}).get("after")
        if not isinstance(after,str) or not after or after in seen:raise ValueError("incomplete pagination")
        seen.add(after)
    raise ValueError("pagination cap exceeded")
def destinations(creative):
    # Only documented destination-shaped keys, not creative names or descriptions.
    urls=[]
    def walk(v):
        if isinstance(v,dict):
            for k,x in v.items():
                if k in ("link","link_url","website_url","object_url") and isinstance(x,str) and x.startswith(("http://","https://")):urls.append(x)
                elif isinstance(x,(dict,list)):walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(creative)
    return urls
def destination_market(url, product):
    """A campaign is attributable only to ONE verified landing market."""
    try:
        u=urlsplit(url)
        if u.scheme not in ("http","https") or u.hostname!=product["host"]:
            return None
        if product["product_key"]=="mapa":
            # Check ES independently; /mapa-es/ is NOT a subpath of /mapa/.
            for market,prefix in (("br","/mapa/"),("latam","/mapa-es/")):
                if u.path==prefix.rstrip("/") or u.path.startswith(prefix):
                    return market
            return None
        prefix=product["path"]
        if prefix=="/" or u.path==prefix.rstrip("/") or u.path.startswith(prefix):
            return "trade" if product["product_key"]=="trade-em-numeros" else "br"
    except ValueError:
        pass
    return None


def belongs(url,product):
    return destination_market(url,product) is not None
def aliases_for(ad,campaign_id,product=None):
    creative=ad.get("creative") or {}
    tags=creative.get("url_tags") or ""
    values=parse_qs(tags.lstrip("?")).get("utm_campaign",[]) if isinstance(tags,str) else []
    # Trade ADS203 uses UTM parameters in each verified destination URL,
    # rather than a separate Meta URL tags field. Other products unchanged.
    if product and product.get("product_key") in ("trade-em-numeros","travessas-que-encantam"):
        for url in destinations(creative):
            if belongs(url,product):
                values.extend(parse_qs(urlsplit(url).query).get("utm_campaign",[]))
    return [v for v in values if TAG.fullmatch(v) and v not in ("{{campaign.name}}","{{campaign.id}}")]
def merge(product,previous,campaigns,ads):
    account=product["account_id"]
    other_products={s.campaign_id for s in SCOPES.values()
                    if s.account_id==account and s.product_key!=product["product_key"]}
    prior={r["id"]:r for r in previous if r["id"] not in other_products}
    grouped={}
    for a in ads:
        cid=str(a.get("campaign_id","")); aid=str(a.get("id",""))
        if str(a.get("account_id",""))!=account or not ID.fullmatch(cid) or not ID.fullmatch(aid):continue
        grouped.setdefault(cid,[]).append(a)
    result={k:{**r,"catalog_presence":"not_returned"} for k,r in prior.items()}
    for c in campaigns:
        cid=str(c.get("id",""))
        if str(c.get("account_id",""))!=account or not ID.fullmatch(cid) or cid in other_products:continue
        old=prior.get(cid,{}); current=grouped.get(cid,[])
        # Known PressOpen T01/T03 campaigns use their exact two approved ad IDs;
        # old drafts/paused variants cannot make the product unassigned.
        scoped_ads=next((set(s.ad_ids) for s in SCOPES.values() if s.campaign_id==cid and s.product_key==product["product_key"]),None)
        if scoped_ads and product["product_key"]=="travessas-que-encantam":
            current=[a for a in current if str(a.get("id")) in scoped_ads]
        links=[u for a in current for u in destinations(a.get("creative") or {})]
        # Both MAPA landings share one Meta account and product selector, but
        # they have different Hotmart IDs and xcod namespaces. Never blend them.
        markets={destination_market(u,product) for u in links}
        proven=bool(current) and markets and len(markets)==1 and None not in markets and all(
            bool(destinations(a.get("creative") or {})) for a in current)
        verified_market=next(iter(markets)) if proven else None
        # If a previously verified campaign redirects to the other market,
        # quarantine it rather than silently reassigning commercial attribution.
        scoped=next((s for s in SCOPES.values() if s.campaign_id==cid and s.account_id==account),None)
        scope_market=(("latam" if scoped.hotmart_product_id==9205660 else "br")
                      if scoped and scoped.product_key=="mapa" else "trade" if scoped else None)
        old_market=old.get("market") or scope_market
        conflict=bool(links) and (None in markets or len(markets)!=1 or
                                  bool(proven and old_market and verified_market!=old_market))
        known_ids={str(a["id"]) for a in old.get("ads",[])}
        unknown_new=any(str(a["id"]) not in known_ids and not destinations(a.get("creative") or {}) for a in current)
        matched=(proven or old.get("association") in ("legacy_verified","destination_verified")) and not conflict and not unknown_new
        market=(verified_market if proven else old_market or ("br" if product["product_key"] in ("mapa","travessas-que-encantam") else "trade")) if matched else None
        known={a["id"]:a for a in old.get("ads",[])}
        for a in current:
            known[str(a["id"])]=dict(id=str(a["id"]),name=str(a.get("name") or a["id"])[:200],status=str(a.get("effective_status") or "UNKNOWN"),
                adset_id=str(a.get("adset_id") or ""),creative_id=str((a.get("creative") or {}).get("id") or ""))
        aliases=set(old.get("aliases",[]));aliases.add(cid)
        for a in current:aliases.update(aliases_for(a,cid,product))
        result[cid]=dict(id=cid,account_id=account,product_key=product["product_key"] if matched else None,market=market,
            name=str(c.get("name") or cid)[:200],status=str(c.get("effective_status") or c.get("status") or "UNKNOWN"),
            start=str(c.get("start_time") or old.get("start") or c.get("created_time") or "")[:10],
            aliases=sorted(aliases),ads=list(known.values()),association=("destination_verified" if proven else old.get("association","unassigned")) if matched else "unassigned",
            catalog_presence="returned",observed_at=utc())
    return sorted(result.values(),key=lambda r:(r.get("start",""),r["id"]),reverse=True)
def discover(product,root,force=False,fetch=urlopen,token=None):
    key=(str(root),product["account_id"],product["product_key"])
    with LOCK:
        cache=STATE.get(key)
        if cache and time.monotonic()<cache[0] and not force:return cache[1]
        previous,last=load(product,root)
        status="authorization_required";rows=previous
        try:
            auth=token or token_for(product)
            if auth:
                campaigns=list(pages(product,"campaigns","id,account_id,name,status,effective_status,start_time,created_time",auth,fetch))
                ads=list(pages(product,"ads","id,account_id,campaign_id,adset_id,name,effective_status,creative{id,object_story_spec,asset_feed_spec,link_url,object_url,url_tags}",auth,fetch))
                rows=merge(product,previous,campaigns,ads);last=utc();save(product,root,rows,last);status="current"
        except Exception:
            status="stale" if last else "unavailable";rows=previous
        other_products={s.campaign_id for s in SCOPES.values() if s.account_id==product["account_id"] and s.product_key!=product["product_key"]}
        payload=dict(portfolio_id=product["portfolio_id"],portfolio_name=product["portfolio_name"],account_id=product["account_id"],
            product_key=product["product_key"],product_name=product["product_name"],status=status,synced_at=last,
            campaigns=[r for r in rows if r.get("product_key")==product["product_key"]],
            unassigned=[dict(id=r["id"],name=r["name"],status=r["status"]) for r in rows if r.get("product_key") is None and r["id"] not in other_products])
        STATE[key]=(time.monotonic()+TTL,payload)
        return payload
def resolve_dynamic(portfolio,account,product_key,campaign_id,root):
    product=next((p for p in PRODUCTS if (p["portfolio_id"],p["account_id"],p["product_key"])==(portfolio,account,product_key)),None)
    if not product or not ID.fullmatch(str(campaign_id)):raise ValueError("invalid scope")
    # No request can inject a campaign/account or arbitrary SQL ID.
    rows,_=load(product,root)
    row=next((r for r in rows if r["id"]==campaign_id and r.get("product_key")==product_key),None)
    if not row:raise ValueError("campaign not assigned")
    return product,row
