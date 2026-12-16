"""Marketing routes, contracts and preflight, isolated from core handlers."""
import re
from .contract import safe_https, tracking_contract, preflight, DEFAULT_EVENTS, ALLOWED_EVENTS


def get(path, db):
    if path == "/api/campaigns":
        return 200, db("""SELECT id,product_id,name,external_id,source,medium,landing_url,checkout_url,
                        meta_campaign_id,hotmart_product_id,hotmart_offer_id,utm_campaign,status,events_enabled,
                        market,legacy_status,association_status,legacy_ads_count,legacy_catalog_synced_at
                        FROM marketing.campaigns ORDER BY id DESC""")
    match = re.fullmatch(r"/api/campaigns/([1-9][0-9]*)/(tracking|preflight)", path)
    if not match:
        return None
    rows = db("""SELECT c.id,c.external_id,c.source,c.medium,c.events_enabled,c.landing_url,
                 c.checkout_url,c.meta_campaign_id,c.hotmart_product_id,c.hotmart_offer_id,c.utm_campaign,
                 p.slug AS product,f.slug AS portfolio FROM marketing.campaigns c
                 JOIN core.products p ON p.id=c.product_id
                 JOIN core.portfolios f ON f.id=p.portfolio_id WHERE c.id=%s""", (int(match.group(1)),))
    if not rows:
        return 404, {"error": "campaign_not_found"}
    return 200, preflight(rows[0]) if match.group(2) == "preflight" else tracking_contract(rows[0])


def post(path, data, db):
    if path != "/api/campaigns":
        return None
    name = data.get("name")
    if not isinstance(name, str) or not 2 <= len(name.strip()) <= 150:
        return 400, {"error": "invalid_name"}
    external_id = str(data.get("external_id","")).strip()
    source = str(data.get("source","meta")).strip()
    if not 1 <= len(external_id) <= 100 or source not in ("meta","google","organic"):
        return 400, {"error": "invalid_campaign"}
    landing = data.get("landing_url","")
    checkout = data.get("checkout_url","")
    if not isinstance(landing,str) or not isinstance(checkout,str) or not safe_https(landing) or not safe_https(checkout):
        return 400, {"error": "invalid_https_url"}
    meta_id = str(data.get("meta_campaign_id","")).strip()
    hotmart_id = str(data.get("hotmart_product_id","")).strip()
    offer_id = str(data.get("hotmart_offer_id","")).strip()
    utm = str(data.get("utm_campaign","")).strip()
    events = data.get("events_enabled", DEFAULT_EVENTS)
    if not isinstance(events,list) or not events or len(events)>5 or any(not isinstance(e,str) or e not in ALLOWED_EVENTS for e in events) or len(set(events))!=len(events):
        return 400, {"error":"invalid_events_enabled"}
    if any(len(v)>100 for v in (meta_id,hotmart_id,offer_id,utm)):
        return 400, {"error":"identifier_too_long"}
    rows = db("""INSERT INTO marketing.campaigns(product_id,name,external_id,source,medium,
                 landing_url,checkout_url,meta_campaign_id,hotmart_product_id,hotmart_offer_id,utm_campaign,events_enabled)
                 VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,name,external_id""",
              (int(data["product_id"]),name.strip(),external_id,source,
               "organic" if source=="organic" else "paid",landing,checkout,meta_id,hotmart_id,offer_id,utm,events))
    return 201, rows[0]


# Only configuration metadata can be edited. No actions are sent to Meta or Hotmart.
EDITABLE_FIELDS = frozenset({
    "name", "landing_url", "checkout_url", "meta_campaign_id",
    "hotmart_product_id", "hotmart_offer_id", "utm_campaign", "events_enabled"
})

def patch(path, data, db):
    match = re.fullmatch(r"/api/campaigns/([1-9][0-9]*)", path)
    if not match:
        return None
    if not isinstance(data, dict) or not data or set(data) - EDITABLE_FIELDS:
        return 400, {"error":"invalid_edit_fields"}
    prepared = {}
    for field, value in data.items():
        if field == "events_enabled":
            if not isinstance(value, list) or not value or len(value)>5 or any(not isinstance(v,str) or v not in ALLOWED_EVENTS for v in value) or len(set(value))!=len(value):
                return 400, {"error":"invalid_events_enabled"}
            prepared[field] = value
        elif field == "name":
            if not isinstance(value, str) or not 2<=len(value.strip())<=150:
                return 400, {"error":"invalid_name"}
            prepared[field] = value.strip()
        elif field in ("landing_url","checkout_url"):
            if not isinstance(value,str) or len(value)>300 or not safe_https(value):
                return 400, {"error":"invalid_https_url"}
            prepared[field] = value
        elif not isinstance(value, str) or len(value)>100:
            return 400, {"error":"invalid_identifier"}
        else:
            prepared[field] = value.strip()
    # Identifiers are whitelisted above; only values are parametrized.
    assignments = ", ".join(field+"=%s" for field in prepared)
    rows = db("UPDATE marketing.campaigns SET "+assignments+
              " WHERE id=%s RETURNING id,product_id,name,external_id,source,medium,landing_url,checkout_url,meta_campaign_id,hotmart_product_id,hotmart_offer_id,utm_campaign,status,events_enabled",
              (*prepared.values(),int(match.group(1))))
    if not rows:
        return 404, {"error":"campaign_not_found"}
    return 200, rows[0]
