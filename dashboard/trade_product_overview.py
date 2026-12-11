"""Read-only Trade product-level view. Never attributes organic journeys to paid ads."""
from psycopg2.extras import RealDictCursor
from campaign_scope import _query_campaign

ORIGIN = "tn_vitrine"
PRODUCT_ID = 4083679

def query(connect, since, days):
    if days not in (1, 3, 7, 14) or since.tzinfo is None:
        raise ValueError("Invalid Trade product window")
    conn = connect()
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout = '4500ms'")
            cur.execute("""
            WITH sessions AS (
              SELECT visit_id,
                     MIN(happened_at) AS started_at,
                     MAX(NULLIF(channel,'')) AS channel,
                     MAX((event='page_view')::int) AS arrived,
                     MAX((event='offer_click')::int) AS offer_click,
                     MAX((event='offer_click' AND slot='barra_fixa')::int) AS fixed_offer_click,
                     MAX((event='checkout_click')::int) AS checkout_click,
                     COALESCE(MAX(scroll_percent),0)::int AS max_scroll
              FROM public.analytics_events
              WHERE campaign = %s
                AND happened_at >= GREATEST(%s::timestamptz, NOW()-(%s::int * INTERVAL '1 day'))
              GROUP BY visit_id
            )
            SELECT
              COUNT(*)::int AS visits,
              COALESCE(SUM(offer_click),0)::int AS offer_click,
              COALESCE(SUM(fixed_offer_click),0)::int AS fixed_offer_click,
              COALESCE(SUM(checkout_click),0)::int AS checkout_click,
              COALESCE(ROUND(AVG(max_scroll),1),0)::float AS avg_scroll,
              COALESCE(MAX(max_scroll),0)::int AS max_scroll,
              COALESCE(SUM((max_scroll>=5)::int),0)::int AS scroll_5,
              COALESCE(SUM((max_scroll>=10)::int),0)::int AS scroll_10,
              COALESCE(SUM((max_scroll>=25)::int),0)::int AS scroll_25,
              COALESCE(SUM((max_scroll>=30)::int),0)::int AS scroll_30,
              COALESCE(SUM((max_scroll>=40)::int),0)::int AS scroll_40,
              COALESCE(SUM((max_scroll>=50)::int),0)::int AS scroll_50,
              COALESCE(SUM((max_scroll>=75)::int),0)::int AS scroll_75,
              COALESCE(SUM((max_scroll>=90)::int),0)::int AS scroll_90,
              COALESCE(SUM((max_scroll>=100)::int),0)::int AS scroll_100,
              COALESCE(SUM((CASE WHEN fixed_offer_click=1 AND max_scroll>=50 THEN 1 ELSE 0 END)),0)::int AS fixed_reached_50,
              TO_CHAR(MAX(started_at) FILTER (WHERE checkout_click=1) AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI') AS last_checkout_brt
            FROM sessions WHERE arrived=1
            """, (ORIGIN, since, days))
            organic_summary = dict(cur.fetchone())
            cur.execute("""
            WITH sessions AS (
              SELECT visit_id, MIN(happened_at) AS started_at,
                     MAX(NULLIF(channel,'')) AS channel,
                     MAX((event='page_view')::int) AS arrived,
                     MAX((event='offer_click')::int) AS offer_click,
                     MAX((event='offer_click' AND slot='barra_fixa')::int) AS fixed_offer_click,
                     MAX((event='checkout_click')::int) AS checkout_click,
                     COALESCE(MAX(scroll_percent),0)::int AS max_scroll
              FROM public.analytics_events
              WHERE campaign=%s AND happened_at>=GREATEST(%s::timestamptz,NOW()-(%s::int * INTERVAL '1 day'))
              GROUP BY visit_id
            )
            SELECT TO_CHAR(started_at AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI') AS time_brt,
                   COALESCE(channel,'orgânico') AS channel,
                   max_scroll, fixed_offer_click, offer_click, checkout_click
            FROM sessions WHERE arrived=1 ORDER BY started_at DESC LIMIT 8
            """, (ORIGIN, since, days))
            organic_recent = [dict(x) for x in cur.fetchall()]
            cur.execute("""
            SELECT
                COUNT(DISTINCT transaction_hash) FILTER (WHERE event_type='PURCHASE_APPROVED')::int AS approved_transactions,
                COUNT(*) FILTER (WHERE event_type='PURCHASE_APPROVED')::int AS approved_notifications,
                COUNT(DISTINCT transaction_hash) FILTER (
                  WHERE event_type='PURCHASE_APPROVED' AND NULLIF(xcod,'') IS NULL
                )::int AS approved_without_xcod,
                COUNT(*) FILTER (WHERE event_type='PURCHASE_BILLET_PRINTED')::int AS payment_created_notifications,
                TO_CHAR(MAX(occurred_at) FILTER (WHERE event_type='PURCHASE_APPROVED')
                  AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI') AS last_approved_brt
            FROM public.analytics_hotmart_events
            WHERE product_id=ANY(%s::bigint[])
              AND occurred_at>=GREATEST(%s::timestamptz,NOW()-(%s::int * INTERVAL '1 day'))
            """, ([4083679,9217099,9217282], since, days))
            commerce = dict(cur.fetchone())
        conn.commit()
        # Reuse the established, chronologically ordered conversion radar and
        # page_view-backed visit aggregation for these TWO verified non-paid scopes.
        # Empty xcodes block transactional attribution (approved orders stay
        # separately in hotmart product totals).
        def scoped_journey(campaign):
            data = _query_campaign(
                campaign, since, days, [], PRODUCT_ID, connect
            )
            data.pop("visit_events", None)
            data["recent_visits"] = [
                {k: v for k, v in row.items() if k != "visit_id"}
                for row in data["recent_visits"]
            ]
            data["independent_of_paid_campaign"] = True
            data["source_scope"] = (
                "trade_product_all_measured" if campaign == "__trade_all__"
                else "organic_vitrine_only" if campaign == ORIGIN
                else "unattributed_site_only"
            )
            return data
        all_journey = scoped_journey("__trade_all__")
        organic_journey = scoped_journey(ORIGIN)
        direct_journey = scoped_journey("")
        return {
            "available": True,
            "scope": "trade_product_all_origins",
            "independent_of_paid_campaign": True,
            "all_analytics": all_journey,
            "organic_analytics": organic_journey,
            "direct_analytics": direct_journey,
            "organic": {
                "available": True,
                "scope": "organic_vitrine_only",
                "campaign": ORIGIN,
                "independent_of_paid_campaign": True,
                "summary": organic_summary,
                "recent": organic_recent,
                "window_days": days,
            },
            "hotmart": commerce,
            "window_days": days,
            "note": "Approved webhook notifications do not confirm buyer access or campaign attribution.",
        }
    finally:
        conn.close()
