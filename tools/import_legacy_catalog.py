"""One-way, idempotent LEGACY catalog import to the isolated Intelligence database.

Reads owned internal legacy service only; never edits Meta, Hotmart, n8n, Desk
or the legacy container/database. Requires DATABASE_URL in the new container.
No passwords or access tokens are printed.
"""
import os
import json
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from datetime import datetime
import psycopg

BASE = os.getenv("LEGACY_READ_URL", "http://ai-hub_upexflow-intelligence:8080")
HOST = os.getenv("LEGACY_READ_HOST", "intelligence.upexflow.com")
DSN = os.environ["DATABASE_URL"]
CATALOGS = [
    ("upexflow", "1626300369207995", "mapa", "9097865"),
    ("leonardo-cunha", "350666871461151", "trade-em-numeros", "4083679"),
    ("leonardo-cunha", "350666871461151", "travessas-que-encantam", "9229361"),
]

def fetch(portfolio, product):
    route = "/api/catalog?" + urlencode({"portfolio": portfolio, "product": product})
    request = Request(BASE.rstrip("/") + route, headers={"Host": HOST, "Accept": "application/json"})
    with urlopen(request, timeout=15) as response:
        if response.status != 200:
            raise RuntimeError("legacy_source_unavailable")
        raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError("catalog_payload_too_large")
        doc = json.loads(raw)
        if not isinstance(doc, dict) or doc.get("portfolio_id") != portfolio or doc.get("product_key") != product:
            raise ValueError("catalog_scope_mismatch")
        return doc

def sync_catalogs():
    docs = [(portfolio, legacy_id, product, hotmart, fetch(legacy_id, product))
            for portfolio, legacy_id, product, hotmart in CATALOGS]
    if any(d.get("status") != "current" for _,_,_,_,d in docs):
        raise RuntimeError("catalog_not_current; nothing imported")
    totals = {"products": 0, "campaigns": 0, "skipped": 0}
    with psycopg.connect(DSN) as connection:
        with connection.cursor() as cursor:
            for portfolio, legacy_id, product, hotmart, doc in docs:
                cursor.execute("SELECT id FROM core.portfolios WHERE slug=%s", (portfolio,))
                found = cursor.fetchone()
                if not found:
                    raise RuntimeError("portfolio_missing:" + portfolio)
                portfolio_pk = found[0]
                cursor.execute("UPDATE core.portfolios SET legacy_portfolio_id=%s WHERE id=%s",
                               (legacy_id, portfolio_pk))
                cursor.execute("""
                    INSERT INTO core.products(portfolio_id,name,slug,hotmart_product_id,legacy_product_key)
                    VALUES (%s,%s,%s,%s,%s)
                    ON CONFLICT(portfolio_id,slug) DO UPDATE
                    SET hotmart_product_id=EXCLUDED.hotmart_product_id,
                        legacy_product_key=EXCLUDED.legacy_product_key
                    RETURNING id
                """, (portfolio_pk, str(doc.get("product_name") or product)[:150], product, hotmart, product))
                product_pk = cursor.fetchone()[0]
                totals["products"] += 1
                for row in doc.get("campaigns", []):
                    if row.get("association") != "destination_verified":
                        totals["skipped"] += 1
                        continue
                    campaign_id = str(row.get("id") or "")
                    if not campaign_id.isdecimal() or len(campaign_id) > 30:
                        totals["skipped"] += 1
                        continue
                    observed = doc.get("synced_at")
                    parsed = datetime.fromisoformat(observed) if observed else None
                    cursor.execute("""
                        INSERT INTO marketing.campaigns
                        (product_id,name,external_id,source,medium,meta_campaign_id,
                         hotmart_product_id,status,market,legacy_status,association_status,
                         legacy_catalog_synced_at,legacy_ads_count)
                        VALUES (%s,%s,%s,'meta','paid',%s,%s,'catalog_imported',%s,%s,%s,%s,%s)
                        ON CONFLICT (product_id,external_id) DO UPDATE
                        SET market=EXCLUDED.market,
                            legacy_status=EXCLUDED.legacy_status,
                            association_status=EXCLUDED.association_status,
                            legacy_catalog_synced_at=EXCLUDED.legacy_catalog_synced_at,
                            legacy_ads_count=EXCLUDED.legacy_ads_count
                    """, (product_pk,str(row.get("name") or campaign_id)[:150],campaign_id,
                          campaign_id,hotmart,str(row.get("market") or "")[:60],
                          str(row.get("status") or "")[:60],
                          "destination_verified",parsed,len(row.get("ads") or [])))
                    totals["campaigns"] += 1
    return totals

if __name__ == "__main__":
    print(json.dumps(sync_catalogs(), sort_keys=True))
