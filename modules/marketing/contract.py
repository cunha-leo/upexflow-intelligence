"""Contracts shared by the Marketing module."""
from urllib.parse import urlparse

DEFAULT_EVENTS = ["page_view", "scroll_depth", "cta_click", "checkout_click"]
ALLOWED_EVENTS = set(DEFAULT_EVENTS + ["purchase_confirmed"])

def safe_https(url):
    if not url:
        return True
    try:
        u = urlparse(url)
        return u.scheme == "https" and bool(u.hostname) and not u.username
    except ValueError:
        return False

def tracking_contract(row):
    return {
        "campaign_id": row["id"],
        "portfolio": row["portfolio"],
        "product": row["product"],
        "utm_source": row["source"],
        "utm_medium": row["medium"],
        "utm_campaign": row["utm_campaign"] or row["external_id"],
        "events_enabled": row["events_enabled"],
        "contract_version": "1.0",
        "configured_sources": {
            "meta_campaign": bool(row.get("meta_campaign_id")),
            "hotmart_product": bool(row.get("hotmart_product_id"))
        }
    }

def preflight(row):
    checks = {
        "landing_url": bool(row.get("landing_url")) and safe_https(row["landing_url"]),
        "checkout_url": bool(row.get("checkout_url")) and safe_https(row["checkout_url"]),
        "meta_campaign_id": bool(row.get("meta_campaign_id")) if row["source"] == "meta" else True,
        "hotmart_product_id": bool(row.get("hotmart_product_id")),
        "events_enabled": bool(row.get("events_enabled"))
    }
    return {
        "campaign_id": row["id"],
        "config_complete": all(checks.values()),
        "configuration_checks": checks,
        "external_verification": {
            "meta_pixel": "not_tested",
            "first_party_events": "not_tested",
            "hotmart_webhook": "not_tested",
            "checkout_purchase": "not_tested"
        }
    }
