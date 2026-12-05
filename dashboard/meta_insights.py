"""UpexFlow Intelligence Meta Ads Insights — read-only server integration.
Never logs or returns the access token. Use a masked server environment secret or mounted secret file.
"""
from datetime import datetime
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
CAMPAIGNS={"mapa_criterio_v2_202612":(CAMPAIGN,KNOWN_ADS,"2026-12-03","Vendas T02"),"mapa_criterio_t03_202612":(T03_CAMPAIGN,T03_ADS,"2026-12-04","Alcance")}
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

def normalize(data,now=None,campaign="mapa_criterio_v2_202612"):
 campaign_id,ads,start,group=CAMPAIGNS[campaign]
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
  rows.append({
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
    "status":"unknown","impressions":0,"link_clicks":0,"reach":0,
    "spend":0.0,"ctr":0.0,"cpc":None})
 return {
  "available":True,"source_mode":"meta_api","granularity":"ads","campaign":campaign,"campaign_id":campaign_id,
  "source_file":None,"source_modified_at":now.isoformat(),
  "report_start":start,"report_end":now.strftime("%Y-%m-%d"),
  "range_text":datetime.fromisoformat(start).strftime("%d/%m/%Y")+" a "+now.strftime("%d/%m/%Y"),
  "rows":rows,"imported_rows":len(rows),
  "summary":{"impressions":sum(r["impressions"] for r in rows),
             "link_clicks":sum(r["link_clicks"] for r in rows),
             "spend":round(sum(r["spend"] for r in rows),2)},
  "warning":"Meta API: relatório isolado da campanha selecionada; dados podem sofrer atraso de processamento na Meta. Cliques = inline_link_clicks."
 }

def report(fetch=urlopen,clock=time.monotonic,force=False,campaign="mapa_criterio_v2_202612"):
 if campaign not in CAMPAIGNS:return {"available":False,"reason":"unknown_campaign"}
 campaign_id,ads,start,group=CAMPAIGNS[campaign]
 path=os.environ.get("MAPA_META_TOKEN_FILE","").strip()
 env_token=os.environ.get("MAPA_META_ACCESS_TOKEN","").strip()
 if not path and not env_token:return {"available":False,"source_mode":"meta_api","reason":"authorization_required",
                     "warning":"Meta Marketing API não autorizada. É necessário token ads_read para esta conta."}
 with LOCK:
  cached=STATE.get(campaign)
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
  params=urlencode({
   "level":"ad",
   "fields":"ad_id,impressions,inline_link_clicks,reach,spend",
   "time_range":json.dumps({"since":start,"until":now.strftime("%Y-%m-%d")}),
   "limit":"100",
  })
  url="https://graph.facebook.com/"+API_VERSION+"/"+campaign_id+"/insights?"+params
  req=Request(url,headers={"Authorization":"Bearer "+token,
            "Accept":"application/json","User-Agent":"MAPA-Intelligence-ReadOnly/1.0"})
  with fetch(req,timeout=15) as response:
   if getattr(response,"status",200)!=200:
    raise RuntimeError("Meta HTTP status unavailable")
   raw=response.read(200000)
  doc=json.loads(raw)
  if doc.get("paging",{}).get("next"):
   raise RuntimeError("Meta paginated beyond expected campaign ads; refusing partial campaign totals")
  result=normalize(doc,now=now,campaign=campaign)
 except (OSError,ValueError,RuntimeError,HTTPError,URLError,TimeoutError,KeyError) as exc:
  # Never disclose request URLs, credentials, response bodies or buyer details.
  return {"available":False,"source_mode":"meta_api","reason":"read_failed",
          "warning":"Consulta oficial da Meta indisponível ("+type(exc).__name__+"). Verifique acesso ads_read."}
 with LOCK:
  STATE[campaign]={"payload":result,"until":clock()+90}
 return result
