"""Temporary read-only adapter to the existing Intelligence.

No POST, no credentials, no browser-visible URLs. Legacy is required for this
bridge: it is NOT parity and must be removed only after native migration.
"""
import json
import os
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

LEGACY_URL = os.environ.get("LEGACY_READ_URL", "http://ai-hub_upexflow-intelligence:8080").rstrip("/")
LEGACY_HOST = os.environ.get("LEGACY_READ_HOST", "intelligence.upexflow.com")
ALLOWED_INTERNAL_NAMES = {"ai-hub_upexflow-intelligence", "upexflow-intelligence"}
ALLOWED_DAYS = {1,3,7,14,30}


def _fetch(route):
    endpoint = urlsplit(LEGACY_URL)
    if endpoint.scheme != "http" or endpoint.hostname not in ALLOWED_INTERNAL_NAMES or endpoint.port != 8080:
        raise ValueError("invalid_internal_service")
    request = Request(LEGACY_URL + route, headers={"Host": LEGACY_HOST, "Accept":"application/json"})
    with urlopen(request, timeout=8) as response:
        if response.status != 200:
            raise RuntimeError("legacy_response_failed")
        payload = response.read(2_000_001)
        if len(payload)>2_000_000:
            raise ValueError("legacy_payload_limit")
        return json.loads(payload)


def _safe_counts(doc):
    """Only aggregate, nonnegative, numeric values; never sessions or visit IDs."""
    if not isinstance(doc,dict):
        return {}
    allowed = {
        "visits","page_views","sessions","cta_clicks","checkout_clicks","purchase_approved",
        "impressions","reach","clicks","spend","revenue","leads","approved",
        "visitors","total_visits","total_sessions","total_clicks","total"
    }
    return {k:v for k,v in doc.items() if k in allowed and type(v) in (int,float) and 0<=v<1e13}


def overview(db, days=3):
    if days not in ALLOWED_DAYS:
        raise ValueError("invalid_window")
    rows = db("""SELECT
               (SELECT COUNT(*) FROM core.portfolios) AS portfolios,
               (SELECT COUNT(*) FROM core.products) AS products,
               (SELECT COUNT(*) FROM marketing.campaigns) AS campaigns,
               (SELECT COUNT(*) FROM marketing.campaigns WHERE upper(legacy_status)='ACTIVE') AS legacy_active,
               (SELECT COUNT(*) FROM marketing.tracking_events) AS events""")
    result = {
        "state":"staging",
        "mode":"legacy_read_bridge",
        "legacy_required":True,
        "window_days":days,
        "registry":rows[0],
        "legacy":{"reachable":False,"meta_available":None,"landing_ok":None,
                  "hotmart_verified":None,"analytics_metrics":{},"generated_at":None},
        "quality":{"new_event_stream":"not_connected","purchases":"not_verified",
                   "legacy_data":"unavailable"},
    }
    try:
        doc=_fetch("/api/overview?days="+str(days))
        analytics=doc.get("analytics") or {}
        result["legacy"]={
            "reachable":True,
            "meta_available":bool((doc.get("meta") or {}).get("available")),
            "landing_ok":bool((doc.get("landing") or {}).get("ok")),
            "hotmart_verified":bool((doc.get("limits") or {}).get("hotmart_external_verified")),
            "analytics_metrics":_safe_counts(analytics.get("summary") or {}),
            "generated_at":doc.get("generated_at"),
        }
        result["quality"]["legacy_data"]="partial" if doc.get("errors") else "reported"
    except (OSError,ValueError,TimeoutError,RuntimeError, json.JSONDecodeError):
        pass
    return result


def diagnostics(days=30):
    if days not in ALLOWED_DAYS:
        raise ValueError("invalid_window")
    try:
        doc=_fetch("/api/diagnostics-summary?days="+str(days))
        return {
            "state":str(doc.get("state") or "unknown")[:40],
            "source":"legacy_read_bridge",
            "legacy_required":True,
            "window_days":days,
            "totals":_safe_counts(doc.get("totals") or {}),
        }
    except (OSError,ValueError,TimeoutError,RuntimeError,json.JSONDecodeError):
        return {"state":"unavailable","source":"legacy_read_bridge","legacy_required":True,
                "window_days":days,"totals":{}}


def get(path, query, db):
    if path not in ("/api/operations/overview","/api/operations/diagnostics"):
        return None
    params=parse_qs(query)
    try:
        days=int(params.get("days",["30" if path.endswith("/diagnostics") else "3"])[0])
    except (ValueError,TypeError):
        return 400,{"error":"invalid_window"}
    if days not in ALLOWED_DAYS:
        return 400,{"error":"invalid_window"}
    return 200, overview(db,days) if path.endswith("/overview") else diagnostics(days)
