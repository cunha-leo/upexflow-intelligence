"""Native read-only dashboard for privacy-safe aggregates imported from production sources.

This does not claim streaming ingestion: 'synced_at' is retained for freshness.
"""
from urllib.parse import parse_qs
import re


def get(path,query,db):
    if path!="/api/insights/source-daily":
        return None
    qs=parse_qs(query)
    try:
        days=int(qs.get("days",["7"])[0])
        if days not in (1,3,7,14,30):
            raise ValueError
        campaign=qs.get("campaign",[""])[0]
        if campaign and not re.fullmatch(r"[A-Za-z0-9_.-]{1,100}",campaign):
            raise ValueError
    except (ValueError,TypeError):
        return 400,{"error":"invalid_filters"}
    rows=db("""SELECT source_db,campaign_key,event_day,page_view_visits,cta_visits,
                    checkout_visits,scroll_25_visits,app_interest_visits,events_total,
                    max_event_at,synced_at
               FROM marketing.external_daily_aggregates
               WHERE event_day >= (now() AT TIME ZONE 'America/Sao_Paulo')::date - %s::integer
                 AND (%s::text='' OR campaign_key=%s::text)
               ORDER BY event_day DESC,events_total DESC LIMIT 250""",
            (days,campaign,campaign))
    return 200,{"source":"source_database_aggregated_copy","live":False,"days":days,
                "contains_visit_identifiers":False,"count":len(rows),"items":rows,
                "note":"Dados extraídos por agregação read-only da origem; atualização somente no último sync."}
