"""Read-only Trade scope using the existing MAPA analytics aggregation contract."""
from datetime import datetime
from pathlib import Path
import os
import psycopg2
from portfolio_scope import LEONARDO, resolve
from campaign_scope import _query_campaign

def _connect():
    password=os.environ.get("TRADE_INTELLIGENCE_DB_PASSWORD","").strip()
    if not password:
        path=os.environ.get("TRADE_INTELLIGENCE_DB_PASSWORD_FILE","").strip()
        if not path or not Path(path).is_file():
            raise RuntimeError("Trade database credential not provisioned")
        password=Path(path).read_text(encoding="utf-8").strip()
    if not password:
        raise RuntimeError("Trade database credential empty")
    return psycopg2.connect(host=os.environ.get("TRADE_INTELLIGENCE_DB_HOST","projects-upexflow-products-db"),
        port=int(os.environ.get("TRADE_INTELLIGENCE_DB_PORT","5432")),
        dbname="trade_analytics",user="trade_intelligence_reader",password=password,
        connect_timeout=5,application_name="intelligence-trade-readonly")

def query(portfolio_id, account_id, product_key, campaign_key, since, days, connect=None):
    scope=resolve(portfolio_id, account_id, product_key, campaign_key)
    if scope.portfolio_id!=LEONARDO or scope.product_key!="trade-em-numeros":
        raise ValueError("Not a Trade scope")
    dt=datetime.fromisoformat(since)
    if dt.tzinfo is None or days not in (1,3,7,14):
        raise ValueError("Invalid window")
    result=_query_campaign(scope.campaign_key,dt,days,list(scope.xcodes),scope.hotmart_product_id,connect or _connect)
    result.update(portfolio_id=scope.portfolio_id,account_id=scope.account_id,product_key=scope.product_key,campaign_id=scope.campaign_id)
    return result

def arrival_report(portfolio_id, account_id, product_key, campaign_key, since, days, connect=None):
    scope=resolve(portfolio_id, account_id, product_key, campaign_key)
    if scope.portfolio_id!=LEONARDO or scope.product_key!="trade-em-numeros":
        raise ValueError("Not a Trade scope")
    dt=datetime.fromisoformat(since)
    if dt.tzinfo is None or days not in (1,3,7,14):
        raise ValueError("Invalid window")
    conn=(connect or _connect)()
    try:
        conn.set_session(readonly=True,autocommit=False)
        with conn.cursor() as cur:
            cur.execute("""SELECT source, COALESCE(SUM(requests),0)::int
                FROM public.analytics_arrival_hourly
                WHERE campaign=%s AND ad_id=ANY(%s)
                  AND hour >= GREATEST(date_trunc('hour',%s::timestamptz),
                    date_trunc('hour',NOW()-(%s::int * interval '1 day')))
                GROUP BY source""",(scope.campaign_key,list(scope.ad_ids),dt,days))
            rows=dict(cur.fetchall())
        return {"available":True,"historical_requests":rows.get("server_backfill",0),
            "live_requests":rows.get("server_live",0),
            "total_requests":rows.get("server_backfill",0)+rows.get("server_live",0),
            "unit":"http_requests_not_unique_visitors"}
    finally:
        conn.close()
