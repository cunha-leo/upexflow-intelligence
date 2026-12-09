"""Read-only Trade first-party site diagnostics without Meta campaign attribution.

Shows only visits with empty UTM campaign and an observed page_view. Never merges
this traffic into paid campaign metrics. No visit IDs, IPs or emails are returned.
"""
from psycopg2.extras import RealDictCursor

_SCOPED = """
WITH site_visits AS (
 SELECT visit_id,
 MIN(happened_at) AS started_at,
 MAX(NULLIF(channel,'')) AS channel,
 MAX((event='page_view')::int) AS arrived,
 MAX((event='offer_click')::int) AS offer_click,
 MAX((event='offer_click' AND slot='barra_fixa')::int) AS fixed_offer_click,
 MAX((event='checkout_click')::int) AS checkout_click,
 MAX(scroll_percent)::int AS max_scroll
 FROM public.analytics_events
 WHERE campaign = ''
   AND happened_at >= GREATEST(%s::timestamptz, NOW() - (%s::int * INTERVAL '1 day'))
 GROUP BY visit_id
)
"""

def query(connect, since, days):
    """Only unlabeled sessions, subject to the same window and first-party policy."""
    if days not in (1, 3, 7, 14) or since.tzinfo is None:
        raise ValueError("Invalid diagnostics window")
    conn = connect()
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout = '3500ms'")
            cur.execute(_SCOPED + """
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
 TO_CHAR(MAX(started_at) FILTER(WHERE checkout_click=1) AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI') AS last_checkout_brt
FROM site_visits WHERE arrived=1
""", (since, days))
            summary=dict(cur.fetchone())
            cur.execute(_SCOPED + """
SELECT TO_CHAR(started_at AT TIME ZONE 'America/Sao_Paulo','DD/MM HH24:MI') AS time_brt,
 COALESCE(channel,'direto') AS channel, max_scroll, fixed_offer_click,
 offer_click, checkout_click
FROM site_visits WHERE arrived=1
ORDER BY started_at DESC LIMIT 8
""", (since, days))
            recent=[dict(row) for row in cur.fetchall()]
        conn.commit()
        return {
            "available":True,
            "scope":"unattributed_site_only",
            "independent_of_paid_campaign":True,
            "summary":summary,
            "recent":recent,
            "window_days":days
        }
    finally:
        conn.close()

def query_campaign_coverage(connect, since, days, aliases):
    """Read-only, campaign-only count of client event IDs with incomplete page_view."""
    if days not in (1, 3, 7, 14) or since.tzinfo is None or not aliases:
        raise ValueError("Invalid campaign diagnostics scope")
    safe = [x for x in aliases if isinstance(x, str) and x and len(x) <= 128]
    if len(safe) != len(aliases):
        raise ValueError("Invalid campaign alias")
    conn = connect()
    try:
        conn.set_session(readonly=True, autocommit=False)
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SET LOCAL statement_timeout = '3500ms'")
            cur.execute("""
                WITH observed AS (
                    SELECT visit_id,
                           MAX((event='page_view')::int) AS entered,
                           MAX((event='page_exit')::int) AS exited,
                           MAX((event='checkout_click')::int) AS checkout
                    FROM public.analytics_events
                    WHERE campaign = ANY(%s::text[])
                      AND happened_at >= GREATEST(%s::timestamptz, NOW()-(%s::int*interval '1 day'))
                    GROUP BY visit_id
                )
                SELECT
                    COUNT(*)::int AS event_ids,
                    COALESCE(SUM(entered),0)::int AS page_views,
                    COALESCE(SUM((exited=1 AND entered=0)::int),0)::int AS orphan_exits,
                    COALESCE(SUM((checkout=1)::int),0)::int AS checkout_ids
                FROM observed
            """, (safe, since, days))
            result = dict(cur.fetchone())
        conn.commit()
        return {"available": True, "scope": "selected_campaign", "event_counts_not_people": True,
                "window_days": days, "summary": result}
    finally:
        conn.close()
