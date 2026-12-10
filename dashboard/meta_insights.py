"""UpexFlow Intelligence Meta Ads Insights — read-only server integration.
Never logs or returns the access token. Use a masked server environment secret or mounted secret file.
"""
from datetime import datetime, date
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError,URLError
import json,os,time,threading

CAMPAIGN="120252956562240503"
KNOWN_ADS={
 "120252960922250503":"V2-C · Mesmo Pedido",
 "120252961125870503":"V2-G · Clayton",
 "120252961225530503":"V2-H · Sofia",
 "120252961190100503":"V2-I · Skyo",
}
T03_CAMPAIGN="120252999997100503"
T03_ADS={"120252999997120503":"T03 · V2-H · Sofia","120253000388110503":"T03 · V2-I · Skyo"}
T04_CAMPAIGN="120253025750210503"
T04_ADS={"120253025799700503":"C12 · Carrossel MAPA V2","120253025774020503":"C13 · Clayton"}
T05_BR_CAMPAIGN="120253102636340503"
T05_BR_ADS={"120253103353010503":"T05 BR · Clayton","120253103343250503":"T05 BR · Apresentadora"}
T05_ES_CAMPAIGN="120253102958080503"
T05_ES_ADS={"120253103368230503":"T05 LATAM · Clayton ES","120253103375560503":"T05 LATAM · Presentadora ES"}
CAMPAIGNS={"mapa_criterio_v2_202612":(CAMPAIGN,KNOWN_ADS,"2026-12-03","Vendas T02"),"mapa_criterio_t03_202612":(T03_CAMPAIGN,T03_ADS,"2026-12-04","Alcance"),"mapa_criterio_t04_202612":(T04_CAMPAIGN,T04_ADS,"2026-12-06","Tráfego LPV"),
 "mapa_criterio_t05_br_202612":(T05_BR_CAMPAIGN,T05_BR_ADS,"2026-12-10","T05 Brasil · LPV"),
 "mapa_criterio_t05_latam_202612":(T05_ES_CAMPAIGN,T05_ES_ADS,"2026-12-10","T05 LATAM · Purchase")}
BRT=ZoneInfo("America/Sao_Paulo")
API_VERSION="v27.0"
STATE={}
LOCK=threading.Lock()

def _parse_number(value,kind=float):
 try:
  n=kind(value or 0)
  if n<0 or n!=n:raise ValueError()
  return n
 except (ValueError,TypeError,OverflowError):
  raise ValueError("Invalid numeric Meta report field")

def normalize(data,now=None,campaign="mapa_criterio_v2_202612",scope_config=None):
 campaign_id,ads,start,group=scope_config or CAMPAIGNS[campaign]
 if not isinstance(data,dict) or not isinstance(data.get("data"),list):
  raise ValueError("Unexpected Meta Insights shape")
 now=now or datetime.now(BRT)
 rows=[]
 for item in data["data"]:
  if not isinstance(item,dict):continue
  adid=str(item.get("ad_id",""))
  if adid not in ads:continue
  impressions=_parse_number(item.get("impressions",0),int)
  clicks=_parse_number(item.get("inline_link_clicks",0),int)
  spend=_parse_number(item.get("spend",0),float)
  reach=_parse_number(item.get("reach",0),int)
  lpv=None
  if campaign in ("mapa_criterio_t04_202612","mapa_criterio_t05_br_202612","mapa_criterio_t05_latam_202612","ads202") or campaign.startswith("meta_"):
   actions=item.get("actions")
   if isinstance(actions,list):
    matches=[a for a in actions if isinstance(a,dict) and a.get("action_type")=="landing_page_view"]
    if len(matches)==1 and matches[0].get("value") is not None:
     lpv=_parse_number(matches[0]["value"],int)
    elif not matches:lpv=0
   elif impressions==0:lpv=0
  rows.append({
    "landing_page_views":lpv,
    "ad_id":adid,"name":ads[adid],"code":ads[adid].split(" · ")[0],
    "group":group,"status":"unknown",
    "impressions":impressions,"link_clicks":clicks,"reach":reach,
    "spend":round(spend,2),
    "ctr":round(100*clicks/impressions,2) if impressions else 0,
    "cpc":round(spend/clicks,2) if clicks else None})
 # Include actual zero-delivery ads once the official campaign report succeeds
 for adid,name in ads.items():
  if not any(r["ad_id"]==adid for r in rows):
   rows.append({"ad_id":adid,"name":name,"code":name.split(" · ")[0],"group":group,
    "status":"unknown","impressions":0,"link_clicks":0,"reach":0,"landing_page_views":0 if campaign in ("mapa_criterio_t04_202612","mapa_criterio_t05_br_202612","mapa_criterio_t05_latam_202612","ads202") or campaign.startswith("meta_") else None,
    "spend":0.0,"ctr":0.0,"cpc":None})
 return {
  "available":True,"source_mode":"meta_api","granularity":"ads","campaign":campaign,"campaign_id":campaign_id,
  "source_file":None,"source_modified_at":now.isoformat(),
  "report_start":start,"report_end":now.strftime("%Y-%m-%d"),
  "range_text":datetime.fromisoformat(start).strftime("%d/%m/%Y")+" a "+now.strftime("%d/%m/%Y"),
  "rows":rows,"imported_rows":len(rows),
  "summary":{"impressions":sum(r["impressions"] for r in rows),
             "link_clicks":sum(r["link_clicks"] for r in rows),
             "spend":round(sum(r["spend"] for r in rows),2),
             "landing_page_views":sum(r["landing_page_views"] for r in rows) if all(r["landing_page_views"] is not None for r in rows) else None},
  "warning":"Meta API: relatório isolado da campanha selecionada; dados podem sofrer atraso de processamento na Meta. Cliques = inline_link_clicks."
 }

def _insights(fetch, token, campaign_id, params, timeout):
 encoded=urlencode(params)
 url="https://graph.facebook.com/"+API_VERSION+"/"+campaign_id+"/insights?"+encoded
 req=Request(url,headers={"Authorization":"Bearer "+token,
             "Accept":"application/json","User-Agent":"UpexFlow-Intelligence-ReadOnly/2.0"})
 with fetch(req,timeout=timeout) as response:
  if getattr(response,"status",200)!=200:
   raise RuntimeError("Meta HTTP status unavailable")
  doc=json.loads(response.read(500000))
 if not isinstance(doc,dict) or not isinstance(doc.get("data"),list):
  raise ValueError("Unexpected Meta Insights shape")
 if doc.get("paging",{}).get("next"):
  raise RuntimeError("Partial Meta report")
 return doc

def _optional_insights(fetch, token, campaign_id, params):
 try:
  return _insights(fetch, token, campaign_id, params, 6)
 except (OSError,ValueError,RuntimeError,HTTPError,URLError,TimeoutError,KeyError,TypeError):
  return None

def enrich_details(result, campaign_doc, daily_doc):
 """Keep optional insights unavailable unless they match the ad report.
 Campaign reach is deduplicated by Meta; never sum individual ad reach.
 Missing or inconsistent responses cannot masquerade as zero.
 """
 result["campaign_reach"]=None
 result["daily_impressions"]=None
 expected=result["summary"]["impressions"]
 try:
  rows=(campaign_doc or {}).get("data",[])
  if len(rows)==1:
   row=rows[0]
   if str(row.get("campaign_id",""))==result["campaign_id"] and all(k in row and row[k] is not None for k in ("impressions","reach")):
    impressions=_parse_number(row["impressions"],int)
    reach=_parse_number(row["reach"],int)
    if impressions==expected and reach<=impressions:
     result["campaign_reach"]=reach
 except (ValueError,TypeError,KeyError,AttributeError):
  pass
 try:
  allowed={r["ad_id"] for r in result["rows"]}
  dates={}
  seen=set()
  for row in (daily_doc or {}).get("data",[]):
   ad=str(row.get("ad_id",""))
   if ad not in allowed:continue
   day=date.fromisoformat(str(row["date_start"])).isoformat()
   if not result["report_start"]<=day<=result["report_end"]:
    raise ValueError("Daily report outside the selected period")
   if (ad,day) in seen or row.get("impressions") is None:
    raise ValueError("Duplicate or incomplete daily report")
   seen.add((ad,day))
   dates[day]=dates.get(day,0)+_parse_number(row["impressions"],int)
  if dates and sum(dates.values())==expected:
   result["daily_impressions"]=[{"date":day,"impressions":value} for day,value in sorted(dates.items())]
 except (ValueError,TypeError,KeyError,AttributeError):
  pass
 return result

def reconcile_trade_campaign_summary(result, campaign_doc):
 """Use Meta's campaign total when deleted ads disappear from ad-level insights.

 Per-ad rows are preserved as returned, never invented or reassigned. A missing,
 conflicting, or wrong-campaign total is an error rather than a false zero.
 """
 rows=(campaign_doc or {}).get("data")
 if not isinstance(rows,list) or len(rows)!=1:
  raise ValueError("Missing campaign aggregate")
 row=rows[0]
 if not isinstance(row,dict) or str(row.get("campaign_id",""))!=result["campaign_id"] or row.get("impressions") is None:
  raise ValueError("Mismatched or incomplete campaign aggregate")
 impressions=_parse_number(row["impressions"],int)
 clicks=_parse_number(row.get("inline_link_clicks",0),int)
 spend=round(_parse_number(row.get("spend",0),float),2)
 known=result["summary"]
 if impressions<known["impressions"] or clicks<known["link_clicks"] or spend+0.011<known["spend"]:
  raise ValueError("Campaign aggregate conflicts with ad report")
 incomplete=(impressions!=known["impressions"] or clicks!=known["link_clicks"] or abs(spend-known["spend"])>0.011)
 actions=row.get("actions")
 lpv=None
 if isinstance(actions,list):
  values=[a for a in actions if isinstance(a,dict) and a.get("action_type")=="landing_page_view"]
  if len(values)>1:raise ValueError("Duplicate campaign LPV action")
  lpv=_parse_number(values[0].get("value"),int) if values else 0
 elif impressions==0:lpv=0
 known.update(impressions=impressions,link_clicks=clicks,spend=spend,landing_page_views=lpv)
 result["summary_scope"]="campaign"
 result["ad_breakdown_complete"]=not incomplete
 try:
  reach=_parse_number(row["reach"],int)
  result["campaign_reach"]=reach if reach<=impressions else None
 except (ValueError,KeyError,TypeError):
  result["campaign_reach"]=None
 if result.get("daily_impressions") and sum(x["impressions"] for x in result["daily_impressions"])!=impressions:
  result["daily_impressions"]=None
 if incomplete:
  result["warning"]+=" Totais oficiais da campanha incluem anuncios excluidos ou nao presentes no detalhamento; sem atribuir valores a criativos desconhecidos."
 return result

def report(fetch=urlopen,clock=time.monotonic,force=False,campaign="mapa_criterio_v2_202612"):
 if campaign not in CAMPAIGNS:return {"available":False,"reason":"unknown_campaign"}
 return _report(fetch,clock,force,campaign,CAMPAIGNS[campaign],"MAPA")

def trade_report(fetch=urlopen,clock=time.monotonic,force=False):
 from portfolio_scope import SCOPES
 scope=SCOPES["ads202"]
 config=(scope.campaign_id,{scope.ad_ids[0]:"C01 · Controle do trade"},"2026-12-08","Vendas ADS202")
 return _report(fetch,clock,force,scope.campaign_key,config,"TRADE")

def _report(fetch,clock,force,campaign,config,prefix):
 campaign_id,ads,start,group=config
 path=os.environ.get(prefix+"_META_TOKEN_FILE","").strip()
 env_token=os.environ.get(prefix+"_META_ACCESS_TOKEN","").strip()
 if not path and not env_token:return {"available":False,"source_mode":"meta_api","reason":"authorization_required",
                     "warning":"Meta Marketing API não autorizada. É necessário token ads_read para esta conta."}
 with LOCK:
  cache_key=(prefix,campaign_id,campaign,tuple(sorted(ads.items())),start)
  cached=STATE.get(cache_key)
  if not force and cached and clock()<cached["until"]:
   return cached["payload"]
 try:
  if env_token:
   token=env_token
  else:
   location=Path(path)
   if not location.is_file() or location.stat().st_size>4096:
    raise ValueError("Meta token file missing or invalid")
   token=location.read_text(encoding="utf-8").strip()
  if len(token)<30 or any(ch.isspace() for ch in token):
   raise ValueError("Invalid Meta authorization credential")
  now=datetime.now(BRT)
  common={"time_range":json.dumps({"since":start,"until":now.strftime("%Y-%m-%d")})}
  by_ad={**common,"level":"ad","fields":"ad_id,impressions,inline_link_clicks,reach,spend","limit":"100"}
  if campaign in ("mapa_criterio_t04_202612","mapa_criterio_t05_br_202612","mapa_criterio_t05_latam_202612","ads202") or campaign.startswith("meta_"):by_ad["fields"]+=",actions"
  unique={**common,"level":"campaign","fields":"campaign_id,impressions,reach","limit":"10"}
  if prefix=="TRADE":unique["fields"]+=",spend,inline_link_clicks,actions"
  daily={**common,"level":"ad","fields":"ad_id,date_start,impressions","time_increment":"1","limit":"500"}
  # For Trade the authoritative campaign aggregate is mandatory. Deleted ads
  # may disappear from the ad-level response without erasing their historical spend.
  # MAPA retains its existing ad-first behavior.
  with ThreadPoolExecutor(max_workers=3) as pool:
   if prefix=="TRADE":
    primary=pool.submit(_insights,fetch,token,campaign_id,unique,15)
    ads_future=pool.submit(_optional_insights,fetch,token,campaign_id,by_ad)
    daily_future=pool.submit(_optional_insights,fetch,token,campaign_id,daily)
    campaign_doc=primary.result()
    result=normalize(ads_future.result() or {"data":[]},now=now,campaign=campaign,scope_config=config)
    enrich_details(result,campaign_doc,daily_future.result())
    reconcile_trade_campaign_summary(result,campaign_doc)
   else:
    primary=pool.submit(_insights,fetch,token,campaign_id,by_ad,15)
    reach_future=pool.submit(_optional_insights,fetch,token,campaign_id,unique)
    daily_future=pool.submit(_optional_insights,fetch,token,campaign_id,daily)
    result=normalize(primary.result(),now=now,campaign=campaign,scope_config=config)
    enrich_details(result,reach_future.result(),daily_future.result())
 except (OSError,ValueError,RuntimeError,HTTPError,URLError,TimeoutError,KeyError) as exc:
  # Never disclose request URLs, credentials, response bodies or buyer details.
  return {"available":False,"source_mode":"meta_api","reason":"read_failed",
          "warning":"Consulta oficial da Meta indisponível ("+type(exc).__name__+"). Verifique acesso ads_read."}
 with LOCK:
  STATE[cache_key]={"payload":result,"until":clock()+90}
 return result

def catalog_report(product,row,fetch=urlopen,clock=time.monotonic,force=False):
 # Date and IDs originate only from verified catalog.
 start=date.fromisoformat(row["start"]).isoformat()
 ads={a["id"]:a["name"] for a in row["ads"]}
 if not ads:return {"available":False,"reason":"no_verified_ads"}
 return _report(fetch,clock,force,"meta_"+row["id"],(row["id"],ads,start,row["name"]),product["prefix"])
