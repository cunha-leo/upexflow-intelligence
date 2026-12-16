"""Native read-only Intelligence analytics over the isolated PostgreSQL data.

Never converts Hotmart notifications to unique purchases. Historical snapshots
are labeled stale and are never represented as real-time tracking.
"""
from datetime import datetime, timezone
from urllib.parse import parse_qs

VALID_DAYS = frozenset({1,3,7,14,30})


def _parameter(query):
    qs=parse_qs(query,keep_blank_values=True)
    try:
        days=int(qs.get("days",["7"])[0])
        if days not in VALID_DAYS:
            raise ValueError
        raw=qs.get("campaign_id",[""])[0]
        campaign_id=int(raw) if raw else None
        if campaign_id is not None and not 1<=campaign_id<=2147483647:
            raise ValueError
    except (ValueError,TypeError):
        raise ValueError("invalid_filters")
    return days,campaign_id


def native(days,campaign_id,db):
    rows=db("""SELECT c.id AS campaign_id,c.name,c.external_id,
                  p.name AS product,f.name AS portfolio,
                  COUNT(e.event_id)::int AS event_count,
                  COUNT(DISTINCT e.session_id) FILTER(WHERE e.event_type='page_view')::int AS observed_visits,
                  COUNT(DISTINCT e.session_id) FILTER(WHERE e.event_type='cta_click')::int AS cta_visits,
                  COUNT(DISTINCT e.session_id) FILTER(WHERE e.event_type='checkout_click')::int AS checkout_visits,
                  COUNT(e.event_id) FILTER(WHERE e.event_type='purchase_confirmed')::int AS purchase_event_notifications,
                  MAX(e.occurred_at) AS last_event
               FROM marketing.campaigns c
               JOIN core.products p ON p.id=c.product_id
               JOIN core.portfolios f ON f.id=p.portfolio_id
               LEFT JOIN marketing.tracking_events e ON e.campaign_id=c.id
                 AND e.occurred_at>=NOW() - (%s::integer * interval '1 day')
               WHERE (%s::bigint IS NULL OR c.id=%s::bigint)
               GROUP BY c.id,c.name,c.external_id,p.name,f.name
               ORDER BY event_count DESC,c.id ASC LIMIT 100""",
            (days,campaign_id,campaign_id))
    return {"source":"native_tracking_events","window_days":days,
            "tracking_live":True,"commercial_purchase_verification":"not_implemented",
            "warning":"Evento purchase_confirmed não comprova compra única; reconciliação Hotmart pendente.",
            "campaigns":rows}


def snapshots(days,campaign_id,db):
    rows=db("""SELECT h.campaign_key,h.window_days,h.generated_at,h.saved_at,
                      h.summary,h.by_day,h.radar
               FROM marketing.legacy_scope_snapshots h
               WHERE h.window_days=%s
                 AND (%s::bigint IS NULL OR EXISTS(
                    SELECT 1 FROM marketing.campaigns c
                    WHERE c.id=%s::bigint AND
                         (c.external_id=h.campaign_key OR c.utm_campaign=h.campaign_key)))
               ORDER BY h.saved_at DESC NULLS LAST,h.id DESC LIMIT 100""",
            (days,campaign_id,campaign_id))
    now=datetime.now(timezone.utc)
    safe=[]
    for row in rows:
        r=dict(row)
        at=r.get("saved_at") or r.get("generated_at")
        if isinstance(at,datetime):
            if at.tzinfo is None:
                at=at.replace(tzinfo=timezone.utc)
            r["age_hours"]=round(max(0,(now-at).total_seconds())/3600,1)
        else:
            r["age_hours"]=None
        r["snapshot_only"]=True
        safe.append(r)
    return {"source":"sanitized_legacy_snapshots","live":False,
            "window_days":days,"count":len(safe),"items":safe,
            "warning":"Histórico agregado importado; não corresponde a atualização em tempo real."}


def quality(db):
    rows=db("""SELECT
        (SELECT COUNT(*) FROM core.portfolios)::int AS portfolios,
        (SELECT COUNT(*) FROM core.products)::int AS products,
        (SELECT COUNT(*) FROM marketing.campaigns)::int AS campaigns,
        (SELECT COUNT(*) FROM marketing.tracking_events)::int AS native_events,
        (SELECT COUNT(*) FROM marketing.legacy_scope_snapshots)::int AS historical_snapshots,
        (SELECT MAX(saved_at) FROM marketing.legacy_scope_snapshots) AS newest_legacy_snapshot,
        (SELECT MAX(occurred_at) FROM marketing.tracking_events) AS newest_native_event""")
    totals=rows[0]
    return {"source":"intelligence_db","registry":totals,
            "quality_flags":{
                "catalog":"imported_unreconciled",
                "historical_analytics":"stored_snapshot_not_live",
                "native_landing_ingestion":"not_verified",
                "meta_external_sync":"not_verified",
                "hotmart_unique_purchases":"not_verified",
                "cart_recovery":"managed_by_existing_n8n",
                "security_gateway":"not_verified",
                "legacy_cutover":"blocked_until_parity"
            }}


def get(path,query,db):
    if path=="/api/insights/quality":
        return 200,quality(db)
    if path not in ("/api/insights/native","/api/insights/snapshots"):
        return None
    try:
        days,campaign_id=_parameter(query)
    except ValueError:
        return 400,{"error":"invalid_filters"}
    if path.endswith("/native"):
        return 200,native(days,campaign_id,db)
    return 200,snapshots(days,campaign_id,db)
