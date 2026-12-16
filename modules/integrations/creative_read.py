"""Sanitized read-only access to creative assets and experiments while migrating.

This adapter never copies credentials or customer data. The legacy Intelligence
is still required: the response includes source labeling and cannot be counted
as a cutover-ready native integration.
"""
import re
from urllib.parse import parse_qs,urlencode
from . import legacy_read

ALLOWED_WINDOWS={1,3,7,14}
ALLOW_FIELDS=frozenset({"impressions","link_clicks","spend","ctr","cpc","reach",
                        "landing_page_views","clicks","views"})
VALID=re.compile(r"^[A-Za-z0-9_.-]{3,100}$")


def _number_metrics(value):
    if not isinstance(value,dict):
        return {}
    return {k:v for k,v in value.items()
            if k in ALLOW_FIELDS and type(v) in (int,float) and 0<=v<1e13}


def _safe_text(value,max_len=200):
    return str(value or "")[:max_len]


def get(path,query,db):
    if path not in ("/api/operations/creatives",
                    "/api/operations/experiments",
                    "/api/operations/lab"):
        return None
    qs=parse_qs(query)
    campaign=qs.get("campaign",[""])[0]
    if not VALID.fullmatch(campaign):
        return 400,{"error":"invalid_campaign"}
    try:
        days=int(qs.get("days",["3"])[0])
        if days not in ALLOWED_WINDOWS:
            raise ValueError
    except (TypeError,ValueError):
        return 400,{"error":"invalid_days"}
    permitted=db("""SELECT campaign_key FROM marketing.legacy_scope_snapshots
                    WHERE campaign_key=%s LIMIT 1""",(campaign,))
    if not permitted:
        return 404,{"error":"campaign_not_in_historical_catalog"}
    route={
        "/api/operations/creatives":"/api/creative-library",
        "/api/operations/experiments":"/api/experiment-journal",
        "/api/operations/lab":"/api/campaign-lab"
    }[path]+"?"+urlencode({"campaign":campaign,"days":days})
    try:
        doc=legacy_read._fetch(route)
    except (OSError,RuntimeError,ValueError,TimeoutError):
        return 200,{"source":"legacy_read_bridge","legacy_required":True,
                    "state":"unavailable","campaign":campaign,"rows":[]}
    if not isinstance(doc,dict):
        return 502,{"error":"invalid_legacy_response"}
    rows=doc.get("rows") if path!="/api/operations/lab" else doc.get("campaigns")
    rows=rows if isinstance(rows,list) else []
    safe=[]
    for item in rows[:25]:
        if not isinstance(item,dict):
            continue
        if path=="/api/operations/creatives":
            safe.append({
                "ad_id":_safe_text(item.get("ad_id"),30),
                "name":_safe_text(item.get("name")),
                "state":_safe_text(item.get("state"),40),
                "format":_safe_text(item.get("format"),60),
                "effective_status":_safe_text(item.get("effective_status"),50),
                "title":_safe_text(item.get("title")),
                "thumbnail_available":item.get("thumbnail_available") is True,
                "metrics":_number_metrics(item.get("metrics"))
            })
        elif path=="/api/operations/experiments":
            safe.append({
                "id":_safe_text(item.get("id"),60),
                "state":_safe_text(item.get("state"),50),
                "hypothesis":_safe_text(item.get("hypothesis"),300),
                "result":_safe_text(item.get("result"),300)
            })
        else:
            safe.append({
                "key":_safe_text(item.get("key"),100),
                "label":_safe_text(item.get("label")),
                "performance":_number_metrics(item.get("performance"))
            })
    return 200,{"source":"legacy_read_bridge","legacy_required":True,
                "state":_safe_text(doc.get("state"),50),
                "campaign":campaign,"rows":safe,
                "warning":"Consulta legada filtrada. Ainda nao representa migracao nativa."}
