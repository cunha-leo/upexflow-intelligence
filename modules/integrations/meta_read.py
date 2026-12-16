"""Meta Ads Insights: native, read-only adapter. No writes to Ads Manager.

Only requests an already-registered campaign ID. No arbitrary URL input, bearer
tokens sent in headers only, and no partial report is accepted as complete.
"""
import json
import os
import re
from datetime import datetime,timedelta
from decimal import Decimal,InvalidOperation
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from zoneinfo import ZoneInfo

API_VERSION="v27.0"
DAYS={1,3,7,14,30}
BRT=ZoneInfo("America/Sao_Paulo")


def _token():
    token=os.environ.get("META_READ_ACCESS_TOKEN","").strip()
    path=os.environ.get("META_READ_TOKEN_FILE","").strip()
    if not token and path:
        f=Path(path)
        if not f.is_file() or f.stat().st_size>4096:
            return ""
        token=f.read_text(encoding="utf-8").strip()
    return token


def _number(value,integer=False):
    n=Decimal(str(value or "0"))
    if not n.is_finite() or n<0:
        raise ValueError("invalid_meta_metric")
    if integer:
        if n!=n.to_integral_value():
            raise ValueError("invalid_meta_metric")
        return int(n)
    return n


def normalize(payload,campaign_id,days,now):
    if not isinstance(payload,dict) or not isinstance(payload.get("data"),list):
        raise ValueError("invalid_meta_shape")
    if (payload.get("paging") or {}).get("next"):
        raise ValueError("partial_meta_report")
    rows=[]
    seen=set()
    for item in payload["data"]:
        ad_id=str(item.get("ad_id","")).strip()
        if not re.fullmatch(r"[0-9]{3,30}",ad_id) or ad_id in seen:
            raise ValueError("invalid_or_duplicate_ad_id")
        seen.add(ad_id)
        if item.get("campaign_id") and str(item["campaign_id"])!=campaign_id:
            raise ValueError("wrong_campaign")
        impressions=_number(item.get("impressions"),True)
        clicks=_number(item.get("inline_link_clicks"),True)
        spend=_number(item.get("spend"))
        lpv=None
        if "actions" in item:
            actions=item["actions"]
            if not isinstance(actions,list):
                raise ValueError("invalid_meta_actions")
            vals=[_number(x["value"],True) for x in actions
                  if isinstance(x,dict) and x.get("action_type")=="landing_page_view"]
            if len(vals)>1:
                raise ValueError("duplicate_lpv")
            lpv=vals[0] if vals else 0
        rows.append({"ad_id":ad_id,"name":str(item.get("ad_name") or ad_id)[:160],
                     "impressions":impressions,"link_clicks":clicks,
                     "spend":float(spend),"landing_page_views":lpv,
                     "ctr":round(100*clicks/impressions,2) if impressions else 0.0,
                     "cpc":round(float(spend)/clicks,2) if clicks else None})
    since=(now-timedelta(days=days)).date().isoformat()
    until=(now-timedelta(days=1)).date().isoformat()
    return {"source":"meta_graph_api","native":True,"campaign_id":campaign_id,
            "window_days":days,"since":since,"until":until,
            "ad_count":len(rows),"rows":rows,
            "summary":{"impressions":sum(x["impressions"] for x in rows),
                       "link_clicks":sum(x["link_clicks"] for x in rows),
                       "spend":round(sum(x["spend"] for x in rows),2),
                       "landing_page_views":sum(x["landing_page_views"] for x in rows) if all(x["landing_page_views"] is not None for x in rows) else None},
            "campaign_unique_reach":None,
            "note":"Dados de anuncios da Meta; alcance unico de campanha e compras nao inferidos."}


def get(path,query,db,fetch=urlopen,now=None):
    if path!="/api/integrations/meta":
        return None
    from urllib.parse import parse_qs
    q=parse_qs(query)
    try:
        raw=q.get("campaign_id",[""])[0]
        days=int(q.get("days",["7"])[0])
        if not re.fullmatch(r"[1-9][0-9]{0,8}",raw) or days not in DAYS:
            raise ValueError
        registry_id=int(raw)
    except (ValueError,TypeError):
        return 400,{"error":"invalid_campaign_or_window"}
    rows=db("""SELECT id,meta_campaign_id,name FROM marketing.campaigns
               WHERE id=%s AND source='meta' LIMIT 1""",(registry_id,))
    if not rows:
        return 404,{"error":"meta_campaign_not_registered"}
    meta_id=str(rows[0].get("meta_campaign_id") or "")
    if not re.fullmatch(r"[0-9]{3,30}",meta_id):
        return 200,{"available":False,"reason":"meta_campaign_id_missing",
                    "source":"meta_graph_api","campaign_id":registry_id}
    token=_token()
    if not token:
        return 200,{"available":False,"reason":"meta_read_token_not_configured",
                    "source":"meta_graph_api","campaign_id":registry_id}
    now=now or datetime.now(BRT)
    dates={"since":(now-timedelta(days=days)).date().isoformat(),
           "until":(now-timedelta(days=1)).date().isoformat()}
    params=urlencode({"fields":"ad_id,ad_name,campaign_id,impressions,inline_link_clicks,spend,actions",
                      "level":"ad","limit":"100","time_range":json.dumps(dates,separators=(",",":"))})
    url="https://graph.facebook.com/"+API_VERSION+"/"+meta_id+"/insights?"+params
    req=Request(url,headers={"Authorization":"Bearer "+token,
                             "Accept":"application/json",
                             "User-Agent":"UpexFlow-Intelligence-ReadOnly/2.0"})
    try:
        with fetch(req,timeout=10) as response:
            raw=response.read(750001)
        if len(raw)>750000:
            raise ValueError("too_large")
        result=normalize(json.loads(raw),meta_id,days,now)
        result["registry_campaign_id"]=registry_id
        result["available"]=True
        return 200,result
    except (OSError,TimeoutError,ValueError,KeyError,TypeError,json.JSONDecodeError):
        return 502,{"error":"meta_insights_unavailable","source":"meta_graph_api","available":False}
