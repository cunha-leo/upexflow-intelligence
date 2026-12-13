"""Read-only campaign analysis from the runtime catalog."""
from datetime import datetime
from campaign_catalog import resolve_dynamic
from campaign_scope import _query_campaign, _db_connect
from trade_scope import _connect as trade_connect
from meta_insights import catalog_report

def report(portfolio,account,product_key,campaign_id,days,root):
    product,row=resolve_dynamic(portfolio,account,product_key,campaign_id,root)
    if days not in (1,3,7,14):raise ValueError("invalid window")
    start=datetime.fromisoformat(row["start"]+"T00:00:00-03:00")
    ids=[a["id"] for a in row["ads"]]
    aliases=row["aliases"]
    result={"portfolio_id":portfolio,"account_id":account,"product_key":product_key,"campaign":campaign_id,"meta":None,"analytics":None,"arrivals":None,"errors":[]}
    if product_key=="travessas-que-encantam":
        # PressOpen shares the advertising account/pixel with Trade, never its DB.
        from pressopen_t03 import CAMPAIGNS as PRESSOPEN_CAMPAIGNS, report as pressopen_report
        selected=next((k for k,v in PRESSOPEN_CAMPAIGNS.items() if v["id"]==campaign_id),None)
        if selected is None:raise ValueError("Unknown PressOpen campaign")
        try:result["meta"]=catalog_report(product,row)
        except Exception:result["errors"].append("Meta indisponível")
        try:result["pressopen"]=pressopen_report(selected)
        except Exception:result["errors"].append("PressOpen Analytics indisponível")
        return result
    if not ids:
        result["errors"].append("Campanha sem anúncios verificados")
        return result
    try:result["meta"]=catalog_report(product,row)
    except Exception:result["errors"].append("Meta indisponível")
    connect=_db_connect if product_key=="mapa" else trade_connect
    # Market comes from the verified landing route, NOT from the portfolio
    # default. Never attribute /mapa-es/ sales to the BR Hotmart product.
    if product_key=="mapa":
        market=row.get("market") or "br"
        products={"br":(9097865,"ma"),"latam":(9205660,"ml")}
        if market not in products:raise ValueError("invalid MAPA market")
        hotmart_product_id,xcod_prefix=products[market]
    else:
        hotmart_product_id,xcod_prefix=product["hotmart_product_id"],product["xcod_prefix"]
    try:
        a=_query_campaign(campaign_id,start,days,[xcod_prefix+i for i in ids],hotmart_product_id,connect,ad_ids=ids,aliases=aliases)
        a.update(portfolio_id=portfolio,account_id=account,product_key=product_key,campaign_id=campaign_id)
        result["analytics"]=a
    except Exception:result["errors"].append("Analytics indisponível")
    if product_key=="trade-em-numeros":
        conn=None
        try:
            conn=connect();conn.set_session(readonly=True,autocommit=False)
            with conn.cursor() as cur:
                cur.execute("""SELECT source,SUM(requests)::int FROM public.analytics_arrival_hourly
                  WHERE campaign=ANY(%s::text[]) AND ad_id=ANY(%s::text[])
                    AND hour>=GREATEST(date_trunc('hour',%s::timestamptz),date_trunc('hour',NOW()-(%s::int * interval '1 day')))
                  GROUP BY source""",(aliases,ids,start,days))
                rows=dict(cur.fetchall())
            # New campaigns must not show zero until generic arrival logging is enabled.
            verified=campaign_id=="120252891242400548" or bool(rows)
            if verified:
                result["arrivals"]={"available":True,"historical_requests":rows.get("server_backfill",0),"live_requests":rows.get("server_live",0),"total_requests":rows.get("server_backfill",0)+rows.get("server_live",0),"unit":"http_requests_not_unique_visitors"}
        except Exception:result["errors"].append("Chegadas do servidor indisponíveis")
        finally:
            if conn:conn.close()
        # Product-level organic and Hotmart events remain outside paid campaign attribution.
        try:
            from trade_product_overview import query as query_trade_product
            result["trade_product_overview"] = query_trade_product(connect, start, days)
        except Exception:
            result["errors"].append("Visão comercial do produto indisponível")
        # Diagnóstico independente: nunca agrega visitas sem UTM à ADS202.
        try:
            from site_diagnostics import query as query_site
            result["site_diagnostics"]=query_site(connect,start,days)
        except Exception:
            result["errors"].append("Diagnostico do site sem campanha indisponivel")
        try:
            from site_diagnostics import query_campaign_coverage
            result["ads_coverage"] = query_campaign_coverage(connect, start, days, aliases)
        except Exception:
            result["errors"].append("Cobertura de eventos da campanha indisponivel")
    return result
