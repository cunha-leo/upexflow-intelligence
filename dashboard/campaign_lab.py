"""Campaign Lab R3: private, read-only Meta observations; no mutations.
Only fixed known campaign IDs and allowlisted reporting fields. Store no audience
member records, tokens, raw API responses, or custom audience names/IDs.
"""
from datetime import datetime, date, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import urlencode
import json, math, os, re, threading, time, hashlib
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from meta_insights import CAMPAIGNS, API_VERSION, BRT

CAMPAIGN_FIELDS="id,account_id,name,objective,buying_type,bid_strategy,daily_budget,lifetime_budget,status,effective_status,created_time,start_time,stop_time,updated_time"
ADSET_FIELDS="id,name,campaign_id,status,effective_status,optimization_goal,billing_event,bid_strategy,bid_amount,daily_budget,lifetime_budget,start_time,end_time,updated_time,targeting,attribution_spec"
DIMENSIONS={"age_gender":"age,gender","region":"region","placement":"publisher_platform,platform_position","device":"impression_device","creative_format":"creative_format_classification"}
LOCK=threading.RLock()
COLLECT_LOCK=threading.Lock()
CACHE={}
MAX_FILE=8_000_000

def _token():
    value=os.environ.get("MAPA_META_ACCESS_TOKEN","").strip()
    if not value:
        path=os.environ.get("MAPA_META_TOKEN_FILE","").strip()
        if not path: raise ValueError("authorization_required")
        file=Path(path)
        if not file.is_file() or file.stat().st_size>4096: raise ValueError("authorization_required")
        value=file.read_text(encoding="utf-8").strip()
    if len(value)<30 or any(c.isspace() for c in value): raise ValueError("authorization_required")
    return value

def _get(fetch,token,path,params):
    # No pagination URLs are followed; partial reports are rejected explicitly.
    req=Request("https://graph.facebook.com/"+API_VERSION+"/"+path+"?"+urlencode(params),
                headers={"Authorization":"Bearer "+token,"Accept":"application/json"})
    with fetch(req,timeout=12) as response:
        if getattr(response,"status",200)!=200: raise ValueError("http_status")
        raw=response.read(1_000_001)
    if len(raw)>1_000_000: raise ValueError("response_limit")
    doc=json.loads(raw)
    if not isinstance(doc,dict) or "error" in doc or doc.get("paging",{}).get("next"):
        raise ValueError("partial_or_invalid")
    return doc

def _optional(fetch,token,path,params):
    try: return _get(fetch,token,path,params)
    except Exception: return None

def _scalar(v):
    if type(v) in (str,int,bool): return v[:300] if isinstance(v,str) else v
    return None

def _scalars(obj,fields):
    return {k:_scalar(obj[k]) for k in fields.split(",") if k in obj and _scalar(obj[k]) is not None}

def _simple_list(v):
    if not isinstance(v,list): return None
    return sorted({_scalar(x) for x in v if isinstance(x,str) and len(x)<=120})[:100]

def _geo(obj):
    if not isinstance(obj,dict): return None
    out={}
    for k in ("countries","country_groups","location_types"):
        if k in obj: out[k]=_simple_list(obj[k])
    for k in ("regions","cities","zips","custom_locations"):
        if isinstance(obj.get(k),list):
            # Do not retain street-level coordinates or postal codes.
            out[k+"_count"]=len(obj[k])
            if k=="regions":
                out[k]=[{"name":_scalar(v.get("name")),"key":_scalar(v.get("key"))}
                        for v in obj[k][:100] if isinstance(v,dict)]
    return out

def _fingerprint(value):
    # Fingerprint detects a changed targeting rule even if its redacted counts
    # match. No raw custom audience references or member records are retained.
    def canonical(v):
        if isinstance(v,dict):return {k:canonical(x) for k,x in v.items()}
        if isinstance(v,list):
            return sorted((canonical(x) for x in v),key=lambda x:json.dumps(x,sort_keys=True,ensure_ascii=False))
        return v
    return hashlib.sha256(json.dumps(canonical(value),sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()

def _catalog_labels(items):
    if not isinstance(items,list):return None
    # interests/behaviors are aggregate public targeting taxonomy labels,
    # not custom audience names, account identifiers or audience members.
    return sorted({x["name"][:160] for x in items[:100] if isinstance(x,dict) and isinstance(x.get("name"),str)})

def _public_groups(groups):
    if not isinstance(groups,list):return None
    return [{k:_catalog_labels(g[k]) for k in ("interests","behaviors") if k in g}
            for g in groups[:100] if isinstance(g,dict)]

def safe_targeting(obj):
    if not isinstance(obj,dict): return None
    out=_scalars(obj,"age_min,age_max")
    if isinstance(obj.get("genders"),list):
        out["genders"]=[x for x in obj["genders"] if type(x)==int and x in (0,1,2)]
    for k in ("publisher_platforms","effective_publisher_platforms","facebook_positions","effective_facebook_positions",
              "instagram_positions","effective_instagram_positions","audience_network_positions","messenger_positions",
              "device_platforms"):
        if k in obj: out[k]=_simple_list(obj[k])
    for k in ("geo_locations","excluded_geo_locations"):
        if k in obj: out[k]=_geo(obj[k])
    for k in ("custom_audiences","excluded_custom_audiences","flexible_spec","exclusions","interests","behaviors"):
        if isinstance(obj.get(k),list): out[k+"_count"]=len(obj[k])
        elif isinstance(obj.get(k),dict): out[k+"_present"]=True
    for k in ("interests","behaviors"):
        if k in obj:out[k+"_labels"]=_catalog_labels(obj[k])
    if "flexible_spec" in obj:out["public_targeting_groups"]=_public_groups(obj["flexible_spec"])
    out["targeting_fingerprint"]=_fingerprint(obj)
    # Unknown audience-expansion switches are not interpreted as disabled.
    if isinstance(obj.get("targeting_automation"),dict):
        out["targeting_automation"]=_scalars(obj["targeting_automation"],"advantage_audience")
    return out

def configuration(campaign_id,campaign,adsets):
    if not isinstance(campaign,dict) or str(campaign.get("id"))!=campaign_id:return None
    if not isinstance(adsets,dict) or not isinstance(adsets.get("data"),list):return None
    result=_scalars(campaign,CAMPAIGN_FIELDS)
    rows=[]
    for row in adsets["data"]:
        if not isinstance(row,dict) or str(row.get("campaign_id"))!=campaign_id or not str(row.get("id","")).isdigit():
            return None
        entry=_scalars(row,ADSET_FIELDS)
        entry["targeting"]=safe_targeting(row.get("targeting"))
        if isinstance(row.get("attribution_spec"),list):
            entry["attribution_spec"]=[_scalars(x,"event_type,window_days") for x in row["attribution_spec"] if isinstance(x,dict)]
        rows.append(entry)
    result["adsets"]=sorted(rows,key=lambda r:r["id"])
    return result

def _number(value):
    if value is None or isinstance(value,bool):raise ValueError("missing_metric")
    n=float(value)
    if not math.isfinite(n) or n<0:raise ValueError("bad_metric")
    return n

def _count(value):
    n=_number(value)
    if not n.is_integer():raise ValueError("not_integer")
    return int(n)

def metrics(row):
    imp=_count(row.get("impressions"))
    clicks=_count(row.get("inline_link_clicks"))
    spend=_number(row.get("spend"))
    reach=_count(row["reach"]) if row.get("reach") is not None else None
    currency=row.get("account_currency")
    if not isinstance(currency,str) or not re.fullmatch(r"[A-Z]{3}",currency):currency=None
    return {"impressions":imp,"clicks":clicks,"spend":round(spend,2),"reach":reach,"currency":currency,
            "ctr":round(100*clicks/imp,2) if imp else None,
            "cpc":round(spend/clicks,2) if clicks else None,
            "cpm":round(1000*spend/imp,2) if imp else None,
            "frequency":round(imp/reach,2) if reach else None}

def window(start,days,now,account_zone=None):
    first=date.fromisoformat(start)
    # Account reporting day may differ; expose exact dates, exclude current BRT day.
    end=first+timedelta(days=days-1)
    zone=account_zone or BRT
    return {"since":first.isoformat(),"until":end.isoformat(),
            "days":days,"complete":end<now.astimezone(zone).date(),
            "timezone":str(zone),"timezone_verified":account_zone is not None}

def read_report(fetch,token,campaign_id,period,level="campaign",dimension=None):
    if not period["complete"]: return {"state":"window_pending","rows":None}
    fields="campaign_id,account_currency,impressions,inline_link_clicks,spend,reach,date_start,date_stop"
    if level=="adset":fields+=",adset_id"
    params={"level":level,"fields":fields,"time_range":json.dumps({"since":period["since"],"until":period["until"]}),"limit":"500"}
    if dimension:params["breakdowns"]=DIMENSIONS[dimension]
    doc=_optional(fetch,token,campaign_id+"/insights",params)
    if not doc or not isinstance(doc.get("data"),list):return {"state":"unavailable","rows":None}
    try:
        rows=[]
        keys=set()
        for r in doc["data"]:
            if str(r.get("campaign_id"))!=campaign_id or r.get("date_start")!=period["since"] or r.get("date_stop")!=period["until"]:
                raise ValueError("scope_mismatch")
            key=tuple(str(r.get(x,"")) for x in DIMENSIONS[dimension].split(",")) if dimension else (str(r.get("adset_id","")),)
            if key in keys:raise ValueError("duplicate_report")
            keys.add(key)
            val=metrics(r)
            if level=="adset":
                if not key[0].isdigit():raise ValueError("adset_id")
                val["adset_id"]=key[0]
            if dimension:
                val["segment"]={k:_scalar(r.get(k)) for k in DIMENSIONS[dimension].split(",")}
            rows.append(val)
        if level=="campaign" and not dimension and len(rows)>1:raise ValueError("aggregate")
        # An empty API response is not a verified zero.
        return {"state":"ok" if rows else "empty","rows":rows}
    except (ValueError,TypeError,AttributeError,OverflowError):return {"state":"unavailable","rows":None}

def _history_path(root,key):
    if key not in CAMPAIGNS:raise ValueError("unknown_campaign")
    return Path(root)/"campaign-lab"/(key+".json")

def _read_history(root,key):
    p=_history_path(root,key)
    if not p.exists():return {"configurations":[],"reports":[]}
    if p.stat().st_size>MAX_FILE:raise ValueError("history_limit")
    doc=json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(doc,dict) or not isinstance(doc.get("configurations"),list) or not isinstance(doc.get("reports"),list):
        raise ValueError("history_invalid")
    return doc

def _config_signature(config):
    # Status/updated_time are mutable metadata, not targeting or budget changes.
    def clean(v):
        if isinstance(v,dict):return {k:clean(x) for k,x in v.items() if k not in ("updated_time","status","effective_status")}
        if isinstance(v,list):return [clean(x) for x in v]
        return v
    return json.dumps(clean(config),sort_keys=True,ensure_ascii=False,separators=(",",":"))

def persist(root,key,observed,config,period,report,adsets=None):
    with LOCK:
        try:
            doc=_read_history(root,key)
            revs=doc["configurations"]
            if config is not None:
                if not revs or _config_signature(revs[-1]["configuration"])!=_config_signature(config):
                    revs.append({"first_observed_at":observed,"last_observed_at":observed,"configuration":config})
                else:
                    revs[-1]["last_observed_at"]=observed
                    revs[-1]["configuration"]=config
            if report["state"]=="ok":
                # Store the latest observation for each UTC date and exact reporting interval.
                record={"observed_at":observed,"period":period,"metrics":report["rows"],"adsets":adsets}
                report_key=(observed[:10],period["since"],period["until"])
                doc["reports"]=[x for x in doc["reports"] if (x["observed_at"][:10],x["period"]["since"],x["period"]["until"])!=report_key]+[record]
            raw=json.dumps(doc,ensure_ascii=False,separators=(",",":"))
            if len(raw.encode("utf-8"))>MAX_FILE:raise ValueError("history_limit")
            p=_history_path(root,key);p.parent.mkdir(parents=True,exist_ok=True)
            tmp=p.with_suffix(".tmp")
            try:
                tmp.write_text(raw,encoding="utf-8");os.replace(tmp,p)
            finally:tmp.unlink(missing_ok=True)
            return {"state":"saved","revisions":revs,"report_count":len(doc["reports"]),"reports":doc["reports"][-30:]}
        except (OSError,ValueError,TypeError,KeyError):
            return {"state":"unavailable","revisions":[],"report_count":None,"reports":[]}

def _account(fetch,token,campaign):
    aid=str((campaign or {}).get("account_id",""))
    if not aid.isdigit():return {}
    doc=_optional(fetch,token,"act_"+aid,{"fields":"account_id,currency,timezone_name"})
    if not doc or str(doc.get("account_id",""))!=aid:return {}
    return _scalars(doc,"currency,timezone_name")

def _one(root,key,days,token,fetch,now):
    cid,_,start,group=CAMPAIGNS[key]
    stamp=now.astimezone(timezone.utc).isoformat()
    with ThreadPoolExecutor(max_workers=2) as pool:
        cf=pool.submit(_optional,fetch,token,cid,{"fields":CAMPAIGN_FIELDS})
        af=pool.submit(_optional,fetch,token,cid+"/adsets",{"fields":ADSET_FIELDS,"limit":"100"})
        c,a=cf.result(),af.result()
    config=configuration(cid,c,a)
    account=_account(fetch,token,c)
    zone=None
    try:
        if account.get("timezone_name"):zone=ZoneInfo(account["timezone_name"])
    except (ValueError,ZoneInfoNotFoundError):pass
    p=window(start,days,now,zone)
    if config is not None:config["account"]=account
    with ThreadPoolExecutor(max_workers=2) as pool:
        rf=pool.submit(read_report,fetch,token,cid,p)
        sf=pool.submit(read_report,fetch,token,cid,p,level="adset")
        report,sets=rf.result(),sf.result()
    history=persist(root,key,stamp,config,p,report,sets["rows"])
    return {"key":key,"campaign_id":cid,"label":group,"observed_at":stamp,
            "configuration":config,"configuration_state":"ok" if config is not None else "unavailable",
            "period":p,"performance":report,"adset_performance":sets,"history":history}

def compare(root,days,fetch=urlopen,now=None):
    if days not in (1,3,7,14):raise ValueError("invalid_window")
    now=now or datetime.now(BRT)
    cache_key=("compare",days)
    with LOCK:
        cached=CACHE.get(cache_key)
        if cached and time.monotonic()-cached[0]<180:return cached[1]
    if not COLLECT_LOCK.acquire(blocking=False):return {"state":"busy"}
    try:
        try:token=_token()
        except (OSError,ValueError):return {"state":"authorization_required"}
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows=list(pool.map(lambda key:_one(root,key,days,token,fetch,now),CAMPAIGNS))
        payload={"state":"ok","product_key":"mapa","campaigns":rows,"basis":"first_calendar_days","observed_at":now.isoformat(),
                 "warning":"Configuração observada agora, não comprovada no lançamento. Datas de início do cadastro; primeiro dia pode ser parcial. Objetivos e públicos diferentes não provam efeito causal."}
        with LOCK:CACHE[cache_key]=(time.monotonic(),payload)
        return payload
    finally:COLLECT_LOCK.release()

def breakdown(key,days,dimension,fetch=urlopen,now=None):
    if key not in CAMPAIGNS or days not in (1,3,7,14) or dimension not in DIMENSIONS:raise ValueError("invalid_filter")
    now=now or datetime.now(BRT)
    cid,_,start,_=CAMPAIGNS[key];p=window(start,days,now)
    try:token=_token()
    except (OSError,ValueError):return {"state":"authorization_required"}
    cache_key=("breakdown",key,days,dimension)
    with LOCK:
        cached=CACHE.get(cache_key)
        if cached and time.monotonic()-cached[0]<180:return cached[1]
    if not COLLECT_LOCK.acquire(blocking=False):return {"state":"busy"}
    try:
        c=_optional(fetch,token,cid,{"fields":"id,account_id"})
        account=_account(fetch,token,c)
        zone=None
        try:
            if account.get("timezone_name"):zone=ZoneInfo(account["timezone_name"])
        except (ValueError,ZoneInfoNotFoundError):pass
        p=window(start,days,now,zone)
        result={"product_key":"mapa","campaign":key,"dimension":dimension,"period":p,**read_report(fetch,token,cid,p,dimension=dimension)}
        with LOCK:CACHE[cache_key]=(time.monotonic(),result)
        return result
    finally:COLLECT_LOCK.release()

def start_collector(root):
    # Runs only inside the deployed service, not in development tests.
    # Capture configuration + cumulative closed-day window every 6 hours.
    def worker():
        time.sleep(20)
        while True:
            if COLLECT_LOCK.acquire(blocking=False):
                try:
                    token=_token();now=datetime.now(BRT)
                    for key,(cid,_,start,_) in CAMPAIGNS.items():
                        days=max(1,(now.date()-date.fromisoformat(start)).days)
                        _one(root,key,days,token,urlopen,now)
                except Exception as exc:
                    print("[CAMPAIGN-LAB] collection unavailable:",type(exc).__name__,flush=True)
                finally:COLLECT_LOCK.release()
            time.sleep(21600)
    threading.Thread(target=worker,daemon=True,name="campaign-lab-collector").start()
